"""Small, dependency-free statistics used by the scorers and reports."""

from __future__ import annotations

import math
import random
from collections import Counter
from collections.abc import Callable, Hashable, Sequence
from typing import TypeVar

T = TypeVar("T")

Z95 = 1.959963984540054


def wilson(successes: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (well-behaved near 0 and 1)."""
    if n == 0:
        return (math.nan, math.nan)
    if successes == 0:
        return (0.0, _wilson_upper(0, n, z))
    if successes == n:
        return (1 - _wilson_upper(0, n, z), 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _wilson_upper(successes: int, n: int, z: float) -> float:
    return wilson(successes, n, z)[1] if 0 < successes < n else (z * z / n) / (1 + z * z / n)


def percentile(sorted_values: Sequence[float], q: float) -> float:
    if not sorted_values:
        return math.nan
    pos = q * (len(sorted_values) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def bootstrap(
    units: Sequence[T],
    statistic: Callable[[list[T]], float],
    *,
    resamples: int = 2000,
    seed: int = 0,
) -> tuple[float, float]:
    """Percentile bootstrap CI (95%) of ``statistic`` by resampling ``units``.

    Pass clusters (e.g. all items generated from one bias template) as units to get a
    cluster bootstrap, which does not pretend correlated items are independent.
    """
    if not units:
        return (math.nan, math.nan)
    rng = random.Random(seed)
    n = len(units)
    values = []
    for _ in range(resamples):
        value = statistic([units[rng.randrange(n)] for _ in range(n)])
        if not math.isnan(value):
            values.append(value)
    values.sort()
    return (percentile(values, 0.025), percentile(values, 0.975))


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else math.nan


def paired_bootstrap(
    a: dict[str, float], b: dict[str, float], *, resamples: int = 10000, seed: int = 0
) -> dict[str, float]:
    """Difference of means (a - b) on shared items, its 95% CI and a two-sided p-value."""
    shared = sorted(set(a) & set(b))
    if not shared:
        return {"n": 0, "diff": math.nan, "lo": math.nan, "hi": math.nan, "p": math.nan}
    diffs = [a[k] - b[k] for k in shared]
    observed = mean(diffs)
    rng = random.Random(seed)
    n = len(diffs)
    samples = sorted(mean([diffs[rng.randrange(n)] for _ in range(n)]) for _ in range(resamples))
    below = sum(1 for s in samples if s <= 0) / resamples
    above = sum(1 for s in samples if s >= 0) / resamples
    return {
        "n": n,
        "diff": observed,
        "lo": percentile(samples, 0.025),
        "hi": percentile(samples, 0.975),
        "p": min(1.0, 2 * min(below, above)),
    }


def cohen_kappa(first: Sequence[Hashable], second: Sequence[Hashable]) -> float:
    if len(first) != len(second):
        raise ValueError("label sequences differ in length")
    n = len(first)
    if n == 0:
        return math.nan
    observed = sum(1 for x, y in zip(first, second, strict=True) if x == y) / n
    ca, cb = Counter(first), Counter(second)
    expected = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if expected == 1:
        return 1.0 if observed == 1 else math.nan
    return (observed - expected) / (1 - expected)


def fleiss_kappa(ratings: Sequence[Sequence[Hashable]]) -> float:
    """Fleiss' kappa; ``ratings[i]`` holds every rater's label for item ``i``."""
    rows = [list(r) for r in ratings if len(r) >= 2]
    if not rows or len({len(r) for r in rows}) != 1:
        return math.nan
    m = len(rows[0])
    categories = sorted({label for row in rows for label in row}, key=str)
    n = len(rows)
    counts = [[row.count(c) for c in categories] for row in rows]
    p_items = [(sum(x * x for x in row) - m) / (m * (m - 1)) for row in counts]
    p_bar = mean(p_items)
    shares = [sum(row[j] for row in counts) / (n * m) for j in range(len(categories))]
    p_e = sum(s * s for s in shares)
    if p_e == 1:
        return 1.0 if p_bar == 1 else math.nan
    return (p_bar - p_e) / (1 - p_e)
