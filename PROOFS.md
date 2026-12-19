# Generative Computing

## Mathematical supplement · Identifying and coding rounded relationships

The [M31 catalogue](astro/data/m31_bubble_catalog_final_yes_118.tab) contains 118 rows and 36 fields. Several quantities were calculated from common inputs, then printed to different precisions. This supplement asks when the printed numbers determine an equation structure and how many additional bits suffice to reproduce the printout. The [catalogue notes](astro/data/CATALOG.md) document the underlying calculations. The choice of model family was retrospective. The numerical search receives tokens and column positions, without names or formulas.

### 1. The identification problem

Number columns from zero and data rows from one. For a printed value $v$ with last-place unit $u$, use the open interval

$$
I(v)=(v-u/2,v+u/2).
$$

For a mantissa with $f$ fractional digits and exponent $e$, $u=10^{e-f}$. All intervals used here have positive lower endpoints. This convention excludes exact halfway cases. It describes printing precision and makes no assumption about observational error.

Choose two distinct columns $a<b$ as exact printed centers $x_i,y_i$ and a third column $c$ as the **anchor**. The anchor gives an interval for one unobserved number $z_i$ in row $i$. Each target $j$ must satisfy

$$
k_j x_i^{p_j} y_i^{q_j} z_i^{d_j} \in I_{ij},\qquad
k_j>0,\quad p_j,q_j\in\{-B,\ldots,B\},\quad d_j\in\{0,1\}.
$$

A scale $k_j$ applies to every row. All targets with $d_j=1$ share the same $z_i$ within a row. A direct target has $d_j=0$. Each nonparent column can contribute one target. The score is the number of simultaneous targets. A **structure** specifies the parents, target columns and exponent triples. Uniqueness below concerns this discrete object. Strict inequalities leave room to perturb feasible scales and latent values.

### 2. Exact feasibility

**Theorem 1.** Fix the structure. Divide each target interval by $x_i^{p_j}y_i^{q_j}$ to obtain $(L_{ij},U_{ij})$. Each direct target requires $\max_i L_{ij}<\min_i U_{ij}$. For the remaining targets include the anchor with its own printed interval and $k_c=1$. Define

$$
D_{jh}=\min_i\frac{U_{ij}}{L_{ih}}.
$$

A joint fit exists exactly when the direct tests pass and every directed cycle of $D$ has product strictly greater than one.

**Proof.** Row $i$ permits $z_i$ precisely when all intervals $(L_{ij}/k_j,U_{ij}/k_j)$ intersect. Each lower endpoint must lie below every upper endpoint. Over all rows this gives $k_j/k_h<D_{jh}$. Multiplication around a cycle proves necessity.

For sufficiency, take $C_{jh}$ as the least product over nonempty paths from $j$ to $h$. Repeated cycles can only increase a product, so these minima exist, $C_{jj}>1$, and $C_{jh}\le C_{jt}C_{th}$. Start at $k_c=1$. For a new index $t$ choose

$$
\max_{j\ \mathrm{assigned}} k_j/C_{jt}
< k_t <
\min_{h\ \mathrm{assigned}} k_h C_{th}.
$$

Every lower endpoint lies below every upper endpoint by the assigned inequalities and the path bound, including the case $j=h$. Midpoints therefore extend the assignment. Choose a midpoint in each resulting row intersection. All operations can use rational numbers. The open intervals exclude a cycle whose product is exactly one.

[The solver](astro/synthesis.py) tightens path bounds through successive intermediate vertices. The [independent check](astro/independent.py) enumerates simple cycles. Every closed walk decomposes into simple cycles, so the two tests agree.

### 3. A unique maximum under a fixed grammar

Set $B=3$. The eight selected columns are 18, 20, 22, 23, 24, 27, 34 and 35. The broader [scan](astro/scan.py) uses the first 70 rows to admit strictly positive numeric columns with at least three distinct strings. Identical token columns form one group. The 16 representatives are 1, 2, 3, 4, 5, 9, 10, 18, 20, 22, 23, 24, 27, 32, 34 and 35. Columns 27 and 29 coincide.

For $m$ fields there are $\binom{m}{2}(m-2)$ parent triples, giving 168 and 1,680 respectively. Each prospective target has 98 exponent choices. The initial filter permits a separate latent per target. For $d_j=1$ the allowable scale interval in row $i$ is $(L_{ij}/U_{ic},U_{ij}/L_{ic})$. Empty intersection across rows rejects a term. Counting columns with surviving terms bounds the joint score from above.

**Finite result.** The unique maximum has $(a,b,c)=(18,20,27)$, corresponding to radius, expansion velocity and ring density. The broader search adds field 4 to the five targets found in the selected set.

| Field | Printed quantity | $p$ | $q$ | $d$ |
|---|---|---:|---:|---:|
| 4 | Major axis | 1 | 0 | 0 |
| 22 | Radial momentum | 3 | 1 | 1 |
| 23 | Uncorrected supernova count | 3 | 2 | 1 |
| 24 | Adopted supernova count | 3 | 2 | 1 |
| 34 | Expansion time | 1 | −1 | 0 |
| 35 | Energy injection rate | −1 | 3 | 1 |

The [logged scan](astro/results/scan.json) in the sixteen-field problem tries every subset of at least three latent targets and all surviving term assignments, adding all available direct targets on unused fields. A direct target restricts only its own scale. Of 85 feasible assignments completed this way, 68 score three, nine score four, seven score five and one scores six. The following independent bound also covers structures with fewer than three latent outputs.

| Fixed fields and rows | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eight, rows 16 and 19 | 44 | 60 | 42 | 18 | 3 | 1 | 0 |
| Sixteen, rows 16, 18 and 19 | 568 | 486 | 415 | 160 | 43 | 7 | 1 |
| Sixteen, rows 1–70 | 583 | 487 | 407 | 166 | 30 | 6 | 1 |

Entries count parent triples by the relaxed upper bound on their score. In each short subset only one triple reaches the maximum, with one surviving term per target. The saved 70-row scales, read as exact decimal rationals, admit a common latent in every one of the 118 rows. This supplies the matching lower bound. Adding rows can only remove possibilities. In particular the structure remains uniquely maximal on the full table.

### 4. Why three rows are necessary

**Theorem 2.** With the column groups fixed as above, the smallest subset of this catalogue forcing the full-table maximizing structure has two rows in the eight-field problem and three in the sixteen-field problem.

**Proof.** The upper certificates use CAND033 and CAND043, adding CAND039 in the broader scan. One row permits every structure by choosing its latent at the anchor center and setting each scale to hit its own target center.

For the sixteen-field lower bound, the [pair verifier](astro/minimum_rows.py) constructs a distinct feasible rival with at least six outputs for every pair of rows $i,r$. Write $J_j=I_{ij}/I_{rj}$, where $(l,u)/(s,t)=(l/t,u/s)$. Let $m_j=(x_i/x_r)^{p_j}(y_i/y_r)^{q_j}$. A direct target requires $m_j\in J_j$. A common latent ratio $w=z_i/z_r$ must belong to

$$
J_c\cap\bigcap_{j:d_j=1} J_j/m_j.
$$

Choose a midpoint $w$, then choose $z_r$ inside $I_{rc}\cap (I_{ic}/w)$ and set $z_i=wz_r$. The two allowed scale intervals for each output now intersect. The verifier takes their midpoint and rechecks every individual cell. It also checks column eligibility, distinct roles, exponent bounds, at least three latent targets and a structure different from the winner.

| First successful rival in the verifier | Targets | Pairs |
|---|---:|---:|
| Add field 9 as a scaled radius | 7 | 6,336 |
| Use parents 18, 34, 35 | 6 | 561 |
| Use parents 4, 20, 27 | 6 | 4 |
| Add field 1 with a direct monomial | 7 | 2 |
| **Total** | | **6,903** |

This covers $\binom{118}{2}$ pairs. A seven-output rival beats the proposed six-output structure. Dropping field 4 from either seven-output rival also gives a distinct six-output fit. Thus no pair forces the full-table answer.

The row subsets were selected retrospectively. In the [catalogue order](astro/unique_prefix.py), the first 17 rows admit two maximum structures in each field set. At row 18 the broader maximum has seven outputs, including a direct rule for field 9. Row 19 excludes that extra rule and leaves the six-output maximum. The two- and three-row minima measure the size of a sufficient subset under fixed fields and grammar. Estimating useful coefficients is a separate problem. In [32 overlapping splits](astro/results/sensitivity.json) of the eight-field study, all fits had one discrete solution, yet only 1,529 of 1,536 remaining row checks passed. A compatibility test uses the observed targets to constrain the latent, so it cannot be interpreted as blind prediction of the printed values.

### 5. Why a wider grammar produces ties

The [sensitivity scan](astro/sensitivity.py) retains the three-latent-target requirement. At bounds $B=1,2$ the best score is four with nine ties each. At $B=3$ the score reaches six with one winner. At $B=4,5$ there are five winners at six.

For the four dependent outputs and the anchor write $u_{ij}=k_j x_i^{p_j}y_i^{q_j}z_i$, including $(p_c,q_c,k_c)=(0,0,1)$. Choosing $z'_i=u_{ih}$ gives

$$
u_{ij}=\frac{k_j}{k_h}x_i^{p_j-p_h}y_i^{q_j-q_h}z'_i.
$$

This invertible change leaves the underlying values unchanged. Direct targets keep their rules. The [anchor check](astro/anchors.py) verifies that these shifts account for all five maximizing structures at bound four. Four choices require a power of absolute value four. The narrower bound thus selects a coordinate convention. Algebraic equivalence does not imply equal storage cost because the retained coordinate is rounded.

### 6. Coding a shared rounding choice

**Theorem 3.** Given the parents, positive scales, exponents and print formats, let the anchor interval in row $i$ be $(l_i,h_i)$. Divide each latent-dependent slope by its output's last-place unit to obtain $s_{ij}>0$. Each dependent output in integer ticks is $\operatorname{round}(s_{ij}z)$. Collect every distinct threshold $(n+1/2)/s_{ij}$ strictly inside the interval. If there are $M_i-1$ such thresholds, exactly $M_i$ joint output vectors occur away from ties.

**Proof.** Each open segment between consecutive edges has a constant vector. Crossing any edge increases one or more components and decreases none. Thus distinct segments have distinct vectors, even when several thresholds coincide. The reader can use any interior point.

For independent row choices let $\delta_i$ be the zero-based segment number. Then

$$
R=\sum_i \delta_i\prod_{r<i}M_r,\qquad
0\le R<V=\prod_i M_i.
$$

The [reader](astro/joint_reader.py) divides by successive $M_i$, retaining the remainder as the current digit and passing the quotient to the next row. All $V$ vectors of choices occur in this conditional family, so $\lceil\log_2 V\rceil$ bits are necessary and sufficient for a fixed-width index. The lower bound assumes these parents, coefficients, units and independent row choices.

For CAND001 the four separate tick counts are 12, 21, 41 and 10. Their Cartesian product allows 103,320 combinations. Only 81 lie on the common trajectory. Across 118 rows the [joint ledger](astro/results/joint.json) gives 2,851 bits for the separate product, 1,075 bits for separately rounded row widths and **1,021 bits** for one joint rank. The stored rank uses 128 bytes including three unused high bits.

[The full encoder](astro/joint.py) quantizes scales to binary64 and treats those bit patterns as exact rationals. It checks the scientific exponent ranges, row intersections and rendered strings again. The two original tables total 68,639 bytes. The packet costs 9,208 bytes for the remaining data, names, formats, other rules and corrections, 70 for the six-rule program, 128 for the rank and 8 for framing. The resulting 9,414-byte packet plus 2,153 bytes of compressed reader code and 298 bytes of ZIP framing gives 11,865 bytes with Python and its standard library shared.

The [coordinate comparison](astro/results/rotate.json) uses a different target, a 9,137-byte eight-column CSV projection in field order 18, 20, 27, 34, 35, 24, 23, 22. Each packet pays 52 bytes for framing and program, plus the compressed base and rank.

| Retained coordinate | Conditional bits | Rank bytes | Base bytes | Packet bytes |
|---|---:|---:|---:|---:|
| Ring density | 1,021 | 128 | 1,124 | 1,304 |
| Energy injection rate | 382 | 48 | 1,212 | 1,312 |
| Adopted supernova count | 128 | 16 | 1,244 | 1,312 |
| Uncorrected count | 258 | 33 | 1,232 | 1,317 |
| Radial momentum | 468 | 59 | 1,184 | **1,295** |

The [encoder](astro/rotate.py) tries all five retained coordinates on the same 118 rows. The shortest rank uses the adopted count. Momentum minimizes the complete packet among the five choices. Its executable archive is 2,389 bytes.

### 7. A sum that determines the vector

**Theorem 4.** For known positive slopes $a_1,\ldots,a_m$, the sum $S=\sum_j\operatorname{round}(a_jz)$ uniquely identifies the rounded vector along the common trajectory. If $z<z'$, every component at $z'$ is at least its value at $z$. Equal sums force equality in every component. The latent itself can remain ambiguous.

[The inverse](astro/sum_reader.py) uses $A=\sum_j a_j$. Rounding gives $|Az-S|\le m/2$. With $h=(m+1)/2$, the interval $((S-h)/A,(S+h)/A)$ strictly contains any solution. Split it at half-tick crossings and test segment midpoints. This recovers every attainable vector with an interior witness. Isolated tie-only vectors would require an explicit boundary test.

For the same CSV projection, the five ticks encode density, energy rate, both supernova counts and the momentum mantissa. Their sum is a code over integer ticks with different units. Each uncompressed row uses four bytes each for scaled radius, scaled velocity and sum, plus one byte for the momentum exponent. Expansion time follows directly. The [sum ledger](astro/results/sum.json) records 118 four-byte sums before compression. Four format bytes, 45 program bytes and 1,292 XZ bytes give 1,341 bytes, or 2,503 with the packaged reader and ZIP structure. The [test](astro/sum_channel.py) checks exact CSV equality. It also verifies all 6,550 open segments obtained for $1\le m\le4$, $a_j\in\{1,2,3,4\}$ and $0<z<3$.

### Reproduction

Run from the repository root with assertions enabled. The first command checks the finite minimum directly. The second also reruns the discovery scans, sensitivity checks and archive tests.

```sh
python3 astro/minimum_rows.py astro
python3 verify.py --full
```

These results concern a supplied catalogue, specified arithmetic and fixed output conventions. They establish exact reproduction and a bounded identification result. The data alone cannot distinguish all possible generating histories.
