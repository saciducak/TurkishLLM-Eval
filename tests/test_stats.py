import math

import pytest

from turkishllm_eval.stats import (
    bootstrap,
    cohen_kappa,
    fleiss_kappa,
    mean,
    paired_bootstrap,
    wilson,
)


def test_wilson():
    lo, hi = wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-4)
    assert hi == pytest.approx(0.7634, abs=1e-4)
    assert wilson(0, 10)[0] == 0.0
    assert wilson(10, 10)[1] == 1.0
    assert all(math.isnan(x) for x in wilson(0, 0))


def test_cohen_kappa():
    assert cohen_kappa("aabb", "aabb") == 1.0
    assert cohen_kappa("aabb", "abab") == pytest.approx(0.0)
    with pytest.raises(ValueError):
        cohen_kappa("ab", "a")


def test_fleiss_kappa_reference_example():
    # Fleiss (1971) worked example as reproduced on Wikipedia: kappa = 0.210.
    counts = [
        [0, 0, 0, 0, 14],
        [0, 2, 6, 4, 2],
        [0, 0, 3, 5, 6],
        [0, 3, 9, 2, 0],
        [2, 2, 8, 1, 1],
        [7, 7, 0, 0, 0],
        [3, 2, 6, 3, 0],
        [2, 5, 3, 2, 2],
        [6, 5, 2, 1, 0],
        [0, 2, 2, 3, 7],
    ]
    ratings = [[c for c, k in enumerate(row) for _ in range(k)] for row in counts]
    assert fleiss_kappa(ratings) == pytest.approx(0.210, abs=1e-3)


def test_bootstrap_is_seeded():
    data = [0, 1] * 50
    assert bootstrap(data, mean, seed=3) == bootstrap(data, mean, seed=3)
    lo, hi = bootstrap(data, mean, seed=3)
    assert lo < 0.5 < hi


def test_paired_bootstrap():
    same = {str(i): float(i % 2) for i in range(50)}
    assert paired_bootstrap(same, same)["diff"] == 0.0
    better = {k: 1.0 for k in same}
    worse = {k: 0.0 for k in same}
    result = paired_bootstrap(better, worse)
    assert result["diff"] == 1.0
    assert result["p"] < 0.01
    assert paired_bootstrap(better, {"x": 1.0})["n"] == 0
