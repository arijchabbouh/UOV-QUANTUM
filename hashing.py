"""
Step 4: hash a message to m elements of GF(q).

The signer and the verifier must compute the SAME target t = (t_1, ..., t_m)
from the message. We use SHAKE-256, an "extendable output function": it can
produce as many output bytes as we ask for, and asking for more bytes only
appends to the output (the first bytes never change).

Simplification: real UOV hashes (message || random salt). We hash the message
alone, which is enough to understand the scheme.
"""

import hashlib


def bytes_to_gf16(data, m):
    """Split each byte into two 4-bit halves (low half first, then high half).

    Every nibble is a number 0..15 = exactly one GF16 element, so every value
    is equally likely: no bias, nothing wasted.
    """
    out = []
    for byte in data:
        out.append(byte & 0x0F)        # low 4 bits
        out.append(byte >> 4)          # high 4 bits
    if len(out) < m:
        raise ValueError("not enough bytes")
    return out[:m]


def bytes_to_gf31(data, m):
    """Rejection sampling: skip bytes >= 248, reduce the others mod 31.

    WHY 248: 248 = 8 * 31. Bytes 0..247 hit each value 0..30 exactly 8 times.
    The 8 bytes 248..255 would give 0..7 a 9th chance -> those values would be
    more likely (bias). Throwing those bytes away keeps every value equally likely.
    Cost: only 8/256 ~ 3% of bytes are wasted.
    Returns None if the bytes run out (the caller then asks SHAKE for more).
    """
    out = []
    for byte in data:
        if byte >= 248:
            continue                   # rejected: would cause bias
        out.append(byte % 31)
        if len(out) == m:
            return out
    return None


def hash_to_field(F, message, m):
    """Return the target t: a list of m elements of F, derived from message."""
    if isinstance(message, str):
        message = message.encode("utf-8")

    if F.q == 16:
        nbytes = (m + 1) // 2                  # 2 elements per byte
        return bytes_to_gf16(hashlib.shake_256(message).digest(nbytes), m)

    if F.q == 31:
        nbytes = m + 16                        # a few spare bytes for rejections
        while True:
            t = bytes_to_gf31(hashlib.shake_256(message).digest(nbytes), m)
            if t is not None:
                return t
            nbytes *= 2                        # very unlikely: just ask for more

    raise ValueError(f"unsupported field {F}")
