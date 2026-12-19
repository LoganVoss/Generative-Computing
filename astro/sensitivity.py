"""Exploratory sensitivity analyses. Fixed field order for eight-column checks."""
import sys
from concurrent.futures import ProcessPoolExecutor
from random import Random
from collections import Counter
from scan import scan,columns
from synthesis import selected, signature, solve, fits, HERE, F, json


def score_subset(indices):
    rows=selected()
    sols,counts=solve([rows[k] for k in indices])
    scores=[]
    for pars,t,k in sols:
        ok=[fits(b,pars,t,k)!=None for b in signature(rows)]
        scores.append(dict(parents=pars,all=sum(ok),suffix=sum(ok[70:]),
                           other=sum(b for i,b in enumerate(ok) if i not in indices)))
    return dict(solutions=len(sols),scores=scores)


def limits(bound):
    d=scan(columns(),bound)
    maximum=max((len(m['terms']) for m in d['models']),default=0)
    return dict(bound=bound,max_outputs=maximum,
                ties=[m['parents'] for m in d['models'] if len(m['terms'])==maximum])


def shuffled(i):
    rows=selected()[:70]
    random=Random(924000+i)
    perm=random.sample([r[-1] for r in rows],len(rows))
    for v,row in zip(perm,rows):
        row[-1]=v
    return len(solve(rows)[0])


def run():
    rng=Random(34825)
    cuts=[2,3,5,10,15,20,25,30,35,40,50,60,70]
    with ProcessPoolExecutor(max_workers=6) as pool:
        p=list(pool.map(score_subset,[list(range(n)) for n in cuts]))
        samples=[sorted(rng.sample(range(118),70)) for i in range(32)]
        results=list(pool.map(score_subset,samples))
        trials=[d['scores'][0]['other'] for d in results if d['solutions']==1]
        sh=list(pool.map(shuffled,range(32)))
        widths=list(pool.map(limits,range(1,6)))
    return dict(prefix=dict(zip(cuts,p)), random_splits=results, random_sizes=[70,48],
                random_unique=len(trials),random_passed=sum(trials),random_total=len(trials)*48,
                shuffle_energy_compatible_models=sh,exponent_scan=widths)


if __name__=='__main__':
    r=run()
    p=HERE/'results'/'sensitivity.json'
    b=(json.dumps(r,indent=2)+'\n').encode()
    if '--write' in sys.argv:
        p.write_bytes(b)
    if p.read_bytes()!=b:
        raise ValueError('results changed')
    print({k:v for k,v in r.items() if k not in ('random_splits','prefix')})
