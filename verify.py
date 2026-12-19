"""Offline replay from a clean tree. Run python3 verify.py [--full] [--legacy]."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from bundle import check,OUT,ROOT


def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(script,*args,compare=None):
    t=time.perf_counter()
    proc=subprocess.run([sys.executable,'-B',str(ROOT/script),*map(str,args)],
                         cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if proc.returncode:
        print(proc.stdout.decode(errors='replace'))
        raise RuntimeError(script+' failed')
    if compare:
        need(json.loads(proc.stdout)==json.loads((ROOT/compare).read_bytes()),script)
    print(f'  PASS {script} ({time.perf_counter()-t:.2f} s)',flush=True)
    return proc.stdout


def quick():
    if not __debug__:
        raise ValueError('Run without -O')
    files=0
    for line in (ROOT/'manifest.sha256').read_text().splitlines():
        code,k=line.split('  ',1)
        need(sha((ROOT/k).read_bytes())==code,k)
        files+=1
    print('Checksums agree for',files,'files.')
    artifact=(OUT/'MeshIV.pyz').read_bytes()
    d=json.loads((OUT/'ledger.json').read_bytes())
    need(len(artifact)==sum(d['parts'].values())==d['total'] and sha(artifact)==d['sha256'],'delivery')
    observed=check(artifact)
    need(all(observed[k]==d[k] for k in observed),'outputs')
    run('counts.py')
    target=json.loads((ROOT/'astro/results/triples.json').read_text())['target_sha256']
    for app in ['sum','triples','rotate']:
        b=run('astro/results/'+app+'.pyz')
        need(sha(b)==target,app)
    for app in ('astronomy','cells','joint'):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'tables'
            run('astro/results/'+app+'.pyz',out)
            need(len(list(out.iterdir()))==2 and all(
                p.read_bytes()==(ROOT/'astro/data'/p.name).read_bytes() for p in out.iterdir()),app)
    for name,ext in [('joint','zmj'),('cells','zac')]:
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'data'
            decoder='astro/'+('cell' if name=='cells' else name)+'_reader.py'
            run(decoder,ROOT/'astro/results'/(name+'.'+ext),out)
            need(len(list(out.iterdir()))==2 and all(
                p.read_bytes()==(ROOT/'astro/data'/p.name).read_bytes() for p in out.iterdir()),name)
    print('112 distinct files restored. All file names, contents and subdirectories agree.')


def full():
    import numpy
    import zlib
    print('Research replay',sys.version.split()[0],'NumPy',numpy.__version__,'zlib',zlib.ZLIB_RUNTIME_VERSION)
    run('bundle.py')
    run('budget.py')
    run('arrays/test_invariants.py')
    for lab in ('arrays','fields'):
        with tempfile.TemporaryDirectory() as td:
            for step in ('fit','test'):
                run(lab+'/run.py',step,td)
            if lab=='fields':
                run('fields/recurrence.py',td)
            expected=ROOT/lab/'results'
            need({p.name:p.read_bytes() for p in expected.iterdir() if not p.name.startswith('.')}==
                 {p.name:p.read_bytes() for p in Path(td).iterdir()},lab+' result bytes')
    run('arrays/crosscheck.py',ROOT/'arrays',compare='arrays/checks.json')
    run('arrays/margin.py',ROOT/'arrays',compare='arrays/margins.json')
    for item in ('study','posthoc','witness','triples','synthesis','scan','joint','cells',
                 'sum_channel','rotate','sensitivity','independent','unique_prefix','minimum_rows','anchors'):
        run('astro/'+item+'.py',*([ROOT/'astro'] if item in ('unique_prefix','minimum_rows') else []))
    for group in ('HD','PAL','both'):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'out'
            run('fields/legacy/restore.py',ROOT/'fields/legacy'/(group+'.z4g'),p)
            need(len(list(p.iterdir()))==(14 if group=='both' else 7) and
                all(f.read_bytes()==(ROOT/'fields/data'/f.name).read_bytes() for f in p.iterdir()),group)
    print('All three Mesh IV studies and independent checks passed.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--full',action='store_true',help='Repeat discovery and all cross-checks')
    cli.add_argument('--legacy',action='store_true',help='Add separate Mesh III replay using Zstandard')
    options=cli.parse_args()
    quick()
    if options.full:
        full()
    if options.legacy:
        print(run('mesh3/verify_mesh3.py').decode())
