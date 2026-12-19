"""Check both Mesh III integer demos offline. Run python3 verify_mesh3.py.

Provenance: Zenith_Mesh_III.zip, SHA-256
df2854a30e8cc5dbb778d0c52023c110eb4f0b45f0afc3f68cb314e6d7da7f8c.
Both .zme streams are byte copies from Zenith_Mesh_III/demo.zip. The two
ledgers are unchanged copies of Zenith_Mesh_III/results/{s1,s2}/third.json.
See controls.py for the independent fixture definitions. The original
encoder is not run. This test verifies the two supplied synthetic archives.

Uses compression.zstd on Python 3.14+, otherwise an installed libzstd.
For a nonstandard location, set LIBZSTD to its full path.
"""
from hashlib import sha256
import json
from pathlib import Path

from controls import fixtures
from mesh3 import replay

HERE = Path(__file__).resolve().parent
LEDGERS = {
    "s1": "e1064c8a76e2d53f65afc841c6bbb3fefb0dc2fc1e85c52c3a501d757bece4fd",
    "s2": "ac4b3cc5572d32da919ce4529010448a0602bb65e7399e956e477d562256defa",
}


def check(group):
    recorded = (HERE / (group + ".json")).read_bytes()
    if sha256(recorded).hexdigest() != LEDGERS[group]:
        raise ValueError("Altered source ledger")
    expected = json.loads(recorded)
    encoded = (HERE / (group + ".zme")).read_bytes()
    decoded, actual = replay(encoded)
    if any(actual[k] != expected[k] for k in ("header", "rows", "sha256", "total")):
        raise ValueError("Archive or record accounting disagrees with source ledger")
    fields = ("name_field", "name", "integrity", "parent_field", "length_field",
              "selector", "packet_after_selector")
    costs = {k: sum(r[k] for r in actual["rows"]) for k in fields}
    costs["header"] = actual["header"]
    if sum(costs.values()) != len(encoded):
        raise ValueError("Framing does not close")
    return {f"{group}/{name}": b for name, b in decoded.items()}, costs


def main():
    total = 0
    restored = {}
    for group in LEDGERS:
        files, costs = check(group)
        total += sum(costs.values())
        restored.update(files)
        print(group, f"{len(files)} files, {sum(map(len, files.values())):,} raw B, "
              f"{sum(costs.values()):,} stored B", json.dumps(costs, sort_keys=True))
    if restored != fixtures():
        raise ValueError("Reconstruction differs from independent generation")
    print(f"PASS {len(restored)} files, {sum(map(len, restored.values())):,} raw B, "
          f"{total:,} stored B. All names, bytes, hashes and record charges agree.")


if __name__ == "__main__":
    main()
