import random
import pytest
from field import GF16, GF31
from linalg import quad_form, random_vector
from keygen import keygen, oil_vector

FIELDS = [GF16(), GF31()]
SIZES = [(4, 2), (12, 6), (16, 8)]          # (v, o)


@pytest.mark.parametrize("F", FIELDS, ids=repr)
@pytest.mark.parametrize("v,o", SIZES)
def test_public_key_shape(F, v, o):
    """m = o matrices, each n x n, upper triangular (zeros below the diagonal)."""
    O, pk = keygen(F, v, o, random.Random(10))
    n = v + o
    assert len(O) == v and all(len(r) == o for r in O)
    assert len(pk) == o
    for P in pk:
        assert len(P) == n and all(len(r) == n for r in P)
        assert all(P[i][j] == 0 for i in range(n) for j in range(i))


@pytest.mark.parametrize("F", FIELDS, ids=repr)
@pytest.mark.parametrize("v,o", SIZES)
def test_public_equations_vanish_on_oil_subspace(F, v, o):
    """THE trapdoor property: P_k(O y, y) == 0 for random y and every k."""
    rng = random.Random(11)
    O, pk = keygen(F, v, o, rng)
    for _ in range(50):
        x = oil_vector(F, O, random_vector(F, o, rng))
        assert all(quad_form(F, P, x) == 0 for P in pk)


@pytest.mark.parametrize("F", FIELDS, ids=repr)
def test_random_vectors_usually_do_not_vanish(F):
    """Sanity check: outside the oil subspace the equations are NOT all zero,
    so the property above is special, not an accident of the construction."""
    rng = random.Random(12)
    O, pk = keygen(F, 12, 6, rng)
    nonzero = sum(any(quad_form(F, P, random_vector(F, 18, rng)) for P in pk)
                  for _ in range(100))
    assert nonzero > 95


def test_secure_rng_by_default():
    """With no rng given, keygen uses the secrets module and still works."""
    F = GF31()
    O, pk = keygen(F, 6, 3)
    x = oil_vector(F, O, [1, 2, 3])
    assert all(quad_form(F, P, x) == 0 for P in pk)
