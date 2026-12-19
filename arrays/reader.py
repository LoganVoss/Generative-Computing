"""Mesh IV array archive reader. No search module or development material required."""
import hashlib
import io
import json
import lzma
import struct
import sys
from pathlib import Path
import numpy as np

UNARY = dict(u=lambda x: np.unique(x, axis=0), t=np.transpose,
             s=lambda x: x.sum(axis=0), m=lambda x: x.max(axis=0),
             h=lambda x: x.min(axis=0), a=np.abs, n=np.negative,
             r=lambda x: np.arange(len(x)))
BINARY = {'e': np.equal.outer, '@': np.matmul, '/': np.divide,
          '*': np.multiply, '+': np.add, '-': np.subtract}


def evaluate(program, slots):
    stack = []
    for op in reversed(program):
        if op in UNARY:
            stack.append(UNARY[op](stack.pop()))
        elif op in BINARY:
            stack.append(BINARY[op](stack.pop(), stack.pop()))
        else:
            stack.append(slots[ord(op)-65])
    if len(stack) != 1:
        raise ValueError('invalid expression')
    return stack[0]


def column(program, slots, spec):
    dtype, shape, order = spec
    x = np.asarray(evaluate(program, slots), dtype=dtype)
    if x.shape != tuple(shape):
        raise ValueError('shape mismatch')
    return x.tobytes(order=order)


def xor(a, b):
    if len(a) != len(b):
        raise ValueError('patch size')
    return (np.frombuffer(a, 'u1') ^ np.frombuffer(b, 'u1')).tobytes()


def render(names, slots):
    buf = io.BytesIO()
    np.savez_compressed(buf, **dict(zip(names, slots)))
    return buf.getvalue()


def decode(blob):
    f = io.BytesIO(blob)
    if f.read(4) != b'ZMA4':
        raise ValueError('bad magic')

    def block():
        length, = struct.unpack('<I', f.read(4))
        raw = f.read(length)
        if len(raw) != length:
            raise ValueError('truncated stream')
        return io.BytesIO(lzma.decompress(raw) if raw else b'')

    meta = json.load(block())
    names = meta['keys']
    records = meta['records']
    slots = [[None]*len(names) for _ in records]
    for _ in names:
        j, size = f.read(2)
        program = f.read(size).decode('ascii')
        body = block()
        empty = not body.getbuffer().nbytes
        for k, (_, _, specs) in enumerate(records):
            dtype, shape, order = specs[j]
            dt = np.dtype(dtype)
            if dt.kind not in 'iufb' or slots[k][j] is not None:
                raise ValueError('bad slot')
            n = int(np.prod(shape))*dt.itemsize
            b = body.read(n)
            if program:
                pred = column(program, slots[k], specs[j])
                b = pred if empty else xor(pred, b)
            slots[k][j] = np.frombuffer(b, dt).reshape(shape, order=order)
        if body.read():
            raise ValueError('excess column bytes')
    if f.read():
        raise ValueError('trailing data')
    for (name, digest, _), row in zip(records, slots):
        b = render(names, row)
        if hashlib.sha256(b).hexdigest() != digest:
            raise ValueError(f'{name}: content mismatch. Check NumPy and zlib versions.')
        yield name, b


if __name__ == '__main__':
    root = Path(sys.argv[2])
    root.mkdir()
    for name, data in decode(Path(sys.argv[1]).read_bytes()):
        if not name or Path(name).name != name or name in ('.', '..'):
            raise ValueError('unsafe path')
        with (root/name).open('xb') as out:
            out.write(data)
