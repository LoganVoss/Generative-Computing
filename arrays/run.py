"""Run from this directory using Python 3.12. Pass fit before any test evaluation."""
import sys
import io
import hashlib
import json
import lzma
import struct
import tempfile
import subprocess
from pathlib import Path
from reader import render, column, xor
from search import np, spec, payload, discover, literal, plan

HERE = Path(__file__).resolve().parent


def digest(b):
    return hashlib.sha256(b).hexdigest()


def write(p, d):
    p.write_text(json.dumps(d, indent=2, sort_keys=True)+'\n')


def read(part):
    raw = {p.name: p.read_bytes() for p in sorted((HERE/'data'/part).glob('*.npz'))}
    keys, rows, records = None, [], []
    for name, b in raw.items():
        with np.load(io.BytesIO(b), allow_pickle=False) as z:
            if keys is None:
                keys = z.files
            if z.files != keys:
                raise ValueError('not a common schema')
            row = list(z.values())
        rows.append(row)
        records.append((name, digest(b), list(map(spec, row))))
        if render(keys, row) != b:
            raise ValueError('incompatible NumPy / zlib build')
    return raw, rows, dict(keys=keys, records=records)


def frame(b):
    return struct.pack('<I', len(b))+b


def encode(rows, meta, actions, literals):
    head = lzma.compress(json.dumps(meta, separators=(',', ':')).encode(), preset=6)
    wire = bytearray(b'ZMA4'+frame(head))
    ledger = dict(header=8, schema_names_shapes_digests_xz=len(head),
                  slot_and_code_lengths=2*len(actions), body_lengths=4*len(actions),
                  instructions=0, literals_xz=0, patches_xz=0)
    log = []
    for j, p in actions:
        wire += bytes([j, len(p)])+p.encode('ascii')
        ledger['instructions'] += len(p)
        size = sum(r[j].nbytes for r in rows)
        different = []
        if p:
            # Read only the declared predecessor slots. Neither labels nor
            # residuals participate in program selection on the test split.
            diffs = []
            for k, row in enumerate(rows):
                target = row[j]
                pred = column(p, row, spec(target))
                delta = xor(pred, payload(target))
                diffs.append(delta)
                different.append(len(delta)-delta.count(0))
            packet = lzma.compress(b''.join(diffs), preset=6) if any(different) else b''
            ledger['patches_xz'] += len(packet)
        else:
            packet = literals[j]
            ledger['literals_xz'] += len(packet)
        wire += frame(packet)
        log.append(dict(slot=chr(65+j), name=meta['keys'][j], program=p,
                        literal_cost=len(literals[j]), predicted_bytes=size if p else 0,
                        data_bytes=size, unequal_bytes=sum(different),
                        exact_members=different.count(0), total_record=6+len(p)+len(packet)))
    if sum(ledger.values()) != len(wire):
        raise ValueError('byte ledger')
    return bytes(wire), dict(bytes=len(wire), ledger=ledger, slots=log)


def verify(wire, expected):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d/'reader.py').write_bytes((HERE/'reader.py').read_bytes())
        (d/'stream').write_bytes(wire)
        subprocess.run([sys.executable, '-I', '-B', 'reader.py', 'stream', 'restored'],
                       cwd=td, check=True)
        files = {p.name: p.read_bytes() for p in (d/'restored').iterdir()}
        if files != expected:
            raise ValueError('isolated replay differs')


def freeze(out):
    raw, rows, meta = read('fit')
    candidates, counts = discover(rows)
    costs = [len(literal(rows, j)) for j in range(len(candidates))]
    modes = {k: plan(costs, candidates, limit) for k, limit in
             [('layout', 0), ('single', 1), ('pair', 2), ('full', 99)]}
    frozen = dict(search=counts, candidates=candidates, fit_costs=costs,
                  fit_files={k:digest(v) for k,v in raw.items()}, modes=modes,
                  scripts={p:digest((HERE/p).read_bytes()) for p in
                           ['reader.py','search.py','run.py']})
    write(out/'freeze.json', frozen)
    return frozen


def score(part, out, frozen):
    raw, rows, meta = read(part)
    if part == 'test' and (set(raw) & set(frozen['fit_files']) or
                            set(map(digest, raw.values())) & set(frozen['fit_files'].values())):
        raise ValueError('overlap')
    n = len(meta['keys'])
    literals = [literal(rows, j) for j in range(n)]
    reader_size = (HERE/'reader.py').stat().st_size
    report = dict(files=len(raw), original=sum(map(len, raw.values())),
                  hashes={k:digest(v) for k,v in raw.items()},
                  solid_xz=len(lzma.compress(b''.join(raw.values()), preset=6)),
                  array_bytes=sum(x.nbytes for r in rows for x in r),
                  reader_bytes=reader_size, modes={})
    for mode, (fit_cost, actions) in frozen['modes'].items():
        wire, info = encode(rows, meta, actions, literals)
        verify(wire, raw)
        if part == 'fit' and fit_cost != info['bytes']-8-info['ledger']['schema_names_shapes_digests_xz']:
            raise ValueError('DP cost disagrees with wire')
        info.update(standalone_source=len(wire)+reader_size, sha256=digest(wire))
        report['modes'][mode] = info
        print(part, mode, info['bytes'], info['ledger'])
        if mode == 'full':
            (out/(part+'.zma')).write_bytes(wire)
    write(out/(part+'.json'), report)


if __name__ == '__main__':
    part = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE/'results'
    out.mkdir(parents=True, exist_ok=True)
    if part == 'fit':
        frozen = freeze(out)
    elif part == 'test':
        frozen = json.loads((out/'freeze.json').read_text())
        if any(digest((HERE/k).read_bytes()) != v for k,v in frozen['scripts'].items()):
            raise ValueError('search changed since freeze')
    else:
        raise ValueError('fit or test')
    score(part, out, frozen)
