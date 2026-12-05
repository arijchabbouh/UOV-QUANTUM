"""
Step 6: UOV verification.

Only public data is used: the public key P, the message, the signature s.
  1. t = hash(message)            (same function as the signer, step 4)
  2. evaluate every public equation at s: P_k(s) = s^T P_k s
  3. accept  <=>  P_k(s) == t_k for EVERY k

Easy to check, hard to forge: finding s without O means solving m random
quadratic equations, the hard problem UOV relies on.
"""

from linalg import quad_form
from hashing import hash_to_field


def verify(F, pk, message, signature):
    """Return True if signature is valid for message under public key pk."""
    n = len(pk[0])
    m = len(pk)

    # A signature of the wrong length or with out-of-field values is garbage:
    # reject it before doing any arithmetic (table lookups would crash or lie).
    if len(signature) != n or not all(0 <= x < F.q for x in signature):
        return False

    t = hash_to_field(F, message, m)
    for P, tk in zip(pk, t):
        if quad_form(F, P, signature) != tk:
            return False          # one wrong equation is enough to reject
    return True
