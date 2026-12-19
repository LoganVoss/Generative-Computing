# Data sources and acknowledgements

[Mesh IV](release/MeshIV.pyz) reconstructs **112 files totaling 18,765,556 bytes**. The three collections below define the complete reconstruction target. The [delivery ledger](release/ledger.json) accounts separately for the compressed streams, executable reader, notices and ZIP framing. The [file manifest](manifest.sha256) lists SHA-256 digests for checking the local copies.

| Collection | Files | Original bytes | What the bytes represent |
|---|---:|---:|---|
| Mante et al. | 96 | 1,289,407 | Prepared per-unit NPZ files, including their internal ZIP structure |
| Meng et al. | 2 | 68,639 | A fixed-width catalogue and a tab-separated radial profile |
| Kdenlive | 14 | 17,407,510 | Grayscale transition maps, including original headers |
| **Total** | **112** | **18,765,556** | |

The source archives named below supplied all four studies, including the separate Mesh III controls. Publication links identify the work credited in the supplied provenance records. Offline verification requires no downloads. Those records describe earlier research packages, so paths and procedures quoted inside them refer to their original layouts.

## Neural recording arrays

Valerio Mante, David Sussillo, Krishna V. Shenoy and William T. Newsome. [Context-dependent computation by recurrent dynamics in prefrontal cortex](https://doi.org/10.1038/nature12742). *Nature* **503**, 78–84 (2013).

The immediate source is `Voss_Adaptive_Neural_Atlas_Research_Bundle.zip`. Under `Plastic_Hypercube_Research/`, the two source trees each contain `biological/data/analysis/*.npz`. All NPZ files were copied byte for byte.

| Source tree | Destination and preparation record | Units | Unit-level trial rows |
|---|---|---:|---:|
| `hypercube_v2` | [Fit](arrays/data/fit/DATA_PROVENANCE.md) | 32 | 34,672 |
| `hypercube_e8` | [Test](arrays/data/test/DATA_PROVENANCE.md) | 64 | 85,501 |

The earlier preparation selected disjoint recorded units from the same two animals and experiment. It aggregated 750 one-millisecond samples per trial into fifteen 50-ms count bins, normalized stimulus coordinates, and added condition summaries and analysis splits. Exact recovery covers these prepared files. The original MAT files and within-bin spike times lie outside that target. A held-out unit tests transfer between files from this experiment.

The supplied [fit notice](arrays/data/fit/NOTICE.txt) and [test notice](arrays/data/test/NOTICE.txt) record the [University of Zurich data page](https://www.ini.uzh.ch/en/research/groups/mante/data.html) and its GPL version 3 terms. These notices and the [GPL version 3 text](arrays/data/fit/GPL-3.0.txt) accompany the prepared arrays and their reversible encodings. The original research teams retain their attribution. The present reconstruction tests and interpretations are the work of this project.

## Andromeda astronomy tables

Meng et al. [Supernova origin of galactic turbulence revealed by superbubbles](https://doi.org/10.1038/s41550-026-02981-9). *Nature Astronomy* (2026).

The immediate source is `Andromeda_V2_Reproducibility.zip`, under `Andromeda_V2_Reproducibility/observations/meng2026_repository/`. The accompanying `observations/data_feasibility_notes.md` identifies [BubbleTurbPub revision d33d341](https://github.com/fanyimeng/BubbleTurbPub/tree/d33d3413de758bb0252c25a08f8f259f7ed0e61f). Four files were copied unchanged into [astro/data](astro/data).

| Source member | Purpose |
|---|---|
| `code/m31_bubble_catalog_final_yes_118.tab` | 118 rows and 36 fields, including measurements and derived quantities |
| `data/merged_sampling_profile_muH_2p34.tsv` | 34 rows and 35 fields, including the original and revised mass normalizations |
| `code/CATALOG.md` | [Field definitions, units and derivations](astro/data/CATALOG.md) |
| `LICENSE` | [MIT notice and permission text](astro/data/LICENSE), copyright 2026 Fanyi Meng |

The frozen search fits anonymous columns on the first 70 catalogue rows and 20 profile rows. Later analyses reuse the tables. The unit checks and joint rounding certificates explicitly use the supplied field definitions. The eight-column CSV projection is a derived view of the catalogue. It contributes no additional files to the corpus. The astronomical measurements and the published derivations remain credited to their authors.

## Kdenlive transition maps

The immediate source is `Zenith_442_Evidence.zip`. The fourteen `Zenith_442/packets/*.pgm.z4` packets decode to editable PGM rasters from the HD and PAL sets. The [selected manifest](fields/data/manifest.json) preserves the original package locations and hashes of each packet and restored file. The local filenames prefix the source basename with `HD_` or `PAL_`. The raster bytes are unchanged.

Each set contains two linear ramps, two bilinear ramps, horizontal blinds and two square patterns. The HD maps are 1920 × 1080. Six PAL maps are 720 × 576 and the PAL blinds map is 720 × 560. The [legacy reader](fields/legacy/legacy.py) is the supplied `Zenith_442/field/reader.py`. The project added framing around the earlier packets and tested new representations of the same maps. The recurrence experiment is exploratory and used previously seen assets.

The supplied [Kdenlive notice](fields/data/KDENLIVE-NOTICE.txt) credits Jean-Baptiste Mardelle (2007–2024) and the listed contributors. The archive identifies the transition maps as GPL version 2 or later. The [GPL version 2 text](fields/data/GPL-2.txt), notice and original decoded rasters are included.

## Separate Mesh III controls

`Zenith_Mesh_III.zip` contains `Zenith_Mesh_III/demo.zip`. Its two integer archives, [s1.zme](mesh3/s1.zme) and [s2.zme](mesh3/s2.zme), are unchanged. They represent seven and twelve synthetic files, respectively, totaling 2,729,136 decoded bytes.

[The fixture generator](mesh3/controls.py) reproduces the inputs from `Zenith_Mesh_III/sources/` using the supplied `prepare_holdout.py`, `holdout.json`, `cold.py` and `cold.json` as specifications. It checks all nineteen SHA-256 digests. [The independent reader](mesh3/mesh3.py) follows the integer record layout in `Zenith_Mesh_III/compact.py`. This replay measures fixed synthetic controls. The earlier public-file surveys and private image collections are excluded from the release corpus.

## Redistribution and scope

The included source notices, permissions and warranty disclaimers travel with their respective materials. [The release archive](release/MeshIV.pyz) stores those notices under `notices/`. The repository also supplies the editable data and reconstruction code. Keep each collection's corresponding notices and terms with copies or reversible encodings. Attribution does not imply endorsement. This inventory makes no new license grant for the paper or project code.
