"""Search the entire prefix, independent of names and without the eight-field subset."""
from itertools import combinations, product
from fractions import Fraction as F
import json
import sys
from synthesis import HERE, signature, prepare, closure, fits


def columns():
    p, = (HERE/'data').glob('*.tab')
    with p.open() as f:
        next(f)
        return [next(f).split() for _ in range(70)]


def eligible(rows):
    groups={}
    for j,c in enumerate(zip(*rows)):
        try:
            if len(set(c)) >= 3 and min(map(F,c))>0:
                groups.setdefault(c,[]).append(j)
        except (ValueError, ZeroDivisionError):
            continue
    return list(groups.values())


def pool(data,j,c,d,powers):
    # A necessary two-row test. Ratios are exact and positive.
    allowed=[]
    lo,hi = data[0][j]
    low,high = data[1][j]
    lower,upper = lo/high,hi/low
    if d:
        lower *= data[1][c][0]/data[0][c][1]
        upper *= data[1][c][1]/data[0][c][0]
    for (p,q),ratios in powers.items():
        if not lower<ratios[0]<upper:
            continue
        intervals=[]
        for row,k in zip(data,ratios[1:]):
            left,right=row[j]
            if d:
                left /= row[c][1]
                right /= row[c][0]
            intervals.append((left/k,right/k))
        if max(a for a,b in intervals)<min(b for a,b in intervals):
            allowed.append((p,q,d))
    return allowed


def scan(rows,bound=3):
    groups=eligible(rows)
    labels=[x[0] for x in groups]
    data=signature([[r[j] for j in labels] for r in rows])
    features=range(len(labels))
    groups_found=[]
    hist={}
    for a,b in combinations(features,2):
        powers={}
        aa=[sum(r[a])/2 for r in data]
        bb=[sum(r[b])/2 for r in data]
        axes=[[[v**p for v in vec] for p in range(-bound,bound+1)] for vec in (aa,bb)]
        for p,q in product(range(-bound,bound+1),repeat=2):
            factors=[x*y for x,y in zip(axes[0][p+bound],axes[1][q+bound])]
            powers[p,q]=[factors[0]/factors[1]]+factors
        direct={j:pool(data,j,None,0,powers) for j in features if j not in (a,b)}
        for c in features:
            if c in (a,b):
                continue
            options={j:pool(data,j,c,1,powers) for j in direct if j!=c}
            options={j:v for j,v in options.items() if v}
            hist[len(options)]=hist.get(len(options),0)+1
            if len(options)<3:
                continue
            # Every subset of >=3 shared-latent hits. Any independent
            # nonlatent hit on a remaining column can be added for free
            # in the objective (number of simultaneous reported targets).
            table=[]
            for row in data:
                x,y=(sum(row[j])/2 for j in (a,b))
                table.append(({k+3:x**k for k in range(-bound,bound+1)},
                              {k+3:y**k for k in range(-bound,bound+1)},row[c],row))
            for length in range(3,len(options)+1):
                for subset in combinations(options,length):
                    pool2={j:options[j] for j in subset}
                    pool2.update({j:v for j,v in direct.items() if j!=c and v and j not in subset})
                    for vals in product(*pool2.values()):
                        t=dict(zip(pool2,vals))
                        coef=closure(table,t)
                        if coef and all(fits(z,(a,b,c),t,coef) for z in data):
                            groups_found.append(dict(parents=[labels[x] for x in [a,b,c]],
                                latent_columns=[labels[j] for j in t if t[j][2]],
                                terms={labels[j]:t[j] for j in t},
                                constants={labels[j]:float(coef[j]) for j in t}))
    return dict(groups=groups, triples=sum(hist.values()),local_hit_histogram=hist,models=groups_found)


if __name__=='__main__':
    s=scan(columns())
    b=(json.dumps(s,indent=2)+'\n').encode()
    p=HERE/'results'/'scan.json'
    if '--write' in sys.argv:
        p.write_bytes(b)
    if b!=p.read_bytes():
        raise ValueError('replay differs')
    print(s['groups'],s['triples'],s['local_hit_histogram'],len(s['models']))
    for m in s['models']:
        if len(m['terms']) < max(map(lambda x:len(x['terms']),s['models'])): continue
        print(m)
