"""Storage controls and a declared file-length census. No packages required."""
from pathlib import Path
import sys
import sysconfig
import platform
import json
import lzma
import struct
import hashlib
import zlib
from bundle import targets, OUT, ROOT


def baseline(d):
    b=bytearray(b'ZLIT'+struct.pack('<I',len(d)))
    for name,x in sorted(d.items()):
        k=name.encode()
        b+=struct.pack('<HI',len(k),len(x))+k+hashlib.sha256(x).digest()+x
    stream=lzma.compress(b,preset=6)
    if lzma.decompress(stream)!=b:
        raise ArithmeticError('xz')
    return dict(source=sum(map(len,d.values())),files=len(d),framed_bytes=len(b),
                xz6=len(stream),sum_xz6=sum(len(lzma.compress(x,preset=6)) for x in d.values()))


def runtime():
    base=Path(sysconfig.get_path('stdlib'))
    std={p.resolve() for p in base.rglob('*') if p.is_file() and
         not set(p.relative_to(base).parts).intersection(['__pycache__','site-packages','dist-packages'])}
    lib=Path(sysconfig.get_config_var('LIBDIR') or '')/(sysconfig.get_config_var('LDLIBRARY') or '')
    inventory={'interpreter':{Path(sys.executable).resolve()},
               'libpython':{lib.resolve()} if lib.is_file() else set(),'standard_library':std}
    rows={k:dict(files=len(v),bytes=sum(p.stat().st_size for p in v)) for k,v in inventory.items()}
    total=sum(v['bytes'] for v in rows.values())
    return dict(python=platform.python_version(),platform=platform.system(),machine=platform.machine(),
                zlib=zlib.ZLIB_RUNTIME_VERSION,inventory=rows,total=total,
                with_capsule=total+(OUT/'MeshIV.pyz').stat().st_size)


if __name__=='__main__':
    files=targets()
    b={key:baseline({k:v for k,v in files.items() if k.startswith(key)})
       for key in ('arrays/data/test','arrays/data/fit','astro','fields','')}
    out=OUT/'controls.json'
    if '--write' in sys.argv:
        out.write_text(json.dumps(dict(xz=b,runtime=runtime()),indent=2)+'\n')
    if b!=json.loads(out.read_text())['xz']:
        raise ValueError('Different XZ output, check liblzma version')
    print('Baseline lengths match. Current runtime inventory',runtime())
