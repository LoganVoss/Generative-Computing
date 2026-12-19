"""Independent reader for the two pinned Mesh III integer demos only.

ZME1 layout follows the supplied Zenith_Mesh_III/compact.py specification.
Python 3.9+ requires libzstd, or use Python 3.14+ with compression.zstd.
Usage: python3 mesh3.py s1.zme NEW_DIRECTORY
"""
from hashlib import sha256
from io import BytesIO
import ctypes as ct
from ctypes.util import find_library
import lzma
import os
from pathlib import Path
import struct
import sys
import zlib

ARCHIVES = {
    "s1": "b2ba82b42d96035eddc1dd8ee200be22234797b4a4eeb11afb250e9fb83fd162",
    "s2": "77f3ffd321481879c34d07796f5ac9f7855108d1ecb0fc240aaa2f0b7741b984",
}


def require(test):
    if not test:
        raise ValueError("Unexpected Mesh III evidence")


def unzstd(data):
    try:
        from compression import zstd
    except ImportError:
        # The two authenticated residuals are each at most 65,010 bytes.
        library = os.getenv("LIBZSTD") or find_library("zstd")
        if not library:
            raise RuntimeError("Set LIBZSTD to the installed libzstd library")
        decompress = ct.CDLL(library).ZSTD_decompress
        decompress.argtypes = [ct.c_void_p, ct.c_size_t, ct.c_char_p, ct.c_size_t]
        decompress.restype = ct.c_size_t
        dest = ct.create_string_buffer(65536)
        count = decompress(dest, len(dest), data, len(data))
        require(count <= len(dest))
        return dest.raw[:count]
    return zstd.decompress(data)


class Stream(BytesIO):
    def take(self, n=1):
        value = self.read(n)
        require(len(value) == n)
        return value

    def number(self, n=1):
        return int.from_bytes(self.take(n), "little")

    def vu(self):
        digit = self.number()
        return digit if digit < 128 else digit - 128 + 128 * self.vu()

    def vs(self):
        a = self.vu()
        return -(a//2) - 1 if a % 2 else a//2

    def block(self):
        decode = {b"R": bytes, b"X": lzma.decompress, b"Z": zlib.decompress, b"S": unzstd}
        return Stream(decode[self.take()](self.read()))

    def overwrite(self, items, width, count):
        indices = []
        position = -1
        for _ in range(count):
            position += 1 + self.vu()
            indices.append(position)
        for position in indices:
            items[position] = self.number(width)
        require(not self.read())


def corrective(s, width, n, params):
    mode = s.take()
    if mode == b"B":
        require(s.number() == 4)
        data = s.block().read()
        require(len(data) == (n + 1)//2)
        digits = ((data[i//2] >> (4 * (i % 2))) & 15 for i in range(n))
        return [x//2 if x%2 == 0 else -1 - x//2 for x in digits]
    require(mode == b"P")
    values = [s.number(width), s.number(width)]
    count = s.vu()
    if params is not None:
        backend = s.getvalue()[s.tell()]
        fields = s.tell()  # The backend tag belongs to the residual body.
        half = 1 << (width*8 - 1)
        params.update(residual="P", steps=[(v ^ half) - half for v in values],
                      outliers=count, backend=chr(backend), fields=fields,
                      body=len(s.getvalue()) - fields)
    stream = s.block()
    flags = stream.take((n + 7)//8)
    residual = [values[(flags[i//8] >> (i % 8)) & 1] for i in range(n)]
    stream.overwrite(residual, width, count)
    return residual


def restore(body, parent, row):
    s = Stream(body)
    selector = s.take()
    if selector == b"R":
        require(parent == b"")
        return s.read()
    if selector == b"e":
        require(s.take() == b"E")
    if selector == b"N":
        require(s.number() == 5)
    width = s.number()
    n, tail = divmod(len(parent), width)
    require(tail == 0)
    layout = f"<{n}" + {1: "B", 2: "H", 4: "I"}[width]
    x = struct.unpack(layout, parent)
    if selector == b"O":
        step = 1 << s.number()
        require(s.vu() == 0)
        flip, bit = divmod(s.number(), 32)
        choice = [((v >> bit) & 1) ^ flip for v in x]
        extra = [0] * n
        mode = s.take()
        block = s.block()
        if mode == b"M":
            flags = block.take((n + 7)//8)
            require(not block.read())
            for i in range(n):
                choice[i] ^= (flags[i//8] >> (7 - i%8)) & 1
        else:
            require(mode == b"G")
            block.overwrite(extra, width, block.vu())
        target = [v + step*(2*q - 1) + r for v, q, r in zip(x, choice, extra)]
    else:
        require(selector in (b"e", b"N"))
        if selector == b"e":
            lag = s.vs()
        else:
            require(s.vu() == n and s.take(3) == bytes(3))
            lag = 0
        gain, bias = s.vs(), s.number(width)
        target = [gain*x[(i-lag)%n] + bias for i in range(n)]
        params = None
        if selector == b"N":
            row["params"] = params = dict(rule="affine parent", lag=lag, slope=gain,
                                           intercept=bias, layout=0, width=width,
                                           big_endian=0, words=n, offset=0, tail=0)
        mode = b"N"
        if selector == b"e":
            mode = s.take()
            require(mode in (b"0", b"N"))
            if mode == b"N":
                require(s.take(3) == bytes([78,0,width]) and s.vu() == n and s.take(2) == bytes(2))
        if mode == b"N":
            residual = corrective(s, width, n, params)
            target = [v + r for v, r in zip(target, residual)]
    require(not s.read())
    return struct.pack(layout, *(v % (256**width) for v in target))


def replay(archived):
    """Return files and an independently measured ledger. No fixture data."""
    digest = sha256(archived).hexdigest()
    require(digest in ARCHIVES.values())
    s = Stream(archived)
    require(s.take(4) == b"ZME1")
    count = s.vu()
    ledger = {"header": s.tell(), "rows": [], "sha256": digest}
    pending = {}
    for slot in range(1, count + 1):
        offset = s.tell()
        length = s.vu()
        row = {"slot": slot, "name_field": s.tell() - offset, "name": length}
        name = s.take(length).decode("ascii")
        require(name.isascii() and len(name) == 7 and name[:3].isdigit() and name[3:] == ".bin")
        tag = s.take(16)
        row["integrity"] = len(tag)
        start = s.tell()
        ref = s.vu()
        row.update(parent=ref, parent_field=s.tell() - start)
        start = s.tell()
        size = s.vu()
        row["length_field"] = s.tell() - start
        body = s.take(size)
        row.update(tag=chr(body[0]), selector=1, packet_after_selector=len(body) - 1)
        row["record"] = s.tell() - offset
        ledger["rows"].append(row)
        pending[slot] = (name, ref, body, tag, row)
    ledger["total"] = s.tell()
    require(s.tell() == len(archived))
    result, data = {}, {0: b""}
    while pending:
        ready = [key for key, value in pending.items() if value[1] in data]
        require(ready)
        for slot in ready:
            name, ref, packet, tag, row = pending.pop(slot)
            restored = restore(packet, data[ref], row)
            digest = sha256(restored)
            require(name not in result and digest.digest()[:16] == tag)
            row.update(raw=len(restored), id=digest.hexdigest())
            data[slot] = result[name] = restored
    return result, ledger


if __name__ == "__main__":
    source, dest = map(Path, sys.argv[1:])
    files, measured = replay(source.read_bytes())
    dest.mkdir(parents=True)
    for name, payload in files.items():
        with (dest / name).open("xb") as out:
            out.write(payload)
    print(f"{len(files)} files, {sum(map(len, files.values())):,} bytes restored")
