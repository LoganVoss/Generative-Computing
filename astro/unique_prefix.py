"""Independent upper bound on compatible output count, using only rational row intervals.

Pass the astronomy directory containing data/ and results/. The groups defined on
70 rows stay fixed when checking the dependence of the bound on prefix size.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path
import json
import sys


def box(s):
    base, _, exp = s.lower().partition("e")
    half = F(10)**(int(exp or 0) - len(base.partition(".")[2])) / 2
    return F(s) - half, F(s) + half


def groups(rows):
    groups = {}
    for i, col in enumerate(zip(*rows)):
        try:
            if len(set(col)) >= 3 and all(F(v) > 0 for v in col):
                groups.setdefault(col, []).append(i)
        except ValueError:
            continue
    return list(groups.values())


def spans(edges, factors, dependent):
    # Keep the largest prefix for which a single positive scale can fit
    # each target separately. Independent latent choices give an upper bound.
    result = {}
    for p, q, ratios in factors:
        lo, hi = edges[0]
        for n, ((a, b), mult) in enumerate(zip(edges[1:], ratios), 1):
            if lo*mult >= b or hi*mult <= a:
                break
            lo = max(lo, a/mult)
            hi = min(hi, b/mult)
        else:
            n = len(edges)
        result[p, q, dependent] = n
    return result


def upper_bound(rows, columns, goal):
    powers = range(-3, 4)
    x = {j: [F(r[j]) for r in rows] for j in columns}
    xs = {(j,p): [u**p for u in x[j]] for j in columns for p in powers}
    cells = {j: [box(r[j]) for r in rows] for j in columns}
    ratios = {(j,c): [(s/v, t/u) for (s,t),(u,v) in zip(cells[j], cells[c])]
              for j,c in product(columns, repeat=2) if j != c}
    counts = {k: Counter() for k in (17, 18, 19)}
    max_prefix = []
    histogram = Counter()
    top = []
    for a,b in combinations(columns, 2):
        factors = []
        for p,q in product(powers, repeat=2):
            vec = [u*v for u,v in zip(xs[a,p], xs[b,q])]
            factors.append((p,q,[z / vec[0] for z in vec[1:]]))
        fixed = {j: spans(cells[j], factors, 0) for j in columns if j not in (a,b)}
        for c in fixed:
            hits = {j: opts | spans(ratios[j,c], factors, 1)
                    for j,opts in fixed.items() if j != c}
            caps = sorted((max(v.values()) for v in hits.values()), reverse=True)
            for k, tally in counts.items():
                tally[sum(n >= k for n in caps)] += 1
            max_prefix.append((caps[goal-1], (a,b,c)))
            count = caps.count(len(rows))
            histogram[count] += 1
            if count >= goal:
                top.append(((a,b,c), hits))
    if len(top) != 1 or max(histogram) != goal:
        raise ArithmeticError("Expected one parent set at the target count")
    parents, hits = top[0]
    winners = [(j,t) for j, opts in hits.items() for t,n in opts.items() if n==len(rows)]
    if len(winners) != goal:
        raise ArithmeticError("A winning output admits several terms")
    rival = max(val for val,model in max_prefix if model != parents)
    alt = max(n for opts in hits.values() for n in opts.values() if n != len(rows))
    expected = ([(5, 2), (5, 1), (5, 1)] if goal == 5
                else [(7, 2), (7, 1), (6, 1)])
    if [(max(t), t[max(t)]) for t in counts.values()] != expected:
        raise ArithmeticError("Prefix extrema changed")
    if rival != (17 if goal == 5 else 18) or alt > rival:
        raise ArithmeticError("Prefix bound changed")
    print("Triples", len(max_prefix), "local upper count histogram", dict(sorted(histogram.items())))
    print("Longest rival prefix", rival, "longest alternate single term", alt)
    print("Parents", parents, "targets", winners)
    return parents, dict(winners)


def verify_terms(rows, parents, terms, scales):
    # A simultaneous lower witness uses published JSON decimals as exact rationals.
    a,b,c = parents
    for row in rows:
        low, high = box(row[c])
        for j,(p,q,d) in terms.items():
            k = F(row[a])**p * F(row[b])**q * scales[str(j)]
            l, h = (v/k for v in box(row[j]))
            if d:
                low, high = max(low,l), min(high,h)
            elif not l < 1 < h:
                raise ArithmeticError("Direct target mismatch")
        if not low < high:
            raise ArithmeticError("No common latent value")
    print("Simultaneous witness", len(rows), "rows", parents, len(terms), "targets")


def main(root):
    path, = (root / "data").glob("*.tab")
    rows = [line.split() for line in path.read_text().splitlines()[1:]]
    prefix = rows[:70]
    labels = [v[0] for v in groups(prefix)]
    exact = json.loads((root / "results" / "scan.json").read_text(), parse_float=F)
    model, = [m for m in exact["models"] if len(m["terms"]) == 6]
    # These decimal witnesses for rows 1–17 are certificates, checked
    # below with exact arithmetic, and play no role in the search.
    alt = {20:(1,-1,0), 22:(2,2,1), 23:(3,1,1), 24:(3,1,1),
           27:(-2,3,1), 4:(1,0,0), 9:(1,0,0)}
    coefs = dict(zip(map(str, alt), map(F, (
        "0.5707038429594292323310588215", "1.250066934698333474518536485e37",
        "1.617435916664182526403867655e-9", "3.234871854601828628793617869e-9",
        "0.8276641726059598336673685062", "0.05555549947518475018929827029",
        "0.2777776902771583188477259194"))))
    for cols,goal in (([18,20,22,23,24,27,34,35],5), (labels,6)):
        parents, terms = upper_bound(prefix, cols, goal)
        verify_terms(rows, parents, terms, model["constants"])
        other = {j:t for j,t in alt.items() if j in cols}
        verify_terms(rows[:17], (18,34,35), other, coefs)
        if goal == 6:
            verify_terms(rows[:18], parents, terms | {9:(1,0,0)},
                         model["constants"] | {"9":coefs["9"]})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
