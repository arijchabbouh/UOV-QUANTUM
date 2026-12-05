import random
import pytest
from field import GF16, GF31
from linalg import quad_form, random_vector, dot, vec_add
from keygen import keygen, oil_vector
from hashing import hash_to_field
import sign as sign_module
from sign import sign, linear_system

FIELDS = [GF16(), GF31()]
SIZES = [(4, 2), (12, 6), (16, 8)]


@pytest.mark.parametrize("F", FIELDS, ids=repr)
@pytest.mark.parametrize("v,o", SIZES)
def test_equations_are_linear_once_vinegar_is_fixed(F, v, o):
    """Core claim: P_k(a + O y, y) == c_k + row_k . y for ANY y."""
    rng = random.Random(20)
    O, pk = keygen(F, v, o, rng)
    a = random_vector(F, v, rng)
    M, c = linear_system(F, O, pk, a)
    for _ in range(20):
        y = random_vector(F, o, rng)
        x = vec_add(F, a + [0] * o, oil_vector(F, O, y))
        for P, row, ck in zip(pk, M, c):
            assert quad_form(F, P, x) == F.add(ck, dot(F, row, y))


@pytest.mark.parametrize("F", FIELDS, ids=repr)
@pytest.mark.parametrize("v,o", SIZES)
def test_signature_satisfies_public_equations(F, v, o):
    rng = random.Random(21)
    O, pk = keygen(F, v, o, rng)
    for i in range(20):
        msg = f"message {i}"
        s, retries = sign(F, O, pk, msg, rng)
        assert len(s) == v + o and retries >= 0
        t = hash_to_field(F, msg, o)
        assert [quad_form(F, P, s) for P in pk] == t


def test_retry_when_system_is_singular(monkeypatch):
    """Force solve() to fail twice: sign must re-draw vinegar and count 2 retries."""
    F = GF31()
    rng = random.Random(22)
    O, pk = keygen(F, 6, 3, rng)
    real_solve = sign_module.solve
    calls = {"n": 0}

    def flaky_solve(F_, M, t):
        calls["n"] += 1
        return None if calls["n"] <= 2 else real_solve(F_, M, t)

    monkeypatch.setattr(sign_module, "solve", flaky_solve)
    s, retries = sign(F, O, pk, "hi", rng)
    # at least our 2 forced failures; a real singular system may add more.
    # Every solve() call except the last one was a failure -> a retry.
    assert retries >= 2
    assert retries == calls["n"] - 1
    assert [quad_form(F, P, s) for P in pk] == hash_to_field(F, "hi", 3)


def test_secure_rng_by_default():
    F = GF16()
    O, pk = keygen(F, 12, 6)
    s, _ = sign(F, O, pk, "hello")
    assert [quad_form(F, P, s) for P in pk] == hash_to_field(F, "hello", 6)
