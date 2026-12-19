"""Read the eight-field projection under any one of five paid anchor choices."""
from fractions import Fraction as F
import math
import struct
import lzma
import sys
from pathlib import Path


def partition(r,v,e,anchor,observed,rules):
    x,y=F(r,1000),F(v,10000)
    time,*slopes=[k*x**p*y**q for p,q,k in rules]
    a=[F(10)**6]+[k*10**6 for k in slopes[:3]]+[slopes[3]*F(10)**(6-e)]
    lo,hi=[(observed+s)/a[anchor] for s in (-F(1,2),F(1,2))]
    edges={lo,hi}
    for k in a:
        left=math.floor(k*lo+F(1,2))
        end=math.ceil(k*hi-F(1,2))
        edges.update((2*j+1)/(2*k) for j in range(left,end))
    return time,a,sorted(edges)


def fixed(u,d=6):
    i,j=divmod(u,10**d)
    return f'{i}.{j:0{d}d}'


def decode(blob):
    if blob[:4]!=b'ZMR8':
        raise ValueError('magic')
    anchor,size=struct.unpack_from('<BH',blob,4)
    rules=[(op//14-3,(op//2)%7-3,F(k)) for op,k in struct.iter_unpack('<Bd',blob[7:52])]
    rank=int.from_bytes(blob[52:52+size],'little')
    head,cols=lzma.decompress(blob[52+size:]).split(b'\n',1)
    lines=[head.decode()]
    length=len(cols)//13
    for i in range(length):
        r,v,tick,e=struct.unpack('<IIIB',cols[i::length])
        t,a,edges=partition(r,v,e,anchor,tick,rules)
        rank,j=divmod(rank,len(edges)-1)
        n,u,w,q,p=[round(k*(edges[j]+edges[j+1])/2) for k in a]
        lines.append(','.join([fixed(r,3),fixed(v,4),fixed(n),fixed(round(t*10**6)),
                    fixed(u),fixed(w),fixed(q),fixed(p)+f'e+{e:02d}']))
    if rank:
        raise ValueError('rank out of range')
    return ('\n'.join(lines)+'\n').encode()


if __name__=='__main__':
    sys.stdout.buffer.write(decode(Path(sys.argv[1]).read_bytes()))
