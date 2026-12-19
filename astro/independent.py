"""Independent check without synthesis.py, scan.py or other lab imports."""
from fractions import Fraction as F
from pathlib import Path
from itertools import permutations,combinations,product
from collections import Counter
from math import prod
import json,time
root=Path(__file__).resolve().parent
header,*rows=[l.split() for l in next((root/'data').glob('*.tab')).read_text().splitlines()]

def interval(s):
    # unit of printed place via ascii token
    mant,_,exp=s.lower().partition('e')
    unit=F(10)**(int(exp or 0)-len(mant.partition('.')[2]))
    y=F(s)
    return y-unit/2,y+unit/2

def normalize(lists):
    return [(a/k,b/k) for (a,b),k in zip(*lists)]

def search(rows,cols):
    data={c:[interval(r[c]) for r in rows] for c in cols}
    ctr={c:[F(r[c]) for r in rows] for c in cols}
    pwr={(c,j):[x**j for x in ctr[c]] for c in cols for j in range(-3,4)}
    bounds={}
    for j in cols:
        bounds[j,None]=data[j]
        for c in cols:
            if c==j:continue
            bounds[j,c]=[(l/t,r/s) for (l,r),(s,t) in zip(data[j],data[c])]
    def candidates(j,c,terms):
        vals=bounds[j,c]
        d=int(c is not None)
        options=[]
        for p,q,ks in terms:
            lo,hi=vals[0]
            # factors scaled by an arbitrary positive multiplier k_0
            for (a,b),k in zip(vals[1:],ks):
                if k*lo>=b or k*hi<=a:break
                lo=max(lo,a/k)
                hi=min(hi,b/k)
            else:options.append((p,q,d))
        return options
    def feasible(a,b,c,t):
        # Every simple directed cycle in the pairwise ratio bounds must have product above one.
        x={c:data[c]}
        for j,(p,q,d) in t.items():
            if d:x[j]=[(l/(A*B),h/(A*B)) for (l,h),A,B in zip(data[j],pwr[a,p],pwr[b,q])]
        bounds={(i,j):min(h/l for (_,h),(l,_) in zip(x[i],x[j])) for i,j in permutations(x,2)}
        for k in range(2,len(x)+1):
            for cyc in combinations(x,k):
                for other in permutations(cyc[1:]):
                    z=(cyc[0],)+other+(cyc[0],)
                    if prod(bounds[i,j] for i,j in zip(z,z[1:]))<=1:return False
        return True
    def record(a,b,c,t):
        return ((a,b,c),tuple(sorted(t.items())))
    hist=Counter()
    subset=Counter()
    maximum=[]
    total=[]
    maxdirect=Counter()
    max_count=0
    local=Counter()
    possible=Counter()
    for a,b in combinations(cols,2):
        terms=[]
        for p,q in product(range(-3,4),repeat=2):
            u,v=pwr[a,p],pwr[b,q]
            k0=u[0]*v[0]
            terms.append((p,q,[A*B/k0 for A,B in zip(u[1:],v[1:])]))
        direct={j:s for j in cols if j not in (a,b) and (s:=candidates(j,None,terms))}
        maxdirect[len(direct)]+=1
        for c in cols:
            if c in (a,b):continue
            lat={j:s for j in cols if j not in (a,b,c) and (s:=candidates(j,c,terms))}
            d={j:s for j,s in direct.items() if j!=c}
            hist[len(lat)]+=1
            local[len(set(lat)|set(d))]+=1
            for k in range(len(lat)+1):
                for S in combinations(lat,k):
                    spec=d|{j:lat[j] for j in S}
                    if len(spec)<max_count and k<3:continue
                    for vals in product(*spec.values()):
                        possible[k,len(spec)]+=1
                        t=dict(zip(spec,vals))
                        if not feasible(a,b,c,t):continue
                        rec=record(a,b,c,t)
                        if len(spec)>max_count:max_count=len(spec);maximum=[]
                        if len(spec)==max_count:maximum.append(rec)
                        if k>=3:total.append(rec);subset[k,len(spec)]+=1
    print('n',len(rows),'cols',cols,'max',max_count,'assignments',len(maximum),'direct',maxdirect,'hist',hist,'local',local,'k>=3',subset,flush=True)
    for t in maximum[:10]:print(t,flush=True)
    if len(cols)==16 and len(rows)==70:
        archive=json.loads((root/'results'/'scan.json').read_text())
        ref=[(tuple(m['parents']),tuple(sorted((int(k),tuple(v)) for k,v in m['terms'].items()))) for m in archive['models']]
        assert Counter(ref)==Counter(total) and max_count==6 and len(maximum)==1
        assert local==Counter(dict(enumerate([583,487,407,166,30,6,1])))
        print('All structures agree',flush=True)
    return maximum
for n in [70,118]:
    for c in [[18,20,22,23,24,27,34,35],[1,2,3,4,5,9,10,18,20,22,23,24,27,32,34,35]]:
        search(rows[:n],c)
