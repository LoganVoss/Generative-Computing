"""Decode a Mesh IV field stream with no fitted data or encoder."""
import bz2
import hashlib
import io
import lzma
import struct
import sys
import zlib
from pathlib import Path
import numpy as np

OPS = {'+':np.add, '-':np.subtract, '>':np.maximum, '<':np.minimum}


def value(p, x, y, c):
    env = {'X':x, 'Y':y, 'C':c}
    stack = []
    for op in reversed(p):
        if op in env:
            stack.append(env[op])
        else:
            stack.append(OPS[op](stack.pop(), stack.pop()))
    if len(stack) != 1:
        raise ValueError('program length')
    return stack[0]


def features(i, j, w, h):
    return dict(i=i, j=j, I=w-1-i, J=h-1-j,
                x=np.abs(i-w//2), y=np.abs(j-h//2))


def gates(i, j, w, h):
    return {'a':True, 'l':i<w//2, 'r':i>=w//2, 't':j<h//2, 'b':j>=h//2}


def predict(program, x, y, i, j):
    w, h = len(x), len(y)
    c = int(x[w//2])
    a, b = x[i].astype('i4'), y[j].astype('i4')
    base, *rules = program.split('.')
    z = np.broadcast_to(value(base, a, b, c), np.broadcast_shapes(i.shape, j.shape))
    if rules:
        d = features(i,j,w,h)
        g = gates(i,j,w,h)
        for p in rules:
            hit = (d[p[0]] == d[p[1]]) & g[p[2]]
            z = np.where(hit, value(p[3:], a, b, c), z)
    return z.astype('u1')


def unpack(b):
    if b[0] == 0:
        return b[1:]
    if b[0] == 1:
        return zlib.decompress(b[1:], -15)
    if b[0] == 2:
        return bz2.decompress(b[1:])
    if b[0] == 3:
        return lzma.decompress(b[1:], format=lzma.FORMAT_RAW,
                               filters=[dict(id=lzma.FILTER_LZMA2, dict_size=1<<23)])
    raise ValueError('unknown stream')


def decode(blob):
    f = io.BytesIO(blob)
    if f.read(4) != b'ZMF4':
        raise ValueError('magic')
    count = f.read(1)[0]
    for _ in range(count):
        n, k, w, h, nh, na, ne = struct.unpack('<BBHHHHI', f.read(14))
        digest = f.read(32)
        name = f.read(n).decode()
        p = f.read(k).decode('ascii')
        header = f.read(nh)
        axes = f.read(na)
        residual = f.read(ne)
        if len(residual) != ne:
            raise ValueError('short read')
        v = np.frombuffer(unpack(axes[1:]), 'u1')
        x, y = v[:w], v[w:]
        if axes[0]:
            x, y = x.cumsum(dtype='u1'), y.cumsum(dtype='u1')
        j, i = np.ogrid[:h,:w]
        z = predict(p,x,y,i,j)
        if residual:
            mode = residual[0]
            b = unpack(residual[1:])
            if mode == 4:
                delta = np.zeros(h*w, dtype='u1')
                gaps = np.frombuffer(b, '<u4', len(b)//5)
                delta[gaps.cumsum()] = np.frombuffer(b[4*len(gaps):], 'u1')
                delta = delta.reshape(h,w)
            else:
                delta = np.frombuffer(b, 'u1').reshape(h,w)
                for axis in (0,1):
                    if mode >> axis & 1:
                        delta = delta.cumsum(axis=axis, dtype='u1')
            z = z + delta
        data = header + z.tobytes()
        if hashlib.sha256(data).digest() != digest:
            raise ValueError('integrity failure')
        yield name, data
    if f.read():
        raise ValueError('trailing bytes')


if __name__ == '__main__':
    root = Path(sys.argv[2])
    root.mkdir()
    for name, data in decode(Path(sys.argv[1]).read_bytes()):
        if not name or Path(name).name != name or name in ('.','..'):
            raise ValueError('unsafe path')
        with (root/name).open('xb') as out:
            out.write(data)
