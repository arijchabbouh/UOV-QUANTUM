import random
import pytest
from field import GF16, GF31
from keygen import keygen
from sign import sign
from verify import verify

FIELDS = [GF16(), GF31()]
V, O_ = 12, 6                       # "Tiny" parameters: fast enough for 1000 signatures


@pytest.fixture(params=FIELDS, ids=repr)
def setup(request):
    F = request.param
    rng = random.Random(30)
    sk, pk = keygen(F, V, O_, rng)
    return F, sk, pk, rng


def test_1000_random_messages_are_accepted(setup):
    F, sk, pk, rng = setup
    for _ in range(1000):
        msg = bytes(rng.randrange(256) for _ in range(rng.randint(0, 64)))
        s, _ = sign(F, sk, pk, msg, rng)
        assert verify(F, pk, msg, s)


def test_changing_any_number_of_the_signature_is_rejected(setup):
    F, sk, pk, rng = setup
    for i in range(5):
        msg = f"message {i}"
        s, _ = sign(F, sk, pk, msg, rng)
        for pos in range(len(s)):             # tamper with EVERY position in turn
            bad = s[:]
            bad[pos] = F.add(bad[pos], 1)     # +1 in the field: always a different value
            assert not verify(F, pk, msg, bad)


def test_changing_the_message_is_rejected(setup):
    F, sk, pk, rng = setup
    s, _ = sign(F, sk, pk, "pay 10 euros", rng)
    assert verify(F, pk, "pay 10 euros", s)
    assert not verify(F, pk, "pay 99 euros", s)
    assert not verify(F, pk, "pay 10 euros ", s)


def test_signature_from_another_key_is_rejected(setup):
    F, sk, pk, rng = setup
    sk2, pk2 = keygen(F, V, O_, rng)
    s, _ = sign(F, sk2, pk2, "hello", rng)
    assert verify(F, pk2, "hello", s)
    assert not verify(F, pk, "hello", s)


def test_malformed_signature_is_rejected(setup):
    F, sk, pk, rng = setup
    s, _ = sign(F, sk, pk, "hello", rng)
    assert not verify(F, pk, "hello", s[:-1])          # too short
    assert not verify(F, pk, "hello", s + [0])         # too long
    assert not verify(F, pk, "hello", s[:-1] + [F.q])  # value outside the field
