"""Independent finite certificates for the minimum number of rows.

Run with the astronomy directory as argument. The field groups are fixed by
the 70-row protocol. This checks retrospective subsets, without refitting
the search language or selecting fields anew from a two- or three-row sample.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from math import comb
from pathlib import Path
import json
import sys

SMALL = (18, 20, 22, 23, 24, 27, 34, 35)
POWERS = range(-3, 4)


def require(test, label):
    if not test:
        raise ArithmeticError(label)


def box(text):
    mantissa, _, exponent = text.lower().partition("e")
    half = F(10)**(int(exponent or 0) - len(mantissa.partition(".")[2])) / 2
    return F(text)-half, F(text)+half


def groups(prefix):
    unique = {}
    for j, col in enumerate(zip(*prefix)):
        try:
            if len(set(col)) >= 3 and all(F(v) > 0 for v in col):
                unique.setdefault(col, []).append(j)
        except ValueError:
            continue
    return list(unique.values())


def independent_options(edges, factors, d):
    # Relax the shared latent into a separate variable for each target.
    # A scale must lie in every row's interval divided by its monomial.
    # Normalize each scale by multiplying it by the first monomial.
    options = []
    for p, q, ratios in factors:
        low, high = edges[0]
        for (s,t), k in zip(edges[1:], ratios):
            if low*k >= t or high*k <= s:
                break
            low, high = max(low, s/k), min(high, t/k)
        else:
            options.append((p,q,d))
    return options


def upper(rows, columns, goal):
    # One relaxed output per distinct non-parent field, with no restrictions
    # on the number of latent hits. Any genuine model must survive this test.
    x = {j: [F(r[j]) for r in rows] for j in columns}
    xs = {(j,p): [u**p for u in x[j]] for j in columns for p in POWERS}
    cells = {j: [box(r[j]) for r in rows] for j in columns}
    ratios = {(j,c): [(s/v,t/u) for (s,t),(u,v) in zip(cells[j],cells[c])]
              for j,c in product(columns, repeat=2) if j != c}
    histogram = Counter()
    finalists = []
    for a,b in combinations(columns, 2):
        factors = []
        for p,q in product(POWERS, repeat=2):
            vec = [u*v for u,v in zip(xs[a,p],xs[b,q])]
            factors.append((p,q,[z/vec[0] for z in vec[1:]]))
        fixed = {j: independent_options(cells[j], factors, 0)
                 for j in columns if j not in (a,b)}
        for c in fixed:
            hits = {j: opts + independent_options(ratios[j,c], factors, 1)
                    for j,opts in fixed.items() if j != c}
            targets = {j:t for j,t in hits.items() if t}
            histogram[len(targets)] += 1
            if len(targets) >= goal:
                finalists.append(((a,b,c),targets))
    require(sum(histogram.values()) == comb(len(columns),2)*(len(columns)-2), "count")
    require(len(finalists) == 1 and max(histogram) == goal, "parent or target tie")
    parents, options = finalists[0]
    require(all(len(v) == 1 for v in options.values()), "term tie")
    terms = {j:v[0] for j,v in options.items()}
    print("Rows", [r[0] for r in rows], "fields", len(columns))
    print("Upper counts by number of outputs", dict(sorted(histogram.items())))
    print("Sole candidate", parents, terms)
    return parents, terms


def validate_model(columns, parents, terms):
    a,b,c = parents
    require(len(set(parents)) == 3 and a < b, "parent roles")
    require(not set(parents).intersection(terms), "target used as a parent")
    require(set(parents).union(terms).issubset(columns), "out-of-scope field")
    require(sum(d for p,q,d in terms.values()) >= 3, "too few latent outputs")
    for p,q,d in terms.values():
        require(p in POWERS and q in POWERS and d in (0,1), "exponent")


def verify_all(rows, parents, terms, scales):
    # Read the printed JSON decimals as exact rationals. Fit a common latent
    # per row inside the anchor cell, holding every coefficient fixed.
    a,b,c = parents
    for r in rows:
        low, high = box(r[c])
        for j,(p,q,d) in terms.items():
            k = F(r[a])**p * F(r[b])**q * scales[str(j)]
            s,t = (v/k for v in box(r[j]))
            if d:
                low,high = max(low,s),min(high,t)
            else:
                require(s < 1 < t, "direct output")
        require(low < high, "no common latent")
    print("Fixed scale witnesses", len(rows), "rows")


def pair_witness(i, k, parents, terms, centers, intervals):
    # A latent ratio z_i/z_k must fit the anchor ratio interval and
    # every dependent output ratio after division by the two axis powers.
    a,b,c = parents
    x = centers[i][a]/centers[k][a]
    y = centers[i][b]/centers[k][b]
    u,v = intervals[i][c]
    s,t = intervals[k][c]
    low,high = u/t,v/s
    for j,(p,q,d) in terms.items():
        m = x**p * y**q
        l1,h1 = intervals[i][j]
        l2,h2 = intervals[k][j]
        if d:
            low,high = max(low,l1/(h2*m)),min(high,h1/(l2*m))
            if low >= high:
                return False
        elif not l1/h2 < m < h1/l2:
            return False

    # Construct both latents and every shared coefficient and verify the
    # proposed alternative directly against the individual printed cells.
    ratio = (low+high)/2
    z2 = (max(s,u/ratio)+min(t,v/ratio))/2
    z1 = z2*ratio
    require(u < z1 < v and s < z2 < t, "latent outside anchor")
    for j,(p,q,d) in terms.items():
        m1 = centers[i][a]**p * centers[i][b]**q * z1**d
        m2 = centers[k][a]**p * centers[k][b]**q * z2**d
        l1,h1 = intervals[i][j]
        l2,h2 = intervals[k][j]
        scale = (max(l1/m1,l2/m2)+min(h1/m1,h2/m2))/2
        require(scale > 0 and l1 < m1*scale < h1 and l2 < m2*scale < h2,
                "alternative coefficient")
    return True


def exclude_every_pair(rows, columns, parents, terms):
    # It is enough to find ONE distinct feasible assignment with >=6
    # targets per pair. Search the following explicit list until one works.
    # These alternatives serve as lower certificates only.
    alternatives = [
        ("extra 9", parents, terms | {9:(1,0,0)}),
        ("anchor 35", (18,34,35), {4:(1,0,0), 20:(1,-1,0), 22:(2,2,1),
                                  23:(3,1,1), 24:(3,1,1), 27:(-2,3,1)}),
        ("axis 4", (4,20,27), {j if j != 4 else 18:t for j,t in terms.items()}),
    ]
    alternatives.extend(("extra 1",parents,terms | {1:(p,q,0)})
                        for p,q in product(POWERS,repeat=2))
    for _,alts,outputs in alternatives:
        validate_model(columns,alts,outputs)
        require(len(outputs) >= 6 and (alts,outputs) != (parents,terms), "not a rival")
    centers = [{j:F(r[j]) for j in columns} for r in rows]
    intervals = [{j:box(r[j]) for j in columns} for r in rows]
    counts = Counter()
    for i,k in combinations(range(len(rows)), 2):
        for label,alts,outputs in alternatives:
            if pair_witness(i,k,alts,outputs,centers,intervals):
                counts[label] += 1
                break
        else:
            raise ArithmeticError(f"No obstruction for rows {i+1},{k+1}")
    require(sum(counts.values()) == comb(len(rows),2), "pair count")
    print("Distinct rival for every pair", sum(counts.values()), dict(counts))


def main(root):
    path, = (root / "data").glob("*.tab")
    rows = [line.split() for line in path.read_text().splitlines()[1:]]
    require(len(rows) == 118 and all(len(r) == 36 for r in rows), "input shape")
    classes = groups(rows[:70])
    labels = tuple(g[0] for g in classes)
    require(len(labels) == 16 and all(box(r[j])[0] > 0
            for r in rows for j in labels), "positive cells")
    saved = json.loads((root / "results" / "scan.json").read_text(), parse_float=F)
    require(saved["groups"] == classes, "field groups")
    winner, = [m for m in saved["models"] if len(m["terms"]) == 6]
    # Fixed post-hoc row subsets. One row never suffices because each output
    # has a free positive scale that can hit its exact center independently.
    for cols,goal,selection in ((SMALL,5,(16,19)), (labels,6,(16,18,19))):
        parents,terms = upper([rows[i-1] for i in selection], cols, goal)
        validate_model(cols,parents,terms)
        reference = {int(j):tuple(t) for j,t in winner["terms"].items() if int(j) in cols}
        require(list(parents) == winner["parents"] and terms == reference, "winner mismatch")
        verify_all(rows,parents,terms,winner["constants"])
        if goal == 6:
            exclude_every_pair(rows,cols,parents,terms)
    print("Minimum subset sizes for the two fixed field sets  2 and 3")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
