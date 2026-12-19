# Biological data provenance and license

## Original research and source

The sole biological benchmark analyzed in this package is a selected subset of the neural recordings associated with:

**Mante, V., Sussillo, D., Shenoy, K. V., and Newsome, W. T. (2013). _Context-dependent computation by recurrent dynamics in prefrontal cortex._ Nature 503, 78–84. [DOI: 10.1038/nature12742](https://doi.org/10.1038/nature12742).**

The authors' [University of Zurich data page](https://www.ini.uzh.ch/en/research/groups/mante/data.html) describes recordings from FEF and pre-arcuate cortex in macaques and links the source archive. The page's license notice states:

> All the data and code below are made available under the GPL3 license, unless specified otherwise under the corresponding link.

The page also requests citation of the relevant publication. It was checked on **2026-11-22 UTC**. No item-specific alternative license was stated for the linked Mante neural-recording archive on the inspected page. The source ZIP contains no separately named README, LICENSE, or COPYING entry; the hosting-page notice is retained here and in `NOTICE.txt`.

Original data attribution remains with the cited researchers and relevant rights holders. This package does not assign their data new authorship, claim their endorsement of the reanalysis, or replace their license with a new blanket license.

## Download and integrity

| Item | Value |
|---|---|
| Landing page | <https://www.ini.uzh.ch/en/research/groups/mante/data.html> |
| Direct archive URL | <https://www.ini.uzh.ch/dam/jcr%3Aca4213cf-1692-4c3d-8aeb-d4c5081d2fd1/PFC%20data.zip> |
| Observed redirect target | <https://www.uzh.ch/dam/jcr:ca4213cf-1692-4c3d-8aeb-d4c5081d2fd1/PFC%20data.zip> |
| Local regeneration path | `biological/data/mante_PFC_data.zip` |
| Download size | 62,296,615 bytes |
| SHA-256 | `871493cf6f8f303c0f6582d3b05eb4732b039db4f7662d8ffc772382cc7e5536` |

The direct URL returned HTTP 200 after redirect when checked with a HEAD request. The archive hash above was independently recomputed from the downloaded file and agrees with the frozen protocol. The raw ZIP is excluded from the final package; reproduction instructions are in the root README.

## Selected sample

The deterministic preparation script is `prepare_data.py`. A NumPy random generator with seed **20261121** selects 16 MAT files from each of the sorted archive groups `PFC data 1` and `PFC data 2`. Selection does not use neural responses, behavioral performance, fitted errors, or coding results.

The retained sample contains:

- **32 recorded units**, with 16 from each of two macaques.
- **31 distinct session IDs**, derived from unit names by removing the final underscore-delimited unit suffix. This is the session-label definition used in this reanalysis.
- **34,672 unit-level trial rows**. This count is not a count of independent animals or necessarily unique behavioral trials across simultaneously recorded units.
- **72 stimulus–context combinations per unit**, all with at least one repetition.
- **15 response bins per trial**, for **520,080 count symbols** in total.

`data/analysis/units.json` identifies every selected unit, animal group, original archive member, source-member SHA-256, trial count, condition count, session ID, and maximum observed count. The 32 NPZ files beside it are the exact prepared inputs used for the supplied fitting run.

These units are not treated as one simultaneously recorded population. No whole-brain, human-connectome, cross-area communication, causal-perturbation, or consciousness result is inferred from them.

## Transformation and the exact reconstruction target

The upstream MAT response matrix has 751 columns on its stored time grid. Preparation verifies the first 750 time entries as 0.100 through 0.849 seconds in 1-ms increments. It takes those first 750 columns, groups them into 15 consecutive groups of 50, sums each group, and stores the resulting counts as unsigned 16-bit integers. The sample at 0.850 seconds is excluded.

Thus the analyzed interval is **[0.100, 0.850) seconds**, with **nonoverlapping 50-ms bins**. This is an explicit aggregation of the authors' supplied response matrix. It is not a claim to preserve the original recording at its finest timing resolution.

The experimental inputs are signed motion strength, signed color strength, and the instructed context. Their known design scales are retained; the two stimulus factors are divided by their known maximum absolute magnitudes, and context is encoded as −1 or +1. Normalization metadata is serialized and counted in the coding analysis. Choice, correctness, reward, future trial history, and test neural responses are excluded as predictor inputs.

The prepared arrays are:

| Key | Meaning |
|---|---|
| `X` | Original selected trial-level stimulus/context values, with three columns |
| `Y` | Trial-level 15-bin count target (`uint16`) |
| `condition_X` | The 72 unique stimulus/context combinations |
| `normalized_X`, `scale` | Bounded design coordinates and their saved normalization |
| `condition_index`, `condition_n` | Trial-to-condition assignment and repeat counts |
| `sums` | Count sums by condition and time bin |
| `fold`, `val_masks` | Frozen outer-fold and inner-validation assignments |

The emitted `.vnc` packets reconstruct **the prepared 50-ms count arrays, their original trial-row ordering, experimental input values, and unit identifiers**. They do not reconstruct within-bin spike timing, the unused 0.850-second sample, every MAT variable, or unselected units. “Lossless” in the report refers only to this declared reconstruction target.

## Held-out conditions and model fitting

Each unit's 72 combinations are split into four outer folds of 18 combinations. In each fold, 54 combinations remain for outer training; 11 of those are reserved for inner validation during model and optimization selection. After selection, the model is refit on the outer-training combinations for the selected epoch budget.

This is an **artificial analysis split**. The animals experienced all 72 recorded combinations. Holding a combination out from a model does not show the animal learning or generalizing to a previously unseen combination. The split tests the specified encoding predictor on combinations excluded from that predictor's fit.

The supplied biological run compares seven finite predictor classes. The “cubical” predictor uses three bounded task coordinates and low-order pairwise features, with a training/validation-selected signed-power coordinate grid. It is not a four-bit Q4, a discovered neural atlas, or an implementation of every mechanism in the larger proposal.

Frozen learned parameters are stored as IEEE-754 float32 and promoted to float64 by the NumPy prediction implementation. Rates, scores, and code packets are retained so that decoding and result inspection do not require refitting. `protocol.json`, `results/fit_audit.json`, `review_audit.json`, and `codec_review_audit.json` record the final procedures and checks. The protocol was fixed internally before the benchmark fits; it is not an externally registered study.

## Scope of redistribution and license preservation

The derived selected arrays and metadata in `data/analysis/`, plus their lossless representations in `results/packets/`, are redistributed with the upstream **GNU General Public License, version 3** notice. The full unmodified license is included at `../licenses/GPL-3.0.txt`; its copyright and permission statements are preserved. Retain the attribution, source references, transformation record, and license when redistributing these data.

The preparation and reconstruction scripts are supplied to make the transformation and declared data target reproducible. The source data can be retrieved from the university link above. This notice does not attribute the analysis scripts, new splits, fitted models, or interpretation to the original researchers, and it does not grant broader rights than the upstream terms.

The package does not include the original 62-MB archive. It also excludes a downloaded **Steinmetz** NPZ of 87,542,157 bytes that was **not analyzed**. No result, benchmark count, model comparison, or biological conclusion in this package is based on that unused file.
