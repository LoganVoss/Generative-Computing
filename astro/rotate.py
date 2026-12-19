"""Rotate the paid coordinate of the same system. All 118 rows reused."""
from fractions import Fraction as F
import hashlib
import bisect
import math
import json
import sys
import io
import zipfile
import struct
import lzma
from pathlib import Path
from rotate_reader import partition,decode

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
order=[18,20,27,34,35,24,23,22]


def packet(header,rows,anchor):
    program=(OUT/'sum.zms').read_bytes()[4:49]
    rules=[(op//14-3,(op//2)%7-3,F(k)) for op,k in struct.iter_unpack('<Bd',program)]
    R=0
    M=1
    records=[]
    for row in rows:
        r,v,n,t,e,w,q,p=row
        a,b=int(F(r)*1000),int(F(v)*10000)
        mant,exp=p.split('e')
        targets=[int(x.replace('.','')) for x in [n,e,w,q,mant]]
        T=targets[anchor]
        time,f,edges=partition(a,b,int(exp),anchor,T,rules)
        lo=max((z-F(1,2))/k for z,k in zip(targets,f))
        hi=min((z+F(1,2))/k for z,k in zip(targets,f))
        assert lo<hi
        j=bisect.bisect_right(edges,(lo+hi)/2)-1
        assert (lo,hi)==(edges[j],edges[j+1])
        R+=M*j
        M*=len(edges)-1
        records.append(struct.pack('<IIIB',a,b,T,int(exp)))
    bits=(M-1).bit_length()
    rank=R.to_bytes((bits+7)//8,'little')
    planes=b''.join(bytes(v) for v in zip(*records))
    base=lzma.compress((','.join(header)+'\n').encode()+planes)
    buf=b'ZMR8'+struct.pack('<BH',anchor,len(rank))+program+rank+base
    return buf,dict(anchor=header[[2,4,5,6,7][anchor]],selector=anchor,
                     overhead=7,instructions=45,base=len(base),bits=bits,rank=len(rank),bytes=len(buf))


def run():
    head,*rows=[[r.split()[i] for i in order] for r in
        next((ROOT/'data').glob('*.tab')).read_text().splitlines()]
    target=('\n'.join(','.join(row) for row in [head]+rows)+'\n').encode()
    assert hashlib.sha256(target).hexdigest()==json.loads((OUT/'triples.json').read_text())['target_sha256']
    packets=[packet(head,rows,a) for a in range(5)]
    for b,d in packets:
        assert decode(b)==target
    wire,best=min(packets,key=lambda pair:len(pair[0]))
    source=(ROOT/'rotate_reader.py').read_bytes()
    main=source.split(b'if __name__==')[0]+b"""import zipfile
with zipfile.ZipFile(sys.argv[0]) as z:
    sys.stdout.buffer.write(decode(z.read('data')))
"""
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr(zipfile.ZipInfo('__main__.py'),main,zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('data'),wire)
        cost=z.getinfo('__main__.py').compress_size
    app=buf.getvalue()
    report=dict(candidates=[d for b,d in packets],best=best['anchor'],pyz=len(app),
                deflated_reader=cost,zip_framing=len(app)-len(wire)-cost,source=len(source))
    for k,b in {'rotate.json':(json.dumps(report,indent=2)+'\n').encode(),
                'rotate.pyz':app,'rotate.zmr8':wire}.items():
        if '--write' in sys.argv:
            (OUT/k).write_bytes(b)
        assert (OUT/k).read_bytes()==b
    print(report)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    run()
