"""Re-express a compatible monomial system in each of its five latent coordinates."""
from decimal import Decimal
from fractions import Fraction as F
import sys
import math
import json
from synthesis import HERE, box
from scan import scan,columns


def examine():
    out=HERE/'results'
    m,=[x for x in json.loads((out/'scan.json').read_text(),parse_float=F)['models']
        if len(x['terms'])==6]
    a,b,c=m['parents']
    terms={int(k):(p,q,m['constants'][k]) for k,(p,q,d) in m['terms'].items() if d}
    terms[c]=(0,0,F(1))
    rows=[r.split() for r in next((HERE/'data').glob('*.tab')).read_text().splitlines()[1:]]
    wide=scan(columns(),4)
    tied=[u for u in wide['models'] if len(u['terms'])==6]
    assert len(tied)==len(terms)==5
    summaries=[]
    for h,(ph,qh,kh) in sorted(terms.items()):
        u,=[r for r in tied if r['parents']==[a,b,h]]
        shifts={j:(p-ph,q-qh,k/kh) for j,(p,q,k) in terms.items() if j!=h}
        assert all(u['terms'][j]==(p,q,1) for j,(p,q,k) in shifts.items())
        assert all(u['terms'][int(j)]==tuple(v) for j,v in m['terms'].items() if not v[2])
        vol=1
        for row in rows:
            x,y=F(row[a]),F(row[b])
            left,right=box(row[h])
            lo,hi=left,right
            transitions=set()
            for j,(p,q,k) in shifts.items():
                slope=x**p*y**q*k
                l,r=box(row[j])
                lo=max(lo,l/slope)
                hi=min(hi,r/slope)
                tick=F(10)**Decimal(row[j]).as_tuple().exponent
                s=slope/tick
                transitions.update((2*z+1)/(2*s) for z in
                    range(math.floor(s*left+F(1,2)),math.ceil(s*right-F(1,2))))
            assert lo<hi
            vol*=1+len(transitions)
        summaries.append(dict(anchor=h,max_power=max(max(abs(p),abs(q)) for p,q,k in shifts.values()),
                rows=len(rows),conditional_bits=(vol-1).bit_length()))
    return summaries


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    b=(json.dumps(examine(),indent=2)+'\n').encode()
    path=HERE/'results'/'anchors.json'
    if '--write' in sys.argv:
        path.write_bytes(b)
    assert path.read_bytes()==b
    print(b.decode())
