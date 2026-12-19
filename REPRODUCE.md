# Reproducing Generative Computing

## Verify the restored files offline

Run these commands from the directory containing [verify.py](verify.py). Use a clean checkout with the original line endings. Leave Python assertions enabled. All inputs are included.

```sh
python3 -B verify.py
```

The quick check uses the Python standard library. It verifies [the manifest](manifest.sha256) and the byte ledger, copies the executable archive into a temporary directory and runs it in isolation. It compares every relative path and every byte against the supplied files, checks the astronomy readers and repeats the integer bounds in [counts.py](counts.py). Expect **112 distinct files, 18,765,556 bytes and zero mismatches**.

To keep a restored copy, choose a destination that does not yet exist.

```sh
python3 -I -S release/MeshIV.pyz restored
```

The archive alone can recreate the 96 prepared NPZ containers, 14 PGM images and two catalogue tables. The target includes their directory structure and file contents. Timestamps, permissions and upstream data discarded during preparation fall outside the target.

## Repeat discovery and the controls

The reference run used **CPython 3.12.14, NumPy 2.3.5 and zlib 1.2.12** on macOS arm64. Full replay requires NumPy. The quick check and standalone reader require standard-library support for zlib, bzip2 and LZMA. Different DEFLATE builds can change regenerated NPZ bytes. Different liblzma builds can change archive lengths. A byte discrepancy fails verification.

```sh
python3 -B verify.py --full
```

This also rebuilds the release, checks XZ controls and compares regenerated results with the recorded files. Look for `All three Mesh IV studies and independent checks passed.`

| Study | Evidence to inspect | Expected result |
| --- | --- | --- |
| Arrays | [Frozen search](arrays/results/freeze.json), [test ledger](arrays/results/test.json), [independent checks](arrays/checks.json) | Fit on 32 units. All 320 generated arrays in 64 held-out units agree without patches. The full test stream uses 385,106 bytes versus 521,344 for the same layout with literal columns. |
| Images | [PAL plans](fields/results/freeze.json), [HD transfer](fields/results/HD.json), [HD recurrence](fields/results/HD_recurrence.json) | Transfer costs 12,946 bytes versus 10,784 for the HD baseline. The later 7,913-byte recurrence result uses those same HD images. |
| Astronomy | [Prefix plans](astro/results/freeze.json), [held-out tokens](astro/results/results.json), [joint archive](astro/results/joint.json) | The frozen plan matches 722 of 890 held-out tokens before correction. The later joint model uses both complete tables. The eight-column projection tests have a smaller reconstruction target. |

The array split shares ten sessions across fit and test. [The independent checker](arrays/crosscheck.py) reports the 52 units from new sessions separately. It also shuffles assignments and compares 2,880 held-out query entries with exact integer arithmetic. The operation counts measure arithmetic work, without a timing claim. See the [fit](arrays/data/fit/DATA_PROVENANCE.md) and [test](arrays/data/test/DATA_PROVENANCE.md) preparation records, [image notice](fields/data/KDENLIVE-NOTICE.txt) and [catalogue definitions](astro/data/CATALOG.md).

## Check the earlier Mesh III controls

```sh
python3 -B verify.py --legacy
```

This adds two historical synthetic streams to the quick check. It requires `compression.zstd` or an installed libzstd. Set `LIBZSTD` to the library's absolute path if automatic discovery fails. [Independent generation and decoding](mesh3/verify_mesh3.py) must agree on all 19 files, 2,729,136 original bytes and 1,087,823 stored bytes. Combine `--full --legacy` to run everything.

## Audit the byte totals

[The release ledger](release/ledger.json) charges 586,052 stream bytes, 5,436 compressed reader bytes, 30,114 notice bytes and 2,278 ZIP framing bytes. The resulting **623,880 bytes** cover a mixture of fit, test and exploratory results. The repository also retains source files, competing archives and verification data.

[The controls](release/controls.json) report 1,135,932 bytes for one XZ-6 stream with names, lengths and digests. Both comparisons assume installed decoding software. The separate 32,219,384-byte Python inventory counts selected installed files on the reference host and excludes the operating system and external shared libraries. Use [budget.py](budget.py) to inspect the inventory definition.

## Rebuild the article

The PDF is included. To typeset a separate copy on macOS with ReportLab and the Supplemental fonts Iowan Old Style, Charter, Arial and Andale Mono, run the following command from the repository root.

```sh
python3 -B paper/build.py article-copy.pdf
```
