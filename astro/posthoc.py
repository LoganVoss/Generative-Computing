"""Exploratory follow-up on all rows after opening the test set.

This is neither part of the frozen fit nor an additional holdout test.
Find exact collisions among signed errors on integer-valued columns, substitute
the residual law, and evaluate every retained serialization as actual bytes.
"""
from collections import defaultdict
from itertools import permutations, product
import json
from statistics import median
import sys

from study import (DATA, OUT, TABLES, app, digest, encode, expression,
                   order, predict, pretty, source_digest, split, unpack)


def signed_errors(cols, spec):
    j, fmt, prog = spec
    return [int(x)-int(predict(cols,i,fmt,prog)) for i,x in enumerate(cols[j])]


def groups(cols, plan):
    errors = defaultdict(list)
    for spec in plan:
        j, fmt, prog = spec
        if fmt not in ('=', '.0f') or any(not isinstance(x,int) and x!='+' for x in prog):
            continue
        try:
            values = tuple(signed_errors(cols,spec))
        except ValueError:
            continue
        if any(values):
            errors[values].append(j)
    for vector, targets in errors.items():
        if len(targets)>1:
            yield vector, targets


def terms(code):
    return [v for v in code if isinstance(v,int)]


def additions(ids):
    code = [ids[0]]
    for i in ids[1:]:
        code.extend([i,'+'])
    return code


def substitute(plan, targets, anchor):
    # For exact additive programs with equal integer error,
    # y_j = f_j + (y_anchor - f_anchor). Cancel common summands.
    # Keep positive sums only. Enumerate operand order in both arms.
    current = {s[0]:s for s in plan}
    choices = []
    for j in targets:
        _, fmt, prog = current[j]
        ids = terms(prog)
        if anchor is not None and j != anchor:
            ids.append(anchor)
            for k in terms(current[anchor][2]):
                if k not in ids:
                    return
                ids.remove(k)
        if not 1 <= len(ids) <= 5:
            return
        choices.append([[j,fmt,additions(p)] for p in sorted(set(permutations(ids)))])
    for subset in product(*choices):
        revised = order({**current,**{s[0]:s for s in subset}})
        if revised is not None:
            yield revised


def audit():
    freeze = json.loads((OUT/'freeze.json').read_bytes())
    assert source_digest() == freeze['code_sha256']
    files = {n:(DATA/n).read_bytes() for n in TABLES}
    plans = {n:t['plans']['composed'] for n,t in freeze['tables'].items()}
    original, _ = encode(files,plans)
    assert original == (OUT/'astronomy.m4a1').read_bytes()
    ablations = {}
    rewrites = []
    best = original
    for name, data in files.items():
        h, rows, cols = split(data)
        labels = h.split()
        plan = plans[name]
        start = TABLES[name]
        ablations[name] = []
        for j,fmt,prog in plan:
            other = [spec for spec in plan if spec[0] != j]
            _, ledger = encode(files,{**plans,name:other})
            errors = []
            exact = 0
            for i in range(start,len(rows)):
                guess = predict(cols,i,fmt,prog)
                target = cols[j][i]
                exact += guess == target
                if target != 'NaN' and float(target):
                    errors.append(abs(float(guess)/float(target)-1))
            ablations[name].append({'j':j, 'field':labels[j], 'archive_if_removed_B':ledger['archive_B'],
                'change_B':ledger['archive_B']-len(original), 'suffix_exact':exact,
                'suffix_rows':len(rows)-start, 'nonzero_finite_reference_count':len(errors),
                'suffix_median_absolute_relative_error':median(errors) if errors else None})
        for vector, targets in groups(cols,plan):
            trial = {'file':name, 'fields':[labels[j] for j in targets],
                    'nonzero_errors_1_based':[[i+1,d] for i,d in enumerate(vector) if d]}
            for arm, anchors in [('permutation_control',[None]),('shared_residual',targets)]:
                choices = []
                for anchor in anchors:
                    for p in substitute(plan,targets,anchor):
                        b, ledger = encode(files,{**plans,name:p})
                        edits = [signed_errors(cols,s) for s in p if s[0] in targets]
                        choices.append((len(b),anchor,p,b,ledger,sum(bool(x) for a in edits for x in a)))
                if not choices:
                    continue
                size, anchor, p, b, ledger, errors = min(choices,key=lambda x:x[0])
                trial[arm] = {'serializations':len(choices), 'best_B':size, 'worst_B':max(c[0] for c in choices),
                           'anchor':anchor, 'edits_in_group':errors, 'ledger':ledger,
                           'equations':{labels[j]:expression(code,labels) for j,_,code in p if j in targets}}
                if len(b) < len(best):
                    best = b
            rewrites.append(trial)
    assert unpack(best)==files
    return {'original_B':len(original),'scope':'exploratory full-data reuse after the frozen test',
            'drop_one_program':ablations,'error_collisions':rewrites,'best_B':len(best),
            'best_sha256':digest(best),'best_with_reader_pyz_B':len(app(best)[0])},best


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    report, best = audit()
    for name,data in [('exploratory.json',pretty(report)),('exploratory.m4a1',best)]:
        dest = OUT/name
        if sys.argv[1:]==['record'] and not dest.exists():
            dest.write_bytes(data)
        assert data == dest.read_bytes(), 'mismatch in '+name
    print('Exploratory all-row result',report['original_B'],'to',report['best_B'],'bytes')
