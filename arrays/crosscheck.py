"""Post-fit checks of the two trusted ZMA4 array streams. Python 3.9+, stdlib.

python3 -B crosscheck.py path/to/arrays > checks.json
This is a specialized independent test of the five transmitted expressions.
No search, NumPy, training code, or original reader is executed.
"""
import argparse
import collections
import hashlib
import io
import json
import lzma
import math
from pathlib import Path
import random
import struct
import zipfile
import zlib

KEYS = ["X", "Y", "condition_X", "normalized_X", "scale", "condition_index",
        "condition_n", "sums", "fold", "val_masks"]
PROGRAMS = {0: "@eFuFC", 3: "/CE", 4: "mC", 6: "seFuF", 7: "@euFFB"}


def check(test, context):
    if not test:
        raise ValueError(context)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def specification(n):
    return [["<f8", [n, 3], "C"], ["<u2", [n, 15], "F"], ["<f8", [72, 3], "C"],
            ["<f8", [72, 3], "C"], ["<f8", [3], "C"], ["|u1", [n], "C"],
            ["<i8", [72], "C"], ["<f8", [72, 15], "C"], ["|i1", [72], "C"],
            ["|b1", [4, 72], "C"]]


def read_stream(root, split, freeze):
    result = root / "results"
    report = json.loads((result / (split + ".json")).read_bytes())
    raw = (result / (split + ".zma")).read_bytes()
    full = report["modes"]["full"]
    check(digest(raw) == full["sha256"] and len(raw) == full["bytes"], split)
    stream = io.BytesIO(raw)
    check(stream.read(4) == b"ZMA4", "magic")

    def block():
        length, = struct.unpack("<I", stream.read(4))
        value = stream.read(length)
        check(len(value) == length, "short block")
        return value

    head = block()
    schema = json.loads(lzma.decompress(head))
    records = schema["records"]
    check(schema["keys"] == KEYS, "schema")
    originals = sorted((root / "data" / split).glob("*.npz"))
    check([p.name for p in originals] == [row[0] for row in records], "archive names")
    check(report["hashes"] == {n: h for n, h, specs in records}, "manifest")
    if split == "fit":
        check(report["hashes"] == freeze["fit_files"], "fit manifest")
    for name, _, specs in records:
        check(specs == specification(specs[5][1][0]), name)
    count = len(KEYS)
    ledger = dict(header=8, schema_names_shapes_digests_xz=len(head),
                  slot_and_code_lengths=2*count, body_lengths=4*count,
                  instructions=0, patches_xz=0, literals_xz=0)
    slots = [{} for _ in records]
    previous = set()
    actions = []
    for _ in KEYS:
        j, size = stream.read(2)
        program = stream.read(size).decode("ascii")
        actions.append([j, program])
        check(j < count and j not in previous, "duplicate slot")
        check(program == PROGRAMS.get(j, ""), "unexpected program")
        deps = {ord(c)-65 for c in program if c.isupper()}
        check(deps <= previous, "unavailable parent")
        previous.add(j)
        ledger["instructions"] += size
        packet = block()
        if program:
            check(not packet, "unexpected correction")
            continue
        ledger["literals_xz"] += len(packet)
        values = io.BytesIO(lzma.decompress(packet))
        for (_, _, specs), slot in zip(records, slots):
            dtype, shape, _ = specs[j]
            length = int(dtype[2:]) * math.prod(shape)
            slot[j] = values.read(length)
            check(len(slot[j]) == length, "short literal")
        check(not values.read(), "extra literal data")
    check(actions == freeze["modes"]["full"][1], "choice differs from fit")
    check(not stream.read() and sum(ledger.values()) == len(raw), "trailing bytes")
    check(ledger == full["ledger"], "ledger")
    return list(zip(records, originals, slots)), ledger


def npz(parts, specs):
    # Recreate the observed NPY v1.0 headers and ZIP64 local record layout.
    # The compressed data still depend on the system DEFLATE implementation.
    data = bytearray()
    central = bytearray()
    for i, (kind, shape, order) in enumerate(specs):
        name = (KEYS[i] + ".npy").encode("ascii")
        text = ("{'descr': %r, 'fortran_order': %r, 'shape': %r, }" %
                (kind, order == "F", tuple(shape))).encode("ascii")
        check(len(text) <= 117, "NPY header too long")
        item = b"\x93NUMPY\x01\x00\x76\x00" + text.ljust(117) + b"\n" + parts[i]
        encoder = zlib.compressobj(wbits=-15)
        packed = encoder.compress(item) + encoder.flush()
        crc = zlib.crc32(item)
        offset = len(data)
        extra = struct.pack("<HHQQ", 1, 16, len(item), len(packed))
        data.extend(struct.pack("<4s5H3I2H", b"PK\x03\x04", 45, 0, 8, 0, 33, crc,
                                0xffffffff, 0xffffffff, len(name), len(extra)))
        data.extend(name + extra + packed)
        central.extend(struct.pack("<4s6H3I5H2I", b"PK\x01\x02", 0x32d, 45, 0, 8,
                                   0, 33, crc, len(packed), len(item), len(name),
                                   0, 0, 0, 0, 0o600 << 16, offset))
        central.extend(name)
    end = struct.pack("<4s4H2IH", b"PK\x05\x06", 0, 0, len(specs), len(specs),
                      len(central), len(data), 0)
    return bytes(data + central + end)


def tally(labels, observations):
    counts = [0] * 72
    totals = [[0] * 15 for _ in counts]
    for label, row in zip(labels, observations):
        counts[label] += 1
        bucket = totals[label]
        for k, value in enumerate(row):
            bucket[k] += value
    return counts, totals


def literals(parts):
    c = list(struct.iter_unpack("<3d", parts[2]))
    labels = parts[5]
    check(sorted(set(labels)) == list(range(len(c))), "group ranks")
    # Input Y is stored in Fortran order, one full time-bin column at a time.
    y = list(zip(*struct.iter_unpack(f"<{len(labels)}H", parts[1])))
    check(len(y) == len(labels) and len(y[0]) == 15, "row count")
    return c, labels, y


def integer_design(design):
    # IEEE binary64 represents exact dyadic rationals. Scale only by shifts.
    ratios = [[x.as_integer_ratio() for x in row] for row in design]
    exponent = max(d.bit_length()-1 for row in ratios for _, d in row)
    numerators = [[n << (exponent - (d.bit_length()-1)) for n, d in row]
                  for row in ratios]
    return exponent, numerators


def product(design, responses):
    check(len(design) == len(responses), "product shape")
    exponent, numerators = integer_design(design)
    result = [[0]*15 for _ in range(3)]
    products = 0
    for x, y in zip(numerators, responses):
        for i in range(3):
            for j in range(15):
                result[i][j] += x[i] * y[j]
                products += 1
    return (exponent, result), products


def compressed_query(parts):
    # Only the three literal slots B, C and F. X and sums do not exist yet.
    c, labels, y = literals(parts)
    counts, sums = tally(labels, y)
    value, products = product(c, sums)
    return value, products, c, labels, y, counts, sums


def expand(parts, c, labels, counts, sums):
    maxima = list(map(max, zip(*c)))
    normal = [[v/m for v, m in zip(row, maxima)] for row in c]
    result = parts.copy()
    result[0] = b"".join(struct.pack("<3d", *c[j]) for j in labels)
    result[3] = b"".join(struct.pack("<3d", *row) for row in normal)
    result[4] = struct.pack("<3d", *maxima)
    result[6] = struct.pack("<72q", *counts)
    result[7] = b"".join(struct.pack("<15d", *row) for row in sums)
    return result


def scalar_errors(predicted, target):
    return sum(a != b for p, q in zip(predicted, target) for a, b in zip(p, q))


def challenge(name, c, labels, y, counts, sums, reference, repeats):
    # Positive control. Relabel groups and reorder the codebook consistently.
    permutation = [(i + 17) % 72 for i in range(72)]
    remapped = [permutation[j] for j in labels]
    codebook = [None]*72
    for i, j in enumerate(permutation):
        codebook[j] = c[i]
    freq, rows = tally(remapped, y)
    check(all(freq[j] == counts[i] and rows[j] == sums[i]
              for i, j in enumerate(permutation)), "relabelled summaries")
    check([codebook[j] for j in remapped] == [c[i] for i in labels], "relabelled X")
    check(product(codebook, rows)[0] == reference, "relabelled query")

    # Negative control. Preserve the label histogram and every observed Y.
    # Only the association between observations and groups is disturbed.
    trials = []
    for r in range(repeats):
        rng = random.Random("MeshIV.assignment.v1/" + name + "/" + str(r))
        permuted = list(labels)
        rng.shuffle(permuted)
        histogram, perturbed = tally(permuted, y)
        check(histogram == counts, "margin failure")
        different = sum(c[a] != c[b] for a, b in zip(labels, permuted))
        loss = scalar_errors(perturbed, sums)
        trials.append((different, loss))
    return trials


def audit_unit(record, original, parts, repeats):
    name, expected, specs = record
    query, reduced, c, labels, y, counts, sums = compressed_query(parts)
    regenerated = expand(parts, c, labels, counts, sums)
    serialized = npz(regenerated, specs)
    raw = original.read_bytes()
    check(digest(raw) == expected, name + " input hash")
    check(serialized == raw, name + " ZIP mismatch (check zlib)")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        actual = [archive.read(key + ".npy")[128:] for key in KEYS]
    check(all(regenerated[j] == b for j, b in enumerate(actual)), name + " payload")
    x = list(struct.iter_unpack("<3d", actual[0]))
    direct_y = list(zip(*struct.iter_unpack(f"<{len(x)}H", actual[1])))
    dense, cost = product(x, direct_y)
    check(query == dense, name + " rational query")
    trials = challenge(name, c, labels, y, counts, sums, query, repeats)
    metrics = dict(units=1, trial_rows=len(labels), original_bytes=len(raw),
                   generated_bytes=sum(len(actual[j]) for j in PROGRAMS),
                   exact_generated_arrays=len(PROGRAMS), exact_arrays=len(actual),
                   exact_query_entries=45, direct_products=cost,
                   grouped_products=reduced, grouping_additions=15*len(labels),
                   summarized_counts=72*15, relabelled_exact_units=1)
    return dict(metrics=metrics, hashes=list(map(digest, actual)), controls=trials,
                exponent=query[0], query_sha256=digest(json.dumps(query).encode()))


def session(name):
    return Path(name).stem.rsplit("_", 1)[0]


def day(name):
    return name.split("_")[0]


def summary(items, repeats):
    total = collections.Counter()
    for unit in items.values():
        total.update(unit["metrics"])
    result = dict(total)
    result["sessions"] = len(set(map(session, items)))
    result["dates"] = len(set(map(day, items)))
    result["output_sha256"] = digest("".join(items[n]["query_sha256"] for n in sorted(items)).encode())
    result["denominator_exponents"] = sorted({v["exponent"] for v in items.values()})
    result["direct_accumulations"] = total["direct_products"]
    result["grouped_accumulations"] = total["grouped_products"] + total["grouping_additions"]
    losses = []
    for r in range(repeats):
        observed = [v["controls"][r] for v in items.values()]
        losses.append(dict(x_rows=sum(a for a, _ in observed),
                           sums_cells=sum(b for _, b in observed),
                           x_arrays=sum(a > 0 for a, _ in observed),
                           sums_arrays=sum(b > 0 for _, b in observed)))
    result["shuffled_errors"] = {
        key: dict(min=min(l[key] for l in losses), max=max(l[key] for l in losses),
                  total=sum(l[key] for l in losses)) for key in losses[0]}
    return result


def main(root, repeats):
    freeze = json.loads((root / "results" / "freeze.json").read_bytes())
    for name, checksum in freeze["scripts"].items():
        check(name in {"run.py", "reader.py", "search.py"}, "script name")
        check(digest((root / name).read_bytes()) == checksum, "script hash")
    result = dict(shuffles_per_unit=repeats, ledgers={}, freeze_sha256=digest(
        (root / "results" / "freeze.json").read_bytes()))
    groups = {}
    archives = {}
    for split in ("fit", "test"):
        entries, ledger = read_stream(root, split, freeze)
        result["ledgers"][split] = ledger
        groups[split] = {entry[0][0]: audit_unit(*entry, repeats) for entry in entries}
        archives[split] = {entry[0][1] for entry in entries}
    fit, test = groups["fit"], groups["test"]
    check(len(fit) == 32 and len(test) == 64, "unexpected corpus")
    check(fit.keys().isdisjoint(test) and archives["fit"].isdisjoint(archives["test"]),
          "overlapping units")
    result["overlap"] = {}
    for column, key in enumerate(KEYS):
        training = {v["hashes"][column] for v in fit.values()}
        values = [v["hashes"][column] for v in test.values()]
        result["overlap"][key] = dict(test_matching_fit=sum(x in training for x in values),
                                      distinct_fit=len(training), distinct_test=len(set(values)))
    groups["all"] = {**fit, **test}
    for key, func in [("session", session), ("date", day)]:
        seen = set(map(func, fit))
        result["overlap"]["shared_" + key + "s"] = len(seen.intersection(map(func, test)))
        groups["test_new_" + key] = {n: u for n, u in test.items() if func(n) not in seen}
    groups["test_new_X"] = {n: u for n, u in test.items()
                            if u["hashes"][0] not in {v["hashes"][0] for v in fit.values()}}
    result["groups"] = {k: summary(v, repeats) for k, v in groups.items()}
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arrays", type=Path)
    cli.add_argument("--shuffles", type=int, default=32)
    args = cli.parse_args()
    check(args.shuffles >= 1, "need at least one permutation")
    main(args.arrays, args.shuffles)
