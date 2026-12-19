"""Recover the learned laws from the prefix scan. Encode the original two tables."""
import bisect
from collections import Counter
import io
import json
import math
import struct
import subprocess
import sys
import tempfile
import zipfile
from fractions import Fraction as F
from pathlib import Path
import joint_reader as jr
import reader
from study import DATA, ROOT, OUT, TABLES, encode, pretty, split, digest
from synthesis import box


def program(scan,training):
    scores=Counter(len(t['terms']) for t in scan['models'])
    best,=[t for t in scan['models'] if len(t['terms'])==max(scores)]
    code=bytes(best['parents']+[len(best['terms'])])
    for key,(p,q,d) in best['terms'].items():
        j=int(key)
        formats=set()
        for row in training:
            body,flag,_=row[j].partition('e')
            formats.add(len(body.split('.')[1])+128*bool(flag))
        fmt,=formats
        code+=struct.pack('<BBBd',j,fmt,((p+3)*7+q+3)*2+d,best['constants'][key])
    return code,dict(scores)


def encode_indices(rows,code):
    parents,rules=jr.parse(code)
    rank,volume,ind=0,1,1
    ledger=[]
    for row in rows:
        terms,edges=jr.grid(row,parents,rules)
        z=F(row[parents[2]])
        left,right=box(row[parents[2]])
        assert (left,right)==(edges[0],edges[-1])
        counts=[]
        ls,rs=left,right
        for k,(f,e,s,d) in terms.items():
            target=F(row[k])*F(10)**(f-e)
            if e:
                assert 10**f < s*left < s*right < 10**(f+1)-1
            if d:
                ls=max(ls,(target-F(1,2))/s)
                rs=min(rs,(target+F(1,2))/s)
                counts.append(1+math.ceil(s*right-F(1,2))-math.floor(s*left+F(1,2)))
            else:
                assert abs(s-target)<F(1,2)
        assert ls<rs
        x=(ls+rs)/2
        digit=bisect.bisect_right(edges,x)-1
        assert (edges[digit],edges[digit+1])==(ls,rs)
        assert all(v==row[k] for k,v in jr.render(terms,x).items())
        center=jr.render(terms,z)
        off=[j for j in center if row[j]!=center[j]]
        m=len(edges)-1
        rank+=digit*volume
        volume*=m
        ind*=math.prod(counts)
        ledger.append(dict(row=row[0],base=m,digit=digit,separate_counts=counts,
                           left=str(ls),right=str(rs),point_misses=off))
    bits=(volume-1).bit_length()
    proof=dict(bits=bits, separate_bits=(ind-1).bit_length(),log2=math.log2(volume),
               fixed_per_row=sum((r['base']-1).bit_length() for r in ledger),
               suffix_bits=(math.prod(r['base'] for r in ledger[70:])-1).bit_length(),
               rows=ledger)
    return rank.to_bytes((bits+7)//8,'little'),proof


def run():
    files={n:(DATA/n).read_bytes() for n in TABLES}
    cat,=[k for k in files if k.endswith('.tab')]
    header,rows,_=split(files[cat])
    plans={n:t['plans']['composed'] for n,t in json.loads(
        (OUT/'freeze.json').read_text())['tables'].items()}
    scan=json.loads((OUT/'scan.json').read_text())
    code,hist=program(scan,rows[:70])
    _,rules=jr.parse(code)
    rank,proof=encode_indices(rows,code)
    plans[cat]=[p for p in plans[cat] if p[0] not in rules]
    skeleton=[header]+[reader.render(header, ['_' if i in rules else x for i,x in enumerate(row)])
                       for row in rows]
    base,ledger=encode({**files,cat:('\n'.join(skeleton)+'\n').encode()},plans)
    assert not ledger['patch_lines']
    blob=b'ZMJ4'+struct.pack('<HH',len(code),len(rank))+code+rank+base
    assert jr.decode(blob)==files
    report=dict(bytes=len(blob),sha256=digest(blob),framing=8,instructions=len(code),
                rank=len(rank),skeleton=ledger,reader=sum((ROOT/p).stat().st_size for p in
                ('joint_reader.py','reader.py')),histogram=hist,proof=proof)
    b=io.BytesIO()
    main=(ROOT/'joint_reader.py').read_bytes().split(b"if __name__==")[0]
    main+=b"""import zipfile
root=Path(sys.argv[1])
root.mkdir()
with zipfile.ZipFile(sys.argv[0]) as z:
    for name,buf in decode(z.read('data')).items():
        with (root/name).open('xb') as out:
            out.write(buf)
"""
    with zipfile.ZipFile(b,'w') as app:
        for name,source in [('__main__.py',main),('reader.py',(ROOT/'reader.py').read_bytes())]:
            app.writestr(zipfile.ZipInfo(name),source,zipfile.ZIP_DEFLATED)
        app.writestr(zipfile.ZipInfo('data'),blob)
        cost=sum(p.compress_size for p in app.infolist()[:-1])
    bundle=b.getvalue()
    report.update(pyz=len(bundle),code=cost,zip_framing=len(bundle)-len(blob)-cost)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        (p/'app.pyz').write_bytes(bundle)
        subprocess.run([sys.executable,'-I','-S','app.pyz','out'],cwd=p,check=True)
        assert {f.name:f.read_bytes() for f in (p/'out').iterdir()}==files
    return {'joint.pyz':bundle,'joint.zmj':blob,'joint.json':pretty(report)}


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    for k,b in run().items():
        if '--write' in sys.argv:
            (OUT/k).write_bytes(b)
        assert (OUT/k).read_bytes()==b
        print(k,len(b))
