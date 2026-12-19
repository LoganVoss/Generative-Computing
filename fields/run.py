"""Transfer PAL rules to HD with paid axes. Separate in-image calibration arm."""
import functools
import json
import subprocess
import tempfile
from pathlib import Path
from reader import hashlib, struct, zlib, bz2, lzma, np, predict, sys
from search import calibrate, terms

HERE = Path(__file__).resolve().parent


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(p,d):
    p.write_text(json.dumps(d, sort_keys=True, indent=2)+'\n')


def parse(b):
    k = b.index(b'255\n')+4
    w,h = map(int,b[:k].splitlines()[-2].split())
    return b[:k], np.frombuffer(b[k:],'u1').reshape(h,w)


def pack(b):
    return min([b'\0'+b, b'\1'+zlib.compress(b,9,wbits=-15),
                b'\2'+bz2.compress(b),
                b'\3'+lzma.compress(b,format=lzma.FORMAT_RAW,
                  filters=[dict(id=lzma.FILTER_LZMA2, dict_size=1<<23)])],key=len)


def diff(a,k):
    return np.diff(a,axis=k,prepend=np.take(a,[0],axis=k)*0)


def axes(x,y):
    return min([b'\0'+pack(x.tobytes()+y.tobytes()),
                b'\1'+pack(diff(x,0).tobytes()+diff(y,0).tobytes())],key=len)


def patch(e):
    if not e.any():
        return b''
    k = np.flatnonzero(e)
    options = []
    if k.size*5 <= e.size:
        gaps = np.diff(k,prepend=0).astype('<u4')
        options.append(b'\4'+pack(gaps.tobytes()+e.ravel()[k].tobytes()))
    for m in range(4):
        d = e
        for axis in (0,1):
            if m >> axis & 1:
                d = diff(d,axis)
        options.append(bytes([m])+pack(d.tobytes()))
    return min(options,key=len)


def inputs(group):
    return {p.name:p.read_bytes() for p in sorted((HERE/'data').glob(group+'_*.pgm'))}


def train(out):
    plan = {}
    for name,b in inputs('PAL').items():
        header,a = parse(b)
        log,_,_ = calibrate(a,False)
        print(name,log,flush=True)
        plan[name[4:]] = dict(source=sha(b), trace=log)
    write(out/'freeze.json',dict(plans=plan, terms=len(terms()),
          scripts={n:sha((HERE/n).read_bytes()) for n in ['run.py','reader.py','search.py']}))


def verify(wire,originals):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d/'reader.py').write_bytes((HERE/'reader.py').read_bytes())
        (d/'archive').write_bytes(wire)
        subprocess.run([sys.executable, '-I', '-B', 'reader.py', 'archive', 'restored'],
                       cwd=td, check=True)
        if {p.name:p.read_bytes() for p in (d/'restored').iterdir()} != originals:
            raise ValueError('replay mismatch')


def score(group,out):
    freeze = json.loads((out/'freeze.json').read_text())
    if any(sha((HERE/n).read_bytes())!=h for n,h in freeze['scripts'].items()):
        raise ValueError('source mismatch')
    originals = inputs(group)
    modes = ['base','transfer','adaptive_base','adaptive']
    wire = {mode:bytearray(b'ZMF4'+bytes([len(originals)])) for mode in modes}
    report = dict(original=sum(map(len,originals.values())),
                  reader=(HERE/'reader.py').stat().st_size, files={})
    for name,b in originals.items():
        header,a = parse(b)
        h,w = a.shape
        j,i = np.ogrid[:h,:w]
        x,y = a[h//2],a[:,w//2]
        cross = axes(x,y)
        plan = freeze['plans'][name.split('_',1)[1]]['trace']
        log,take,anchors = calibrate(a,True)
        row = dict(source=sha(b), dimensions=[w,h], anchors=int(anchors.sum()),
                   calibration=int(take.sum()), heldout=int((~anchors&~take).sum()),
                   transfer_targets=int((~anchors).sum()), adaptive_steps=log, modes={})
        cache = {}
        for mode, p in zip(modes,[plan[0][0],plan[-1][0],log[0][0],log[-1][0]]):
            if p not in cache:
                e = a-predict(p,x,y,i,j)
                cache[p] = e, patch(e)
            e, errors = cache[p]
            ledger = dict(record=14,digest=32,name=len(name.encode()),header=len(header),
                          program=len(p),axes=len(cross),patch=len(errors))
            wire[mode] += struct.pack('<BBHHHHI',ledger['name'],len(p),w,h,len(header),len(cross),len(errors))
            wire[mode] += hashlib.sha256(b).digest()+name.encode()+p.encode()+header+cross+errors
            row['modes'][mode] = dict(program=p, ledger=ledger, total=sum(ledger.values()),
                   nonzero=int(np.count_nonzero(e)), off_cross=int(np.count_nonzero(e[~anchors])),
                   heldout_errors=int(np.count_nonzero(e[~anchors&~take])))
        report['files'][name]=row
        print(name, [(m['program'],m['nonzero'],m['total']) for m in row['modes'].values()],flush=True)
    report['modes']={}
    for mode,b in wire.items():
        verify(b,originals)
        rows = [r['modes'][mode] for r in report['files'].values()]
        ledger = {k:sum(r['ledger'][k] for r in rows) for k in rows[0]['ledger']}
        ledger['magic_count'] = 5
        if sum(ledger.values()) != len(b):
            raise ValueError('unbalanced')
        report['modes'][mode]=dict(ledger=ledger, size=len(b), sha256=sha(b))
        (out/(group+'_'+mode+'.zmf')).write_bytes(b)
    report['solid_xz']=len(lzma.compress(b''.join(originals.values()),preset=6))
    write(out/(group+'.json'),report)
    print(group, {k:len(v) for k,v in wire.items()})


if __name__ == '__main__':
    out = Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'results'
    out.mkdir(parents=True,exist_ok=True)
    if sys.argv[1]=='fit':
        train(out)
        score('PAL',out)
    elif sys.argv[1]=='test':
        score('HD',out)
    else:
        raise ValueError('fit or test')
