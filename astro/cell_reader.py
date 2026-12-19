"""One shared density-cell index for several rounded reports. Trusted files only."""
import math
import re
import sys
from fractions import Fraction as F
from pathlib import Path
import reader

PI = F('3.14159265358979323846264338327950288419716939937510')
H = F(1,2000000)
FIELDS = (22,23,24,35)


def intervals(r,v,n):
    t = F('0.6')*r*10**13*3/(v*3154*10**10)
    k = F('1.2e-8')*r**3*v*v
    p = F(4,3)*PI*(3*10**18*r)**3*F('2.34e-24')*v*10**5
    exponent = len(str(int(p*n)))-1
    scales = [p/F(10)**(exponent-6), k*500000, k*1000000,
              F(11700,3154)*v*v/t*1000000]
    lo,hi = n-H,n+H
    ticks = [[(2*j+1)/(2*s) for j in range(math.floor(lo*s+F(1,2)),
              math.ceil(hi*s-F(1,2)))] for s in scales]
    edges = sorted({lo,hi}.union(*ticks))
    return t,exponent,scales,edges,ticks


def dec(u):
    return '%d.%06d'%divmod(u,1000000)


def reported(t,e,s,x):
    v = [round(k*x) for k in s]
    return {22:dec(v[0])+'e+%02d'%e,23:dec(v[1]),24:dec(v[2]),
            34:dec(round(t*1000000)),35:dec(v[3])}


def decode(data):
    if data[:4]!=b'ZAC4':
        raise ValueError('version')
    size = int.from_bytes(data[4:6],'little')
    rank = int.from_bytes(data[6:6+size],'little')
    files = reader.unpack(data[6+size:])
    name, = [k for k in files if k.endswith('.tab')]
    head,*rows = files[name].decode().splitlines()
    pos = [0]+[m.end() for m in re.finditer(r'\S+',head)]
    lines = [head]
    for line in rows:
        row = [line[a:b].strip() for a,b in zip(pos,pos[1:])]
        t,e,s,edges,_ = intervals(*(F(row[i]) for i in (18,20,27)))
        rank,j = divmod(rank,len(edges)-1)
        for i,v in reported(t,e,s,(edges[j]+edges[j+1])/2).items():
            row[i] = v
        lines.append(reader.render(head,row))
    if rank:
        raise ValueError('excess index')
    files[name] = ('\n'.join(lines)+'\n').encode()
    return files


if __name__=='__main__':
    d = Path(sys.argv[2])
    d.mkdir()
    for k,b in decode(Path(sys.argv[1]).read_bytes()).items():
        with (d/k).open('xb') as f:
            f.write(b)
