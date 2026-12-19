"""Reconstruct an eight-column CSV projection from the rounded sum channel."""
from fractions import Fraction as F
from pathlib import Path
import lzma
import sys
import struct


def invert(slopes,S):
    # Search only ticks close to the proportional allocation. All slopes
    # are positive. At either extreme the candidate sums bracket S.
    A=sum(slopes)
    h=F(len(slopes)+1,2)
    lo,hi=(S-h)/A,(S+h)/A
    edges={lo,hi}
    for a in slopes:
        for t in range(int(a*lo),int(a*hi)+1):
            u=F(2*t+1,2)/a
            if lo<u<hi:
                edges.add(u)
    e=sorted(edges)
    for left,right in zip(e,e[1:]):
        v=[round(a*(left+right)/2) for a in slopes]
        if sum(v)==S:
            return v
    raise ValueError('impossible total')


def fixed(u,d=6):
    a,b=divmod(u,10**d)
    return f'{a}.{b:0{d}d}'


def decode(blob):
    if blob[:4]!=b'ZMS4':
        raise ValueError('magic')
    code=blob[4:49]
    rules=[]
    for op,coef in struct.iter_unpack('<Bd',code):
        rules.append((op//14-3,(op//2)%7-3,op%2,F(coef)))
    header,body=lzma.decompress(blob[49:]).split(b'\n',1)
    lines=[header.decode()]
    for r,v,S,e in struct.iter_unpack('<IIIB',body):
        a,b=F(r,1000),F(v,10000)
        m=[k*a**p*b**q for p,q,d,k in rules]
        units=[F(10)**6]*4+[F(10)**(6-e)]
        if [d for _,_,d,_ in rules]!=[0,1,1,1,1]:
            raise ValueError('unexpected schema')
        n,energy,weaver,num,momentum=invert([x*y for x,y in zip([1]+m[1:],units)],S)
        lines.append(','.join([fixed(r,3),fixed(v,4),fixed(n),fixed(round(m[0]*10**6)),
                 fixed(energy),fixed(weaver),fixed(num),fixed(momentum)+f'e+{e:02d}']))
    return ('\n'.join(lines)+'\n').encode()


if __name__=='__main__':
    sys.stdout.buffer.write(decode(Path(sys.argv[1]).read_bytes()))
