"""Exploratory causal programs on entire byte strings. Standard library only."""
import bz2
import io
import lzma
from pathlib import Path
import sys
import zlib


def integer(f):
    v = s = 0
    while True:
        u = f.read(1)[0]
        v |= (u & 127) << s
        if u < 128:
            return v
        s += 7


def restore(buf):
    f = io.BytesIO(buf)
    n = integer(f)
    steps = [integer(f) for _ in range(integer(f))]
    mode, rep = f.read(2)
    m = integer(f)
    b = f.read()
    if rep == 1:
        b = zlib.decompress(b, -15)
    if rep == 2:
        b = bz2.decompress(b)
    if rep == 3:
        b = lzma.decompress(b, format=3, filters=[dict(id=33,dict_size=1<<23)])
    if not mode:
        a = bytearray(b)
    else:
        a = bytearray(n)
        p = -1
        if mode & 1:
            g = io.BytesIO(b)
            gaps = (integer(g) for _ in range(m))
        else:
            gaps = (sum(b[j*m+i] << (7*j) for j in range((n.bit_length()+6)//7))
                    for i in range(m))
        q = bytearray(b[-m:])
        if mode > 2:
            for i in range(1,m):
                q[i] = (q[i]+q[i-1]) & 255
        for k,v in zip(gaps,q):
            p += k
            a[p] = v
    for lag in reversed(steps):
        for i in range(lag,n):
            a[i] = (a[i]+a[i-lag]) & 255
    if len(a)!=n:
        raise ValueError('size')
    return bytes(a)


def decode(blob):
    f = io.BytesIO(blob)
    if f.read(4) != b'ZMR4':
        raise ValueError('magic')
    for _ in range(integer(f)):
        name = f.read(integer(f)).decode()
        b = restore(f.read(integer(f)))
        if zlib.crc32(b) != int.from_bytes(f.read(4),'little'):
            raise ValueError('checksum')
        yield name,b
    if f.read():
        raise ValueError('trailing')


if __name__=='__main__':
    root = Path(sys.argv[2])
    root.mkdir()
    for name,b in decode(Path(sys.argv[1]).read_bytes()):
        if not name or Path(name).name!=name or name in ('.','..'):
            raise ValueError('path')
        with (root/name).open('xb') as out:
            out.write(b)
