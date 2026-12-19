"""Exploratory replay. All images were seen before designing this search."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
import subprocess
import numpy as np
import zlib
from run import inputs, parse, HERE, pack, sha


def u(i):
    return bytes([i]) if i < 128 else bytes([128+(i&127)])+u(i>>7)


def difference(v,k):
    a = v.copy()
    a[k:] -= v[:-k]
    return a


def proposals(data,width):
    source = np.frombuffer(data,'u1')
    # Candidate displacements are short symbol offsets and line offsets.
    offsets = sorted(set(range(1,17)) | {k*width+d for k in (1,2,3,4,8,15)
                                         for d in range(-1,2)})
    layers = {():source}
    yield (),source
    for depth in range(3):
        ranks = {}
        for steps,v in layers.items():
            for k in offsets:
                t = tuple(sorted(steps+(k,)))
                if t not in ranks:
                    ranks[t] = np.count_nonzero(difference(v,k))
        layers = {}
        for t in sorted(ranks,key=lambda a:(ranks[a],a))[:5]:
            b = source
            for k in t:
                b = difference(b,k)
            yield t,b
            layers[t] = b


def variants(t,b):
    head = u(len(b))+u(len(t))+b''.join(map(u,t))
    idx = np.flatnonzero(b)
    if len(t) <= 1 or len(idx) > len(b)//8:
        z = pack(b.tobytes())
        yield head+b'\0'+z[:1]+u(0)+z[1:]
    if len(idx) and len(idx) <= len(b)//8:
        gaps = np.diff(idx,prepend=-1)
        planes = b''.join(((gaps>>j)&127).astype('u1').tobytes()
                          for j in range(0,len(b).bit_length(),7))
        varints = b''.join(u(int(i)) for i in gaps)
        a = b[idx]
        for m,(prefix,seq) in enumerate([(varints,a),(planes,a),
                              (varints,difference(a,1)),(planes,difference(a,1))],1):
            z = pack(prefix+seq.tobytes())
            yield head+bytes([m])+z[:1]+u(len(a))+z[1:]


def fit(pair):
    name,data = pair
    w = parse(data)[1].shape[-1]
    ranking = []
    for t,b in proposals(data,w):
        best = min(variants(t,b),key=len)
        ranking.append((len(best),t,best,int(np.count_nonzero(b))))
    cost,steps,packet,nnz = min(ranking)
    key = name.encode()
    wire = u(len(key))+key+u(cost)+packet+zlib.crc32(data).to_bytes(4,'little')
    return wire,dict(file=name,program=steps,nonzero=nnz,packet=cost,
                     framing=len(wire)-cost,total=len(wire),
                     by_depth=[min(v[0] for v in ranking if len(v[1])==d) for d in range(4)])


def run(out):
    with ProcessPoolExecutor(max_workers=4) as pool:
        for group in ['HD','PAL']:
            raw = inputs(group)
            records = list(pool.map(fit,raw.items()))
            wire = b'ZMR4'+u(len(records))+b''.join(p[0] for p in records)
            d = dict(files=[p[1] for p in records],header=5,bytes=len(wire),sha256=sha(wire),
                     reader=(HERE/'rec_reader.py').stat().st_size)
            if sum(r['total'] for r in d['files'])+d['header'] != len(wire):
                raise ArithmeticError('ledger')
            with tempfile.TemporaryDirectory() as td:
                a = Path(td)
                (a/'stream').write_bytes(wire)
                (a/'reader.py').write_bytes((HERE/'rec_reader.py').read_bytes())
                subprocess.run([sys.executable,'-I','-S','reader.py','stream','out'],cwd=a,check=True)
                if {p.name:p.read_bytes() for p in (a/'out').iterdir()}!=raw:
                    raise ValueError('replay')
            print(group,d,flush=True)
            (out/(group+'.zmr')).write_bytes(wire)
            (out/(group+'_recurrence.json')).write_text(json.dumps(d,indent=2)+'\n')


if __name__=='__main__':
    out = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'results'
    out.mkdir(parents=True,exist_ok=True)
    run(out)
