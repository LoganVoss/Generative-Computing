"""Exact positive monomial search under printed-value constraints.

Post-hoc family chosen after inspecting the catalogue. Names and documentation
are not inputs to solve(). No numeric approximation is used to prune a candidate.
"""
from fractions import Fraction as F
from decimal import Decimal
from itertools import combinations, product
from pathlib import Path
import math
import json
import sys

HERE = Path(__file__).resolve().parent
# Preselected published fields, reordered by their positions in the source.
SLOTS = [18,20,22,23,24,27,34,35]
POWERS = list(product(range(-3,4),range(-3,4),(0,1)))


def selected():
    path, = (HERE/'data').glob('*.tab')
    return [[line.split()[j] for j in SLOTS] for line in path.read_text().splitlines()[1:]]


def box(token):
    z = Decimal(token)
    x = F(z)
    h = F(10)**z.as_tuple().exponent/2
    if not x > h:
        raise ValueError('positive inputs required')
    return x-h,x+h


def signature(rows):
    return [list(map(box,row)) for row in rows]


def prepare(rectangles,a,b,c):
    for row in rectangles:
        x,y = [sum(row[i])/2 for i in (a,b)]
        yield [x**p for p in range(-3,4)], [y**q for q in range(-3,4)], row[c], row


def filter_terms(table,j):
    possible = []
    for p,q,d in POWERS:
        lo,hi = F(0),None
        for x,y,(left,right),row in table:
            k = x[p+3]*y[q+3]
            l = row[j][0]/(k*right if d else k)
            u = row[j][1]/(k*left if d else k)
            lo = max(l,lo)
            hi = min(u,hi) if hi is not None else u
            if hi<=lo:
                break
        else:
            possible.append((p,q,d))
    return possible


def closure(table,terms):
    # Upper bounds B[j,k] on scale[j]/scale[k]. The anchor -1 has scale 1.
    active = [-1]+[j for j in terms if terms[j][2]]
    bounds = {}
    for j,(p,q,d) in terms.items():
        if d:
            continue
        lows,highs = zip(*[(row[j][0]/(x[p+3]*y[q+3]), row[j][1]/(x[p+3]*y[q+3]))
                            for x,y,_,row in table])
        if max(lows)>=min(highs):
            return None
        bounds[j] = max(lows),min(highs)
    B = {}
    for x,y,anchor,row in table:
        local = {-1:anchor}
        for j in active[1:]:
            p,q,_ = terms[j]
            local[j] = tuple(h/(x[p+3]*y[q+3]) for h in row[j])
        for j,k in product(active,repeat=2):
            v = local[j][1]/local[k][0]
            B[j,k] = min(B.get((j,k),v), v)
    for k in active:
        for i,j in product(active,repeat=2):
            B[i,j] = min(B[i,j], B[i,k]*B[k,j])
            if i==j and B[i,j]<=1:
                return None
    # Extend the anchor one variable at a time, staying inside open bounds.
    values = {-1:F(1)}
    for i in active[1:]:
        lo = max(values[j]/B[j,i] for j in values)
        hi = min(values[j]*B[i,j] for j in values)
        if not lo<hi:
            raise ArithmeticError('closure violated')
        bounds[i]=lo,hi
        values[i]=(lo+hi)/2
    return {j:sum(bounds[j])/2 for j in terms}


def solve(rows):
    boxes = signature(rows)
    variables = range(len(rows[0]))
    solutions = []
    tries = one_step = viable = 0
    for a,b in combinations(variables,2):
        for c in variables:
            if c in (a,b):
                continue
            tries += 1
            table = list(prepare(boxes,a,b,c))
            pools = {}
            for j in variables:
                if j not in (a,b,c):
                    pools[j] = filter_terms(table,j)
                    if not pools[j]:
                        break
            else:
                one_step += 1
                for v in product(*pools.values()):
                    terms = dict(zip(pools,v))
                    viable += 1
                    constants = closure(table,terms)
                    if constants:
                        solutions.append(((a,b,c),terms,constants))
    return solutions,dict(parent_triples=tries,survived_local=one_step,
                          joined=viable,feasible=len(solutions))


def fits(rectangle,parents,terms,coef):
    a,b,c = parents
    x,y = (sum(rectangle[i])/2 for i in [a,b])
    lo,hi = rectangle[c]
    for j,(p,q,d) in terms.items():
        f = x**p*y**q*coef[j]
        l,u = (s/f for s in rectangle[j])
        if not d and not l<1<u:
            return None
        if d:
            lo,hi = max(lo,l),min(hi,u)
    return (lo,hi) if lo<hi else None


def study():
    rows = selected()
    boxes = signature(rows)
    results={}
    for n in (70,118):
        solutions,report = solve(rows[:n])
        report['solutions']=[]
        for parents,terms,coef in solutions:
            ok = [fits(r,parents,terms,coef) is not None for r in boxes]
            if not all(ok[:n]):
                raise ArithmeticError('invalid witness')
            report['solutions'].append(dict(parents=parents,terms=terms,
                constants={k:float(v) for k,v in coef.items()},
                prefix=sum(ok[:70]),suffix=sum(ok[70:]),
                misses=[i+1 for i,x in enumerate(ok) if not x]))
        results[n]=report
    return results


if __name__=='__main__':
    results=study()
    data=(json.dumps(results,indent=2)+'\n').encode()
    p=HERE/'results'/'synthesis.json'
    if '--write' in sys.argv:
        p.write_bytes(data)
    if p.read_bytes()!=data:
        raise ArithmeticError('results changed')
    for n,d in results.items():
        print(n,{k:v for k,v in d.items() if k!='solutions'})
        for r in d['solutions'][:5]:
            print(r)
