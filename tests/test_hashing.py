from collections import Counter
import pytest
from field import GF16, GF31
from hashing import hash_to_field, bytes_to_gf16, bytes_to_gf31

FIELDS = [GF16(), GF31()]


@pytest.mark.parametrize("F", FIELDS, ids=repr)
@pytest.mark.parametrize("m", [1, 6, 8, 10, 33])
def test_length_and_range(F, m):
    t = hash_to_field(F, "hello", m)
    assert len(t) == m
    assert all(0 <= x < F.q for x in t)


@pytest.mark.parametrize("F", FIELDS, ids=repr)
def test_deterministic_and_message_dependent(F):
    """Same message -> same target (verifier recomputes it). Different -> different."""
    assert hash_to_field(F, "msg", 8) == hash_to_field(F, b"msg", 8)
    assert hash_to_field(F, "msg", 8) != hash_to_field(F, "msh", 8)


def test_gf16_nibble_split():
    # 0xA3 -> low nibble 3, high nibble 10 (0xA)
    assert bytes_to_gf16(bytes([0xA3, 0x5F]), 4) == [3, 10, 15, 5]
    assert bytes_to_gf16(bytes([0xA3, 0x5F]), 3) == [3, 10, 15]


def test_gf31_rejects_bytes_248_and_above():
    data = bytes([248, 255, 30, 31, 247, 250, 62])
    # 248, 255, 250 skipped; 30 -> 30, 31 -> 0, 247 -> 247 % 31 = 30, 62 -> 0
    assert bytes_to_gf31(data, 4) == [30, 0, 30, 0]
    assert bytes_to_gf31(bytes([249, 1]), 2) is None   # ran out of bytes


@pytest.mark.parametrize("F", FIELDS, ids=repr)
def test_output_is_roughly_uniform(F):
    """Every field value should appear about equally often (no bias)."""
    counts = Counter()
    for i in range(1000):
        counts.update(hash_to_field(F, f"message {i}", F.q))
    expected = 1000                    # 1000 messages * q values / q
    assert set(counts) == set(range(F.q))
    assert all(0.85 * expected < c < 1.15 * expected for c in counts.values())
