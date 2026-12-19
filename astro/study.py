"""Fit on the retained prefixes, freeze, then assess and losslessly code full files."""
from collections import Counter
from hashlib import sha256
import io
import json
import lzma
import math
from pathlib import Path
import sys
import zlib
import zipfile
import numpy as np
from reader import render, predict, unpack

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = ROOT / 'results'
TABLES = {
    'm31_bubble_catalog_final_yes_118.tab': 70,
    'merged_sampling_profile_muH_2p34.tsv': 20
}
WIDTH = 20
ROUNDS = 3
LEVELS = ('literal', 'identity', 'scale', 'composed')


def digest(t):
    return sha256(t).hexdigest()


def dump(x):
    return json.dumps(x, separators=(',', ':'), allow_nan=False)


def pretty(x):
    return (json.dumps(x, indent=2, allow_nan=False) + '\n').encode('ascii')


def training(name):
    with (DATA / name).open('rb') as f:
        return b''.join(f.readline() for _ in range(TABLES[name]+1))


def split(data):
    assert data.endswith(b'\n') and b'\r' not in data
    header, *lines = data.decode('ascii').splitlines()
    rows = [s.split() for s in lines]
    assert all(len(row) == len(header.split()) for row in rows)
    return header, rows, [list(c) for c in zip(*rows)]


def corrections(cols, j, fmt, program):
    out = []
    for i, actual in enumerate(cols[j]):
        pred = predict(cols, i, fmt, program)
        if pred == actual:
            out.append('')
        else:
            p = 0
            while p < min(len(actual), len(pred)) and actual[p] == pred[p]:
                p += 1
            n = len(pred) - p
            out.append(str(n) + actual[p:] if n <= 9 and p else '!' + actual)
    return out


def encode(files, plans):
    meta, body = [], []
    residual_B = 0
    for name, data in files.items():
        header, rows, cols = split(data)
        patches = [[i, s] for i, s in enumerate(data.decode('ascii').splitlines()[1:])
                   if s != render(header, rows[i])]
        plan = plans[name]
        stored = cols.copy()
        for j, fmt, program in plan:
            stored[j] = corrections(cols, j, fmt, program)
            residual_B += len("\t".join(stored[j]))
        body.extend('\t'.join(c) for c in stored)
        meta.append([name, header, len(rows), plan, patches])
    payload = '\n'.join([dump(meta)]+body).encode('ascii')
    record = b'M4A1' + lzma.compress(payload)
    assert unpack(record) == files
    programs = sum(len(dump(m[3]))-2 for m in meta)
    literals = sum(map(len, body)) - residual_B
    assert len(payload) == len(dump(meta)) + len(body) + literals + residual_B
    return record, {
        'archive_B': len(record), 'magic_B':4,
        'xz_B':len(record)-4, 'pre_xz_B':len(payload),
        'pre_xz_metadata_B':len(dump(meta)), 'patch_lines':sum(len(m[-1]) for m in meta),
        'pre_xz_programs_B':programs, 'pre_xz_nonprogram_metadata_B':len(dump(meta))-programs,
        'pre_xz_lf_B':len(body), 'pre_xz_literals_B':literals, 'pre_xz_residuals_B':residual_B
    }


def xz(files):
    # Reversible baseline with the same file names and one size per file.
    meta = [[name, len(data)] for name, data in files.items()]
    b = lzma.compress(dump(meta).encode() + b'\n' + b''.join(files.values()))
    table, blob = lzma.decompress(b).split(b'\n', 1)
    recovered = {}
    for name, size in json.loads(table):
        recovered[name], blob = blob[:size], blob[size:]
    assert not blob and recovered == files
    return len(b)


def hints(col):
    useful = [x for x in col if x.lower()!='nan']
    sig = Counter((len(s.split('.')[1].split('e')[0]) if '.' in s else 0,
                   'e' if 'e' in s else 'f') for s in useful)
    n, suffix = sig.most_common(1)[0][0]
    opts = [f'.{n}{suffix}']
    if len(sig) > 1:
        opts.extend(['', '~'+str(max(p for p,_ in sig))])
    return opts


def numeric(cols):
    observed = {}
    for j, c in enumerate(cols):
        try:
            a = np.array(c, dtype='float64')
        except ValueError:
            continue
        if np.isfinite(a).sum() >= len(c)*0.7 and len(set(a[np.isfinite(a)])) > 2:
            observed[j] = a
    return observed


def getrefs(program):
    return {v for v in program if isinstance(v, int)}


def complexity(program):
    if len(program) == 1:
        return 1
    if len(program) == 3 and isinstance(program[1], float) and program[2] == '*':
        return 2
    return 3


def litcost(col):
    return len(zlib.compress('\t'.join(col).encode(), 9))


def grow(beam, bases):
    for p, x in beam:
        yield p + ('sqrt',), np.sqrt(x)
        yield p + ('abs',), np.abs(x)
        for k, y in bases:
            yield p + (k,'+'), x+y
            yield p + (k,'-'), x-y
            yield (k,) + p + ('-',), y-x
            yield p + (k,'*'), x*y
            yield p + (k,'/'), x/y
            yield (k,) + p + ('/',), y/x


def rank_terms(target, candidates):
    # Robust relative error after fitting a single multiplicative coefficient.
    terms, values = zip(*candidates)
    values = np.array(values)
    ratios = target / values
    ratios[~np.isfinite(ratios)] = np.nan
    valid = np.isfinite(ratios).sum(axis=1) >= 0.45 * len(target)
    if not valid.any():
        return []
    use = np.where(valid)[0]
    scale = np.nanmedian(ratios[use], axis=1)
    residuals = np.abs(target - values[use]*scale[:,None]) / np.maximum(np.abs(target),1e-20)
    residuals[:, ~np.isfinite(target)] = np.nan
    residuals[~np.isfinite(residuals)] = 1
    scores = np.mean(np.log10(1.e-12 + np.minimum(residuals,1.0)), axis=1)
    # Canonical tie-break by enumeration order. Limit numerical aliases.
    best = []
    seen = set()
    for k in np.argsort(scores, kind='stable'):
        p = terms[use[k]]
        x = values[use[k]]
        a = float(scale[k])
        key = (frozenset(getrefs(p)), tuple(np.round(np.nan_to_num(x*a), 8)))
        if a and key not in seen:
            seen.add(key)
            best.append((float(scores[k]),p,x,a))
        if len(best) >= WIDTH:
            break
    return best


def variants(p, a):
    # Coefficients learned from training data. Prefer short decimals and nearby floats.
    yield p
    if a != 1.0:
        for c in dict.fromkeys([float(format(a,'.5g')),float(format(a,'.8g')),a,
                                math.nextafter(a,-math.inf),math.nextafter(a,math.inf)]):
            if c != 1.0 and math.isfinite(c):
                yield p + (c,'*')


def search(cols):
    numeric_cols = numeric(cols)
    pool = {}
    tested = 0
    full = 0
    # Quotient exact duplicate prefix columns before symbolic search so aliases
    # cannot crowd independent candidate expressions out of the beam.
    representative = {}
    for j in numeric_cols:
        representative.setdefault(tuple(cols[j]), j)
    anchors = list(representative.values())
    for j, target in numeric_cols.items():
        formats = hints(cols[j])
        source = representative[tuple(cols[j])]
        if source != j:
            pool[j,1,frozenset([source])] = ((litcost(cols[j]),len(target),-1),[j,'=',[source]])
            continue
        bases = [(k,numeric_cols[k]) for k in anchors if k != j]
        beam = [((k,), x) for k,x in bases]
        literal = litcost(cols[j])
        evaluated = set()
        for d in range(ROUNDS+1):
            candidates = beam if d == 0 else list(grow(beam, bases))
            tested += len(candidates)
            ranked = rank_terms(target, candidates)
            beam = [(p,x) for _,p,x,_ in ranked]
            if not beam:
                break
            for score, p, x, scale in ranked:
                if score > -3.0:
                    continue
                for code in variants(p,scale):
                    if code in evaluated:
                        continue
                    evaluated.add(code)
                    full += 1
                    for fmt in formats:
                        edits = corrections(cols,j,fmt,code)
                        spec = [j,fmt,list(code)]
                        gain = literal - litcost(edits) - len(dump(spec)) - 1
                        key = (j,complexity(code),frozenset(getrefs(code)))
                        merit = (gain, edits.count(''), -len(code))
                        if gain > 0 and (key not in pool or merit > pool[key][0]):
                            pool[key] = (merit,spec)
    return pool, {'numeric_columns':len(numeric_cols),'distinct_prefixes':len(anchors),'terms':tested,'render_trials':full,
                  'profitable_groups':len(pool)}


def order(chosen):
    result = []
    remaining = dict(chosen)
    while remaining:
        ready = [j for j,(_,_,p) in remaining.items() if not getrefs(p).intersection(remaining)]
        if not ready:
            return None
        for j in sorted(ready):
            result.append(remaining.pop(j))
    return result


def choose(pool, level):
    chosen = {}
    for merit, spec in sorted(pool.values(), key=lambda x:x[0], reverse=True):
        j,fmt,code = spec
        if complexity(code) <= level and j not in chosen:
            test = {**chosen, j:spec}
            if order(test) is not None:
                chosen = test
    return order(chosen)


def source_digest():
    return {f:digest((ROOT/f).read_bytes()) for f in ('reader.py', 'study.py')}


def fit():
    freeze = {'code_sha256':source_digest(),'tables':{}}
    for name, n in TABLES.items():
        t = training(name)
        _,_,cols = split(t)
        with np.errstate(all='ignore'):
            pool, summary = search(cols)
        plans = {label:choose(pool,i) for i,label in enumerate(LEVELS)}
        freeze['tables'][name] = {'prefix_sha256':digest(t), 'train_rows':n,
                                  'search':summary,'plans':plans}
    return freeze


def app(record):
    # Charge a complete Python zip application with all ZIP structures.
    main = (ROOT/'reader.py').read_bytes().split(b"if __name__ == '__main__':")[0]
    main += b"""import zipfile
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(sys.argv[0]) as z:
    for name, raw in unpack(z.read('data')).items():
        (out/name).write_bytes(raw)
"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr(zipfile.ZipInfo('__main__.py'), main, zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('data'), record)
    with zipfile.ZipFile(buf) as z:
        size = z.getinfo('__main__.py').compress_size
        assert z.read('data') == record and z.read('__main__.py') == main
    b = buf.getvalue()
    return b, {'pyz_B':len(b), 'deflated_reader_B':size,
               'zip_framing_B':len(b)-size-len(record), 'pyz_sha256':digest(b)}


def inventory(files, plans):
    results = {'original_B':sum(map(len,files.values())), 'xz_framed_B':xz(files),
               'xz_separate_B':sum(len(lzma.compress(d)) for d in files.values()),
               'xz_concat_unframed_B':len(lzma.compress(b''.join(files.values())))}
    reader = (ROOT/'reader.py').read_bytes()
    for level in LEVELS:
        arch, ledger = encode(files, {n:plans[n][level] for n in files})
        bundle, app_info = app(arch)
        ledger.update(app_info)
        ledger.update({'archive_sha256':digest(arch), 'reader_source_B':len(reader),
                       'archive_plus_reader_source_B':len(arch)+len(reader)})
        results[level] = ledger
    return results, arch, bundle


def expression(program, fields):
    parts = []
    for op in program:
        if isinstance(op, int):
            parts.append(fields[op])
        elif isinstance(op, float):
            parts.append(str(op))
        elif op in ('sqrt','abs'):
            parts[-1] = op+'('+parts[-1]+')'
        else:
            b, a = parts.pop(), parts.pop()
            parts.append('('+a+' '+op+' '+b+')')
    return parts[0]


def assess(files, plans):
    summary = {}
    for level in LEVELS:
        columns = {}
        totals = {k:Counter() for k in LEVELS[1:]+('all',)}
        for name, data in files.items():
            header, rows, cols = split(data)
            fields = header.split()
            a = TABLES[name]
            columns[name] = []
            plan = plans[name][level]
            available = set(range(len(fields))) - {j for j,fmt,p in plan}
            for j, fmt, program in plan:
                assert j not in available and getrefs(program) <= available
                available.add(j)
                kind = LEVELS[complexity(program)]
                actual = cols[j][a:]
                guesses = [predict(cols, i, fmt, program) for i in range(a, len(rows))]
                counts = Counter(actual)
                finite = [x != 'NaN' for x in actual]
                exact = [x==y for x,y in zip(actual, guesses)]
                # Expected matches after a uniform permutation of this target,
                # keeping every prediction and both marginal multisets fixed.
                rand = sum(counts[x] for x in guesses)/len(actual)
                metrics = {
                    'programs':1,'tokens':len(actual),'exact':sum(exact),
                    'corrected':len(actual)-sum(exact),'shuffled_expected':rand,
                    'finite':sum(finite),'finite_exact':sum(e and f for e,f in zip(exact,finite)),
                    'all_exact_programs':int(all(exact))
                }
                for k in (kind,'all'):
                    totals[k].update(metrics)
                columns[name].append({'j':j, 'field':fields[j], 'kind':kind, 'format':fmt,
                                      'expression':expression(program,fields),**metrics})
            assert len(available)==len(fields)
        summary[level] = {'totals':totals, 'columns':columns}
    return summary


def audit(freeze):
    assert freeze['code_sha256'] == source_digest(), 'code differs from frozen version'
    for n, d in freeze['tables'].items():
        assert digest(training(n)) == d['prefix_sha256']
    plans = {n:t['plans'] for n,t in freeze['tables'].items()}
    files = {n:(DATA/n).read_bytes() for n in TABLES}
    suffix = {}
    sources = {}
    for n, data in files.items():
        h, rows, cols = split(data)
        assert len(rows)>TABLES[n]
        suffix[n] = data.split(b'\n',1)[0] + b'\n' + data[len(training(n)):]
        sources[n] = {'sha256':digest(data), 'bytes':len(data), 'rows':len(rows),
                      'columns':len(cols),'train_rows':TABLES[n],'test_rows':len(rows)-TABLES[n]}
    full, archive, bundle = inventory(files, plans)
    held, _, _ = inventory(suffix, plans)
    assert unpack(archive) == files
    return {'results.json':pretty({'freeze_sha256':digest(pretty(freeze)), 'files':sources,
             'full':full, 'suffix_with_header':held, 'holdout':assess(files, plans),
             'restored_bytes':sum(map(len,files.values())), 'byte_mismatches':0}),
            'astronomy.m4a1':archive, 'astronomy.pyz':bundle}


def main():
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    mode = sys.argv[1] if len(sys.argv)>1 else 'verify'
    path = OUT/'freeze.json'
    if mode == 'freeze':
        # Only reads prefix rows, never the suffix values.
        OUT.mkdir(parents=True,exist_ok=True)
        b = pretty(fit())
        if path.exists() and b != path.read_bytes():
            raise ValueError('Refusing to overwrite a different freeze')
        path.write_bytes(b)
        print('Frozen prefix model SHA-256', digest(b))
        return
    if mode not in ('test','verify'):
        raise SystemExit('usage: python study.py [freeze|test|verify]')
    freeze = json.loads(path.read_bytes())
    if mode == 'verify':
        assert fit()==freeze, 'search not identical, check Python, NumPy and zlib versions'
    artifacts = audit(freeze)
    for name, data in artifacts.items():
        dest = OUT/name
        if mode == 'test' and not dest.exists():
            dest.write_bytes(data)
        else:
            assert dest.read_bytes()==data, 'artifact differs: '+name
    print('All bytes restored. Freeze SHA-256', digest(path.read_bytes()))
    report = json.loads(artifacts['results.json'])
    for partition in ('full', 'suffix_with_header'):
        lane = report[partition]
        print(partition,'source',lane['original_B'],'XZ',lane['xz_framed_B'],
              {k:lane[k]['archive_B'] for k in LEVELS},'bundle',lane['composed']['pyz_B'])
    print('Held out',json.dumps(report['holdout']['composed']['totals']))


if __name__ == '__main__':
    main()
