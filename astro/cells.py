"""Exploratory joint quantization. All 118 rows are reused after formula audit."""
import bisect
import io
import json
import math
import subprocess
import sys
import tempfile
import zipfile
from fractions import Fraction as F
from pathlib import Path
import cell_reader as cr
import reader
import witness
from study import DATA, ROOT, OUT, TABLES, encode, pretty, split, digest


def index(rows, header):
    rank, volume, independent = 0,1,1
    ledger = []
    labels = header.split()
    for row in rows:
        r,v,n = [F(row[i]) for i in [18,20,27]]
        t,e,s,edges,ticks = cr.intervals(r,v,n)
        if not (10**6 < s[0]*edges[0] < s[0]*edges[-1] < 10**7-1):
            raise ValueError('momentum crosses a decade')
        lo,hi = edges[0],edges[-1]
        for i,scale in zip(cr.FIELDS,s):
            target = F(row[i])*(F(10)**(6-e) if i==22 else 1000000)
            lo,hi = max(lo,(target-F(1,2))/scale),min(hi,(target+F(1,2))/scale)
        if not lo < hi:
            raise ValueError('no common density')
        x = (lo+hi)/2
        j = bisect.bisect_right(edges,x)-1
        assert (edges[j],edges[j+1])==(lo,hi)
        assert all(row[k]==val for k,val in cr.reported(t,e,s,x).items())
        # A second exact check uses rigorous endpoints for pi, not the
        # decimal constant in the decoder.
        margin = witness.verify(dict(zip(labels,row)),[r,v,x])
        m = len(edges)-1
        ind = math.prod(len(q)+1 for q in ticks)
        rank += j*volume
        volume *= m
        independent *= ind
        ledger.append(dict(row=row[0],radix=m,digit=j,individual=[len(q)+1 for q in ticks],
                           lower=float(lo),upper=float(hi),slack_ULP=float(margin)))
    bits = (volume-1).bit_length()
    return rank.to_bytes((bits+7)//8,'little'), dict(
        bits=bits,independent_joint_bits=(independent-1).bit_length(),
        fixed_per_row_bits=sum((x['radix']-1).bit_length() for x in ledger),
        log_volume=math.log2(volume),rows=ledger)


def encode_all():
    plans = {n:t['plans']['composed'] for n,t in json.loads(
        (OUT/'freeze.json').read_text())['tables'].items()}
    files = {n:(DATA/n).read_bytes() for n in TABLES}
    cat = witness.CAT
    header,rows,_ = split(files[cat])
    rank,proof = index(rows,header)
    omit = set(cr.FIELDS)|{34}
    plans[cat] = [p for p in plans[cat] if p[0] not in omit]
    out = [header]
    for row in rows:
        # A sentinel preserves split() alignment while charging the complete
        # primary archive. All five cells are overwritten by the decoder.
        out.append(reader.render(header,['_' if i in omit else x for i,x in enumerate(row)]))
    base,ledger = encode({**files,cat:('\n'.join(out)+'\n').encode()},plans)
    assert not ledger['patch_lines']
    blob = b'ZAC4'+len(rank).to_bytes(2,'little')+rank+base
    assert cr.decode(blob)==files
    report = dict(bytes=len(blob),sha256=digest(blob),framing=6,rank=len(rank),
                  skeleton=ledger,reader=sum((ROOT/p).stat().st_size for p in
                                            ('cell_reader.py','reader.py')),proof=proof)
    b = io.BytesIO()
    source = (ROOT/'cell_reader.py').read_bytes().split(b"if __name__==")[0]
    source += b"""import zipfile
root=Path(sys.argv[1])
root.mkdir()
with zipfile.ZipFile(sys.argv[0]) as z:
    for name,buf in decode(z.read('data')).items():
        with (root/name).open('xb') as out:
            out.write(buf)
"""
    with zipfile.ZipFile(b,'w') as z:
        for name,data in [('__main__.py',source),('reader.py',(ROOT/'reader.py').read_bytes())]:
            z.writestr(zipfile.ZipInfo(name),data,zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('data'),blob)
        code = sum(p.compress_size for p in z.infolist()[:-1])
    bundle=b.getvalue()
    report.update(pyz=len(bundle),code=code,zip_framing=len(bundle)-len(blob)-code)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        (p/'app.pyz').write_bytes(bundle)
        subprocess.run([sys.executable,'-I','-S','app.pyz','out'],cwd=p,check=True)
        assert {f.name:f.read_bytes() for f in (p/'out').iterdir()}==files
    return {'cells.pyz':bundle,'cells.zac':blob,'cells.json':pretty(report)}


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    for k,b in encode_all().items():
        if '--write' in sys.argv:
            (OUT/k).write_bytes(b)
        assert (OUT/k).read_bytes()==b
        print(k,len(b))
