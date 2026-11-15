# SPDX-License-Identifier: MIT
"""Small helpers for sets of 1D intervals ``[(a, b), ...]`` along a seam (``u`` in mm)."""

EPS = 1e-9


def merge(ivs, gap=EPS):
    """Sorted union. Intervals closer than ``gap`` are joined; empty ones are dropped."""
    out = []
    for a, b in sorted(iv for iv in ivs if iv[1] - iv[0] > EPS):
        if out and a <= out[-1][1] + gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def subtract(ivs, cuts):
    """``ivs`` minus ``cuts``."""
    out = []
    cuts = merge(cuts)
    for a, b in merge(ivs):
        pieces = [(a, b)]
        for c0, c1 in cuts:
            nxt = []
            for p0, p1 in pieces:
                if c1 <= p0 or c0 >= p1:
                    nxt.append((p0, p1))
                    continue
                if c0 > p0:
                    nxt.append((p0, c0))
                if c1 < p1:
                    nxt.append((c1, p1))
            pieces = nxt
        out.extend(p for p in pieces if p[1] - p[0] > EPS)
    return out


def intersect(ivs, others):
    out = []
    for a, b in merge(ivs):
        for c, d in merge(others):
            lo, hi = max(a, c), min(b, d)
            if hi - lo > EPS:
                out.append((lo, hi))
    return merge(out)


def dilate(ivs, r):
    return merge([(a - r, b + r) for a, b in ivs])


def total(ivs):
    return sum(b - a for a, b in ivs)


def wrap(ivs, length):
    """Map intervals that may stick out of ``[0, length]`` back into it (closed seams)."""
    out = []
    for a, b in ivs:
        if b - a >= length - EPS:
            return [(0.0, length)]
        shift = (a // length) * length
        a, b = a - shift, b - shift
        if b <= length:
            out.append((a, b))
        else:
            out.extend([(a, length), (0.0, b - length)])
    return merge(out)


def locate(ivs, x):
    """Map ``x`` in ``[0, total(ivs))`` to a position inside the concatenated intervals."""
    for a, b in ivs:
        if x <= b - a:
            return a + x
        x -= b - a
    return ivs[-1][1]
