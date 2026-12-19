"""Recheck finite inequalities in three Zenith preprints using the standard library.

These tests concern counts and code budgets. They do not execute the older encoders.
Only the displayed logarithms, ratios and root estimate use rounded arithmetic.
"""
from decimal import Decimal, localcontext
from fractions import Fraction
from math import factorial, log2, prod


def check(ok, label):
    if not ok:
        raise ArithmeticError(label)


def shuffled_table():
    """Zenith Unbounded Lossless Compression, pp. 4–6. One copy of each column."""
    for r, bits, total in [(4, 115, 19), (6, 848, 110), (8, 4982, 627),
                           (10, 26199, 3279), (11, 58611, 7331), (12, 129596, 16204)]:
        M = 2**r
        # Row permutations, column permutations and an injection from M-1 rows.
        labeled = factorial(M - 1) * factorial(M)**2
        bases = prod(M - 2**j for j in range(r))
        classes, remainder = divmod(labeled, bases)
        check(remainder == 0 and 2**(bits - 1) < classes <= 2**bits, "table count")
        # Three format bytes and gamma lengths for r and the copy count 1.
        header = 24 + (2 * r.bit_length() - 1) + 1
        check((header + bits + 7) // 8 == total, "framed table")
    raw = M * (M - 1) // 8
    check((raw, header, 8 * total - header - bits) == (2096640, 32, 4), "largest case")
    print(f"Table   {raw:,} bytes   {bits:,} index bits   {total:,} framed bytes")


def utf8():
    """Zenith UTF8 Theorem, pp. 3–5 and 11. Boundary rules differ by experiment."""
    weights = [128, 1920, 61440, 1048576]
    u = [1]
    for _ in range(58):
        u.append(sum(w * count for w, count in zip(weights, reversed(u))))
    q = 256
    check(u[9] > (q**9 - 1) // (q - 1), "nine-byte obstruction")
    check(u[9] + u[10] < q**9, "ten-byte allocation")
    # U(n+1)/U(n) is bounded by this number since U(n) >= 128 U(n-1).
    growth = sum(Fraction(w, 128**i) for i, w in enumerate(weights))
    check(growth == Fraction(589, 4) < q, "decreasing allocation fraction")
    conflicts = []
    for n in range(1, 59):
        p = ((u[n] - 1).bit_length() + 7) // 8
        if sum(u[p:n+1]) > q**p:
            conflicts.append((n, p))
    check(conflicts == [(58, 52)], "first joint allocation conflict")

    # Exact Kraft masses for one-byte savings from length n onward.
    full = 1 / (1 - sum(Fraction(w, q**i) for i, w in enumerate(weights, 1)))

    def kraft(n):
        return q * (full - sum(Fraction(u[i], q**i) for i in range(n)))

    check(kraft(10) > 1 and kraft(11) + Fraction(1, 32) < Fraction(255, 256),
          "stream threshold and reserve")
    # Bound the positive root of sum w_i / x**i = 1 by rational endpoints.
    lo = Fraction(14456775126843762, 10**14)
    hi = lo + Fraction(1, 10**14)

    def characteristic(x):
        return sum(w / x**i for i, w in enumerate(weights, 1))

    check(characteristic(lo) > 1 > characteristic(hi), "positive root")
    with localcontext() as ctx:
        ctx.prec = 36
        x = Decimal(lo.numerator) / lo.denominator
        savings = 100 * (1 - x.ln() / Decimal(q).ln())
    print(f"UTF-8   U9={u[9]:,}   K10={float(kraft(10)):.9f}   "
          f"K11={float(kraft(11)):.9f}   limiting saving {savings:.8f}%")


def lift():
    """Zenith Lift, pp. 6–9. Permutations of 256 bytes at strides 1 through 30."""
    n, q, p, budget, e = 1_000_000, 256, 30, 2261, 821
    # Volume of a byte-substitution ball. The shell recurrence is exact.
    volume = shell = 1
    for j in range(1, e + 1):
        shell, rem = divmod(shell * (n - j + 1) * (q - 1), j)
        check(rem == 0, "shell count")
        volume += shell
    extra, rem = divmod(shell * (n - e) * (q - 1), e + 1)
    check(rem == 0, "next shell")
    descriptions = factorial(q) * sum(q**j for j in range(1, p + 1))
    needed = descriptions * volume
    available = 2 * q**(budget - 1)  # two legal first bytes for this family
    check((needed - 1).bit_length() == 18081 and needed <= available, "821 upper bound")
    # A single 256-cycle and p lanes. At least one mismatch per lane per
    # complete turn for distinct cycles, or an entire differing lane otherwise.
    distance = min(p * ((n // p) // q), n // p)
    check(distance > 2 * (e + 1), "disjoint next-radius balls")
    centers = factorial(q) * q**(p - 1)
    all_records = (q**(budget + 1) - 1) // (q - 1)
    required = centers * (volume + extra)
    check(required > all_records, "822 impossibility")
    print(f"Lift    821 changes   {log2(needed):,.6f} bits of 18,081   "
          f"822 lower count / all records {required / all_records:.6f}")


if __name__ == "__main__":
    shuffled_table()
    utf8()
    lift()
