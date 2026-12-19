"""Build or validate the offline reader with a complete physical-byte ledger."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'release'


def targets():
    pats=('arrays/data/*/*.npz','fields/data/*.pgm','astro/data/*.tsv','astro/data/*.tab')
    return {p.relative_to(ROOT).as_posix():p.read_bytes() for pat in pats for p in sorted(ROOT.glob(pat))}


def source():
    s=(ROOT/'arrays/crosscheck.py').read_text()
    pick=lambda a,b:s[s.index(a):s.index(b)]
    # Specialize the independent verifier for these exact five programs.
    scalar=(pick('import argparse','def specification(')+pick('def npz(','def integer_design(')+
            pick('def expand(','def scalar_errors('))
    return {'__main__.py':(ROOT/'portable.py').read_bytes(),
            'scalar.py':scalar.encode(),'reader.py':(ROOT/'astro/reader.py').read_bytes(),
            'joint_reader.py':(ROOT/'astro/joint_reader.py').read_bytes(),
            'rec_reader.py':(ROOT/'fields/rec_reader.py').read_bytes()}


def build():
    cases=('arrays/results/fit.zma','arrays/results/test.zma','fields/results/HD.zmr',
           'fields/results/PAL.zmr','astro/results/joint.zmj')
    components={'streams': {Path(n).name:(ROOT/n).read_bytes() for n in cases},'reader':source()}
    paths=['arrays/data/fit/GPL-3.0.txt','fields/data/GPL-2.txt','fields/data/KDENLIVE-NOTICE.txt',
           'astro/data/LICENSE','astro/data/CATALOG.md']
    paths += ['arrays/data/'+d+'/'+f for d in ('fit','test') for f in ('DATA_PROVENANCE.md','NOTICE.txt')]
    components['notices']={'notices/'+k:(ROOT/k).read_bytes() for k in paths}
    f=io.BytesIO()
    ledger={}
    with zipfile.ZipFile(f,'w') as z:
        for key,items in components.items():
            ledger[key]={}
            for name,data in items.items():
                z.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_STORED if key=='streams' else zipfile.ZIP_DEFLATED)
                ledger[key][name]=z.getinfo(name).compress_size
    wire=f.getvalue()
    sums={k:sum(v.values()) for k,v in ledger.items()}
    sums['framing']=len(wire)-sum(sums.values())
    return wire,dict(total=len(wire),sha256=hashlib.sha256(wire).hexdigest(),ledger=ledger,parts=sums)


def check(wire):
    expected=targets()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        (root/'restore.pyz').write_bytes(wire)
        subprocess.run([sys.executable,'-I','-S','restore.pyz','out'],cwd=root,check=True)
        actual={f.relative_to(root/'out').as_posix():f.read_bytes() for f in (root/'out').rglob('*') if f.is_file()}
        if len(expected)!=112 or expected!=actual:
            raise ValueError('archive differs from sources')
    return dict(original=sum(map(len,expected.values())),files=len(expected),
                distinct_contents=len({hashlib.sha256(x).digest() for x in expected.values()}),
                mismatches=0)


def record():
    blob,stats=build()
    stats.update(check(blob))
    ledger=(json.dumps(stats,indent=2)+'\n').encode()
    for name,b in [('MeshIV.pyz',blob),('ledger.json',ledger)]:
        p=OUT/name
        if '--write' in sys.argv:
            p.write_bytes(b)
        if p.read_bytes()!=b:
            raise ValueError('byte ledger changed '+name)
    print(stats['parts'],stats['total'],'bytes, byte-for-byte verified')


if __name__=='__main__':
    record()
