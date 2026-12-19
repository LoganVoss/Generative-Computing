"""Bounded expression synthesis and exact subset planning for a shared array schema."""
import lzma
import numpy as np
from reader import column, evaluate


def mask(program):
    return sum(1 << (ord(c)-65) for c in set(program) if c.isupper())


def proposals(xs):
    # Names, filenames, upstream generation scripts and target IDs are absent.
    terms = {chr(65+i): x for i, x in enumerate(xs)}
    shallow = dict(terms)
    for key, x in terms.items():
        for op in 'tsmhanu':
            if x.dtype.kind == 'b' and op == 'n':
                continue
            p = op+key
            y = evaluate(p, xs)
            if y.ndim and not (x.shape == y.shape and np.array_equal(x, y) and op != 'a'):
                shallow[p] = y
                yield p
    # Arithmetic over leaves and shallow terms with at least one direct input.
    shapes = {x.shape for x in xs}
    for p, x in shallow.items():
        for q, y in shallow.items():
            if len(p)+len(q) > 3 or x.dtype.kind == 'b' or y.dtype.kind == 'b':
                continue
            try:
                if np.broadcast_shapes(x.shape, y.shape) not in shapes:
                    continue
            except ValueError:
                continue
            for op in '+-*/':
                if op in '+*' and p > q:
                    continue
                yield op+p+q
    # A relation is a matrix obtained by comparing two discrete axes.
    # Compose these matrices with reductions and ordinary linear algebra.
    axes = {k: x for k, x in shallow.items() if x.ndim == 1
            and x.dtype.kind in 'iu' and k[0] not in 'ns'}
    for k, x in terms.items():
        if x.ndim == 1:
            axes['r'+k] = np.arange(len(x))
    for p, x in axes.items():
        for q, y in axes.items():
            if len(p)+len(q) > 3 or x.size*y.size > 300000:
                continue
            if x.size == y.size or max(x.size, y.size) < 2:
                continue
            rel = 'e'+p+q
            yield rel
            yield 's'+rel
            for k, a in terms.items():
                if a.shape[0] == y.size and (x.size,)+a.shape[1:] in shapes:
                    yield '@'+rel+k


def spec(a):
    order = 'F' if a.flags.f_contiguous and not a.flags.c_contiguous else 'C'
    return a.dtype.str, a.shape, order


def payload(a):
    return a.tobytes(order=spec(a)[2])


def discover(rows):
    # Reject candidates on the first counterexample. A subset of slots can be
    # used as roots, but a program must never read its own output.
    counts = dict(proposed=0, first_match=0, all_match=0)
    winners = [dict() for _ in rows[0]]
    xs = rows[0]
    with np.errstate(all='ignore'):
        for p in sorted(set(proposals(xs)), key=lambda t: (len(t), t)):
            counts['proposed'] += 1
            deps = mask(p)
            y = evaluate(p, xs)
            if not np.isfinite(y).all():
                continue
            for j, x in enumerate(xs):
                if (deps >> j) & 1 or y.shape != x.shape:
                    continue
                if not np.array_equal(y, x) or column(p, xs, spec(x)) != payload(x):
                    continue
                counts['first_match'] += 1
                if not all(column(p, r, spec(r[j])) == payload(r[j]) for r in rows[1:]):
                    continue
                counts['all_match'] += 1
                key = (deps, sum(not c.isupper() for c in p))
                winners[j].setdefault(key, p)
    return [sorted(d.values()) for d in winners], counts


def literal(rows, j):
    return lzma.compress(b''.join(payload(r[j]) for r in rows), preset=6)


def plan(costs, candidates, limit=99):
    # State = slots already present. Cost per action includes record overhead.
    n = len(costs)
    best = {0: (0, [])}
    for have in range((1 << n)-1):
        cost, history = best[have]
        for j, c in enumerate(costs):
            if have >> j & 1:
                continue
            choices = [(c, 0, '')]
            for p in candidates[j]:
                if not (mask(p) & ~have) and sum(not op.isupper() for op in p) <= limit:
                    choices.append((len(p), mask(p).bit_count(), p))
            price, _, p = min(choices)
            dest = have | (1 << j)
            item = cost + price + 6, history + [(j, p)]
            if dest not in best or item < best[dest]:
                best[dest] = item
    return best[(1 << n)-1]
