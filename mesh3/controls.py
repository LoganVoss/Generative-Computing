"""Rebuild 19 fixed Mesh III analytical controls offline. Python 3.9+, standard library.

Usage: python3 controls.py NEW_DIR
Source: Zenith_Mesh_III.zip, sources/{prepare_holdout.py,holdout.json,cold.py,cold.json}.
All seeds, operations and file identifiers describe the benchmark only. Keep this
module outside both the encoder and the decoder. Controls are synthetic replay.
"""
import hashlib
import random
import struct
import sys
from pathlib import Path

# From the two supplied source manifests, keyed by anonymous filename.
DIGESTS = {
    "s1/289.bin": "5a37c08efc81f6406a140efed8f51a46ad9b27fa536bd00482b0f860a89b6842",
    "s1/323.bin": "ce64b7269bf9627bff48cfa6288a4c994683debdb2eac2714781c90e663a8b38",
    "s1/346.bin": "db6701d448fcad4fbb69df5f551088776ac9907d5bd63a37589e23fd36234b08",
    "s1/590.bin": "33187c9a11546fd2fc7b82da6a60df807219fb4bbcecc2470de192a9f3d81246",
    "s1/639.bin": "84d5d21baf6e628607ae616749a33aa49eef4c67c0624dd7f3de86a51f52f4ac",
    "s1/659.bin": "8c82ecfbcdaa1049286760f5fb8f5845f2e0929d1ad12a8662aecbe5df429662",
    "s1/797.bin": "5809a8c16e0b041512666a35aefcfa84c72b1a49b1233c9efdf155312c04f459",
    "s2/175.bin": "9c2ebac412a72496959e50afa05158776c559442acaa12e1edcc205bd7d76e3b",
    "s2/183.bin": "313cae0b2d97aef7eea14d05c18660698819046a576f19071e005dcbe4b3357f",
    "s2/314.bin": "b297cc185cabbe216e4a7d66fd781e56c0861b494114868f7eb46035847a336c",
    "s2/339.bin": "9c804365006d2e3318ebbf6a4286b4f7cd168a82e28592b34f855b34a46ef250",
    "s2/439.bin": "5389620de7bc8c4ae3e422981f7896a3fb3bedd7437831767995a768006dcbe5",
    "s2/445.bin": "ed5687c8de78f4b1a6801676bab0d0c218d7692644f96198d7ed520292b2e165",
    "s2/544.bin": "8b818d361894b4dce2dd0491e0acc90c6f647b5353369c1792c0da63c707903d",
    "s2/634.bin": "149e9b2f7987829d4fcc7cbf68b12e8e0f3725fbdea2f5a99bb4f507a8789a36",
    "s2/859.bin": "faafbd63f940e7554b626928537168c8d803ca429bb61a94a1264843bdabfab5",
    "s2/868.bin": "3e6759d1acdb958a105ba87b09f706b1ee81d7c0a7ca043342689044bd901f6a",
    "s2/885.bin": "f113fa47b660adb7714db2fb210b7aba69fd79cfad128f7cbd3006d6d50cb1a4",
    "s2/912.bin": "0be0ad83ac138893693c7a3d19c2d147541be5e77e4d9462713bb0fa2cd478e8",
}


def words(row, width):
    mask = (1 << (8 * width)) - 1
    kind = {1: "B", 2: "H", 4: "I"}[width]
    return struct.pack(f"<{len(row)}{kind}", *(v & mask for v in row))


def fixtures():
    rng = random.Random(23061549)
    n = 49157
    x = [rng.getrandbits(32) for _ in range(n)]
    a = [v + (32, -32)[rng.getrandbits(1)] for v in x]
    b = [v + (-1024 if (7*i + 3) % 37 < 18 else 1024) for i, v in enumerate(x)]
    for i in rng.sample(range(n), 643):
        b[i] = rng.getrandbits(32)
    rows = {
        "797": x,
        "659": [v + 8 for v in x],
        "289": a,
        "639": b,
        "590": [3*v + 197 for v in x],
        "346": [5*v + 11 for v in x[-79:] + x[:-79]],
        "323": [rng.getrandbits(32) for _ in range(n)],
    }
    result = {f"s1/{name}.bin": words(row, 4) for name, row in rows.items()}

    rng = random.Random(4102279)
    flags = random.Random(173310)
    for width, n, lag, gain, bias, step, edits, names in (
        (1, 130019, -11, 3, 71, 4, 201, ("868", "634", "544", "885")),
        (2, 50021, 113, -7, 411, 128, 89, ("183", "912", "175", "439")),
        (4, 27031, -501, 11, -314159, 524288, 53, ("314", "859", "339", "445")),
    ):
        x = [rng.getrandbits(8*width) for _ in range(n)]
        affine = [gain*v + bias for v in x[-lag:] + x[:-lag]]
        if width == 1:
            signs = ((3*i + 15) % 29 < 11 for i in range(n))
        elif width == 2:
            signs = (flags.getrandbits(1) for _ in range(n))
        else:
            signs = (v & 4096 for v in x)
        signed = [v + (step if plus else -step) for v, plus in zip(x, signs)]
        for i in flags.sample(range(n), edits):
            signed[i] += 3
        other = [rng.getrandbits(8*width) for _ in range(n)]
        for name, row in zip(names, (x, affine, signed, other)):
            result[f"s2/{name}.bin"] = words(row, width)
    actual = {k: hashlib.sha256(v).hexdigest() for k, v in result.items()}
    if actual != DIGESTS:
        raise ValueError("Fixture manifests do not match")
    return result


def write(root, files):
    root.mkdir(parents=True)
    for group in ("s1", "s2"):
        (root / group).mkdir()
    for name, body in files.items():
        with (root / name).open("xb") as stream:
            stream.write(body)
    print(f"{len(files)} controls, {sum(map(len, files.values())):,} bytes, all digests match")


if __name__ == "__main__":
    write(Path(sys.argv[1]), fixtures())
