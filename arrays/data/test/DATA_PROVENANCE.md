# Biological extension: provenance and limits

Source: Mante V, Sussillo D, Shenoy KV, Newsome WT (2013), *Context-dependent computation by recurrent dynamics in prefrontal cortex*, Nature 503:78–84, DOI [10.1038/nature12742](https://doi.org/10.1038/nature12742).

The authors' [UZH data page](https://www.ini.uzh.ch/en/research/groups/mante/data.html) supplies the original archive under its stated GPL3 notice, subject to item-specific exceptions. The archive used here has 62,296,615 bytes and SHA-256 `871493cf6f8f303c0f6582d3b05eb4732b039db4f7662d8ffc772382cc7e5536`.

A seeded, response-independent selection chose 32 source units per animal after excluding every source member in the earlier v2 unit manifest. There are 64 selected units, 56 session identifiers, 85,501 unit-level trial rows and 1,282,515 counts. These units come from the same two macaques and the same source experiment as the prior sample. They are not one simultaneously recorded population. Trial rows from different units must not be interpreted as independent animals or necessarily distinct behavioral events.

The analysis sums 750 one-millisecond bins into fifteen nonoverlapping 50-ms bins over [0.100,0.850) seconds after stimulus onset. The final 0.850 endpoint is excluded. This transformation discards within-bin timing. Source member names and SHA-256 values are retained in `data/analysis/units.json`; an independent audit compares each original source response with the derived arrays exactly.

Inputs are signed motion strength, signed color strength, instructed context and time. Choice, reward and correctness are excluded as predictors. The stimulus-design scale is treated as known experimental context and transmitted. Four outer folds hold out eighteen entire condition combinations per unit. The animals were familiar with these combinations; novelty applies to the fitted model.

All losses, data transformations, frame fitting, model comparisons and codecs in this extension are new exploratory reanalyses. They are not results reported by the original data authors. The code reconstructs exactly the prepared counts, input values, original prepared row order and unit names. It does not reconstruct all original MAT metadata or one-millisecond spikes. No causal perturbation, conscious-access label, learning-time anatomical recruitment or metabolic energy measurement is available in this analysis.

See `NOTICE.txt`, `../licenses/GPL-3.0.txt`, `protocol.json`, `run_manifest.json`, `review_audit.json`, `preparation_replay_audit.json` and `codec_review_audit.json` for attribution, protocol and verification records.
