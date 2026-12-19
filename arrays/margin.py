"""Independent conditional enumeration test on the two array fixture folders.

python3 -B margin.py path/to/arrays > margins.json

Only condition_index is coded. Compressed condition_n is supplied and charged.
This is a post-hoc control on permutation margins, not a substitute ZMA4 archive.
No hypothesis search, NPZ renderer, held-out fitting or framing of the overall
archive is performed by this test.
"""
import collections
import hashlib
import itertools
import json
import lzma
import math
from pathlib import Path
import struct
import sys
from zipfile import ZipFile


def require(ok):
    if not ok:
        raise ValueError("Margin or rank check failed")


def population(counts):
    return math.factorial(sum(counts)) // math.prod(math.factorial(c) for c in counts)


def encode(labels, margin):
    counts = list(margin)
    ways = population(counts)
    rank = 0
    n = sum(counts)
    require(n == len(labels))
    for value in labels:
        require(counts[value] > 0)
        rank += ways * sum(counts[:value]) // n
        ways = ways * counts[value] // n
        counts[value] -= 1
        n -= 1
    require(ways == 1 and not any(counts))
    return rank


def decode(rank, margin):
    counts = list(margin)
    ways = population(counts)
    require(0 <= rank < ways)
    labels = bytearray()
    for n in range(sum(counts), 0, -1):
        bucket = rank * n // ways
        skip = 0
        for value, count in enumerate(counts):
            if skip + count > bucket:
                break
            skip += count
        require(count > 0)
        labels.append(value)
        rank -= ways * skip // n
        ways = ways * count // n
        counts[value] -= 1
    require(ways == 1 and rank == 0)
    return bytes(labels)


def exhaustive():
    checked = 0
    for n in range(9):
        seen = collections.Counter()
        for row in itertools.product(range(3), repeat=n):
            counts = tuple(row.count(v) for v in range(3))
            rank = encode(row, counts)
            require(rank == seen[counts] and decode(rank, counts) == bytes(row))
            seen[counts] += 1
            checked += 1
        require(all(population(margin) == count for margin, count in seen.items()))
    return checked


def experiment(folder):
    labels, margins = [], bytearray()
    experiments = []
    encoded = bytearray()
    for unit in sorted(folder.glob("*.npz")):
        with ZipFile(unit) as z:
            x = z.read("condition_index.npy")[128:]
            count_bytes = z.read("condition_n.npy")[128:]
            codebook = z.read("condition_X.npy")[128:]
        require(len(set(struct.iter_unpack("<3d", codebook))) == 72)
        counts = struct.unpack("<72q", count_bytes)
        hist = collections.Counter(x)
        require(all(v == hist[k] and v > 0 for k, v in enumerate(counts)))
        size = population(counts)
        width = (size - 1).bit_length()
        rank = encode(x, counts)
        require(0 <= rank < size)
        labels.append(x)
        margins.extend(count_bytes)
        encoded.extend(rank.to_bytes((width+7)//8, "big"))
        experiments.append((math.log2(size), width))

    coded_counts = lzma.compress(bytes(margins), preset=6)
    count_stream = lzma.decompress(coded_counts)
    position = 0
    restored = []
    for counts in struct.iter_unpack("<72q", count_stream):
        nbytes = ((population(counts)-1).bit_length() + 7)//8
        rank = int.from_bytes(encoded[position:position+nbytes], "big")
        restored.append(decode(rank, counts))
        position += nbytes
    require(position == len(encoded) and restored == labels)
    return dict(units=len(labels), labels=sum(map(len, labels)),
                minimum_log2_M=min(e[0] for e in experiments),
                maximum_log2_M=max(e[0] for e in experiments),
                sum_log2_M=math.fsum(e[0] for e in experiments),
                unpadded_rank_bits=sum(e[1] for e in experiments),
                byte_aligned_ranks=len(encoded), counts_xz=len(coded_counts),
                two_payloads=len(encoded) + len(coded_counts),
                rank_payload_sha256=hashlib.sha256(encoded).hexdigest(),
                direct_labels_xz=len(lzma.compress(b"".join(labels), preset=6)))


if __name__ == "__main__":
    root = Path(sys.argv[1]) / "data"
    data = {name: experiment(root / name) for name in ("fit", "test")}
    data["exhaustive_ternary_words_through_length_8"] = exhaustive()
    print(json.dumps(data, sort_keys=True, indent=2))
