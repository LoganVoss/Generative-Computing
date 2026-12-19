"""Read a trusted framed sequence of Zenith 442 spatial packets."""
from pathlib import Path
from subprocess import check_output
import sys
reader = Path(__file__).with_name('legacy.py')
out = Path(sys.argv[2])
out.mkdir()
with open(sys.argv[1], 'rb') as f:
    if f.read(4) != b'Z4G1':
        raise ValueError('version')
    for _ in range(f.read(1)[0]):
        name = f.read(f.read(1)[0]).decode()
        if not name or Path(name).name != name:
            raise ValueError('name')
        data = f.read(int.from_bytes(f.read(2), 'big'))
        raster = check_output([sys.executable, '-I', '-S', reader], input=data)
        with (out/name).open('xb') as dest:
            dest.write(raster)
    if f.read(1):
        raise ValueError('trailing bytes')
