"""Receiver for the bundled evidence streams. No NumPy or fit files needed."""
import io
import json
import lzma
import math
from pathlib import Path
import struct
import sys
import zipfile
import scalar
import joint_reader
import rec_reader


def arrays(blob):
    f=io.BytesIO(blob)
    scalar.check(f.read(4)==b'ZMA4','array magic')
    def read():
        size,=struct.unpack('<I',f.read(4))
        return io.BytesIO(lzma.decompress(f.read(size)) if size else b'')
    meta=json.load(read())
    records=meta['records']
    scalar.check(meta['keys']==scalar.KEYS,'schema')
    literals=[{} for _ in records]
    seen=set()
    for _ in scalar.KEYS:
        j,n=f.read(2)
        expr=f.read(n).decode('ascii')
        scalar.check(j not in seen and expr==scalar.PROGRAMS.get(j,''),'uncompiled expression')
        scalar.check({ord(c)-65 for c in expr if c.isupper()}<=seen,'forward dependency')
        seen.add(j)
        data=read()
        if not expr:
            for (_,_,spec),slot in zip(records,literals):
                fmt,shape,_=spec[j]
                slot[j]=data.read(int(fmt[2:])*math.prod(shape))
        scalar.check(not data.read(),'unexpected body')
    scalar.check(not f.read(),'trailing data')
    for (name,digest,spec),slot in zip(records,literals):
        c,labels,y=scalar.literals(slot)
        counts,sums=scalar.tally(labels,y)
        raw=scalar.npz(scalar.expand(slot,c,labels,counts,sums),spec)
        scalar.check(scalar.digest(raw)==digest,'container mismatch, check zlib build')
        yield name,raw


def all_files(z):
    for split in ['fit','test']:
        for n,b in arrays(z.read(split+'.zma')):
            yield 'arrays/data/'+split,n,b
    for n,b in joint_reader.decode(z.read('joint.zmj')).items():
        yield 'astro/data',n,b
    for group in ['HD','PAL']:
        for n,b in rec_reader.decode(z.read(group+'.zmr')):
            yield 'fields/data',n,b


if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir()
    count=size=0
    with zipfile.ZipFile(sys.argv[0]) as z:
        for folder,n,b in all_files(z):
            if not n or Path(n).name!=n or n in ('.','..'):
                raise ValueError('unsafe path')
            d=root/folder
            d.mkdir(parents=True,exist_ok=True)
            with (d/n).open('xb') as f:
                f.write(b)
            count+=1
            size+=len(b)
    print(f'Restored {count} files, {size:,} bytes')
