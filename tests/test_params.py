import random
import pytest
from linalg import random_matrix, solve
from params import PARAMS, get_params, singular_probability
from retry_experiment import measure_retry_rate


@pytest.mark.parametrize("name", PARAMS)
def test_parameter_sets_are_consistent(name):
    F, v, o, m, n = get_params(name)
    assert F.q == PARAMS[name]["q"]
    assert m == o and n == v + o
    assert v > o                       # "unbalanced": more vinegar than oil


def test_theory_values():
    assert singular_probability(16, 6) == pytest.approx(0.0664, abs=5e-4)
    assert singular_probability(31, 8) == pytest.approx(0.0333, abs=5e-4)
    # o barely matters: the 1/q term dominates
    assert singular_probability(16, 10) == pytest.approx(singular_probability(16, 6), abs=1e-4)


@pytest.mark.parametrize("name", ["Tiny", "Prime"])
def test_random_matrices_match_theory(name):
    """Sanity check of the formula itself on plain random matrices (seeded)."""
    F, v, o, m, n = get_params(name)
    rng = random.Random(40)
    N = 4000
    singular = sum(solve(F, random_matrix(F, o, o, rng), [0] * o) is None
                   for _ in range(N))
    assert abs(singular / N - singular_probability(F.q, o)) < 0.015


def test_measure_retry_rate_counts():
    attempts, failed = measure_retry_rate("Tiny", 50)
    assert attempts == 50 + failed
    assert 0 <= failed < 50
