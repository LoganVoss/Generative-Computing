"""Decode a learned rounded monomial program with a mixed-radix side channel."""
import math
import re
import struct
import sys
from fractions import Fraction as F
from pathlib import Path
import reader


def parse(program):
    a,b,c,count = program[:4]
    rules = {}
    for offset in range(4,4+count*11,11):
        j,fmt,op,scale = struct.unpack_from('<BBBd',program,offset)
        rules[j] = fmt,op//14-3,(op//2)%7-3,op%2,F(scale)
    return (a,b,c),rules


def grid(row,parents,rules):
    x,y,z = (F(row[k]) for k in parents)
    half = F(1,2*10**len(row[parents[2]].split('.')[1]))
    lo,hi = z-half,z+half
    cells,terms = {lo,hi},{}
    for j,(fmt,p,q,d,k) in rules.items():
        f = k*x**p*y**q
        places = fmt & 127
        exp = len(str(int(f*(z if d else 1))))-1 if fmt & 128 else 0
        s = f*F(10)**(places-exp)
        terms[j] = places,exp,s,d
        if d:
            first = math.floor(s*lo+F(1,2))
            stop = math.ceil(s*hi-F(1,2))
            cells.update((2*u+1)/(2*s) for u in range(first,stop))
    return terms, sorted(cells)


def render(terms,z):
    result = {}
    for j,(places,exp,s,d) in terms.items():
        n = round(s*(z if d else 1))
        a,b = divmod(n,10**places)
        result[j] = f'{a}.{b:0{places}d}' + ('e%+03d'%exp if exp else '')
    return result


def decode(data):
    if data[:4]!=b'ZMJ4':
        raise ValueError('version')
    m,n = struct.unpack_from('<HH',data,4)
    parents,rules = parse(data[8:8+m])
    rank = int.from_bytes(data[8+m:8+m+n],'little')
    files = reader.unpack(data[8+m+n:])
    name, = [k for k in files if k.endswith('.tab')]
    head,*rows = files[name].decode().splitlines()
    pos = [0]+[q.end() for q in re.finditer(r'\S+',head)]
    lines = [head]
    for line in rows:
        row = [line[a:b].strip() for a,b in zip(pos,pos[1:])]
        terms,edges = grid(row,parents,rules)
        rank,j = divmod(rank,len(edges)-1)
        for i,v in render(terms,(edges[j]+edges[j+1])/2).items():
            row[i] = v
        lines.append(reader.render(head,row))
    if rank:
        raise ValueError('excess rank')
    files[name] = ('\n'.join(lines)+'\n').encode()
    return files


if __name__=='__main__':
    d = Path(sys.argv[2])
    d.mkdir()
    for k,b in decode(Path(sys.argv[1]).read_bytes()).items():
        with (d/k).open('xb') as f:
            f.write(b)
