"""Post hoc projection, algebraic and exhaustive checks of the sum channel."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
import io
import lzma
from pathlib import Path
import sys
import struct
import zipfile
from sum_reader import decode,invert
from joint_reader import parse
from synthesis import HERE
from scan import columns
from joint import program


def exhaustive():
    tests=0
    for m in range(1,5):
        for slopes in product(range(1,5),repeat=m):
            boundaries={F(0),F(3)}
            for a in slopes:
                boundaries.update(F(2*j+1,2*a) for j in range(a*3))
            order=sorted(boundaries)
            for p,q in zip(order,order[1:]):
                y=[round(a*(p+q)/2) for a in slopes]
                assert invert(slopes,sum(y))==y
                tests+=1
    return tests


def run():
    results=HERE/'results'
    law=parse(program(json.loads((results/'scan.json').read_text()),columns())[0])[1]
    indices=[18,20,27,34,35,24,23,22]
    program_bytes=b''
    for j in indices[3:]:
        fmt,p,q,d,k=law[j]
        program_bytes+=struct.pack('<Bd',((p+3)*7+q+3)*2+d,float(k))
    lines=next((HERE/'data').glob('*.tab')).read_text().splitlines()
    header,*rows=[[line.split()[j] for j in indices] for line in lines]
    target=('\n'.join(','.join(x) for x in [header]+rows)+'\n').encode()
    old=json.loads((results/'triples.json').read_text())
    assert sha256(target).hexdigest()==old['target_sha256']
    body=bytearray()
    sums=[]
    for row in rows:
        r,v,n,t,e,w,q,p=row
        mantissa,exponent=p.split('e')
        S=sum(int(x.replace('.','')) for x in [n,e,w,q,mantissa])
        sums.append(S)
        body+=struct.pack('<IIIB',int(F(r)*1000),int(F(v)*10000),S,int(exponent))
    blob=b'ZMS4'+program_bytes+lzma.compress(','.join(header).encode()+b'\n'+body)
    assert decode(blob)==target
    source=(HERE/'sum_reader.py').read_bytes()
    main=source.split(b'if __name__==')[0]+b"""import zipfile
with zipfile.ZipFile(sys.argv[0]) as f:
    sys.stdout.buffer.write(decode(f.read('data')))
"""
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr(zipfile.ZipInfo('__main__.py'),main,zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('data'),blob)
        cost=z.getinfo('__main__.py').compress_size
    app=buf.getvalue()
    report=dict(target=len(target),target_sha256=old['target_sha256'],rows=len(rows),
                sum_min=min(sums),sum_max=max(sums),sum_bytes=len(sums)*4,
                header=4,program=len(program_bytes),xz=len(blob)-49,packet=len(blob),
                source=len(source),pyz=len(app),deflated_code=cost,
                zip_overhead=len(app)-cost-len(blob),exhaustive=exhaustive())
    print(report)
    for k,b in {'sum.pyz':app,'sum.zms':blob,
                'sum.json':(json.dumps(report,indent=2)+'\n').encode()}.items():
        if '--write' in sys.argv:
            (results/k).write_bytes(b)
        assert b==(results/k).read_bytes()


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    run()
