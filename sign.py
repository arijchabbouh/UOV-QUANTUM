"""
Step 5: UOV signing.

We look for a signature s with P_k(s) = t_k for every k, where t = hash(message).

Trick: write s = (a, 0) + (O y, y)   [vinegar point + oil point]
  - a (vinegar, v values) is chosen at random, then FIXED.
  - y (o values) is the unknown.
Expanding P_k(vinegar point + oil point) gives three pieces:
  P_k(a, 0)                 = a^T P1 a                    = c_k   (a constant)
  P_k(O y, y)               = 0                                   (trapdoor, step 3)
  cross term vinegar x oil  = (a^T (P1 + P1^T) O + a^T P2) y = row_k . y (LINEAR in y)
So the m quadratic equations become a LINEAR system  M y = t - c,
which Gaussian elimination solves. If M is singular, new vinegar, retry.
"""

import secrets

from linalg import (transpose, mat_add, mat_mul, mat_vec, vec_mat, vec_add,
                    vec_sub, quad_form, random_vector, solve)
from hashing import hash_to_field


def split_blocks(P, v):
    """Cut an n x n public matrix into its blocks P1 (v x v) and P2 (v x o).

    The signer only needs these two: they are the parts that touch the vinegar.
    (P3, the oil x oil block, never appears in the linear system: it is
    cancelled by the trapdoor.)
    """
    P1 = [row[:v] for row in P[:v]]
    P2 = [row[v:] for row in P[:v]]
    return P1, P2


def linear_system(F, O, pk, a):
    """Build the o x o matrix M and the constants c for a fixed vinegar a.

    WHY P1 + P1^T and not 2*P1: P1 is upper triangular, NOT symmetric, so the
    cross term u^T P w + w^T P u equals u^T (P + P^T) w, not 2 u^T P w.
    (And in GF16, 2 = 0, so a "2P" formula would wrongly give 0.)
    """
    v = len(a)
    M, c = [], []
    for P in pk:
        P1, P2 = split_blocks(P, v)
        S = mat_add(F, P1, transpose(P1))                 # P1 + P1^T
        row = vec_add(F, vec_mat(F, a, mat_mul(F, S, O)),  # a^T (P1 + P1^T) O
                         vec_mat(F, a, P2))                # + a^T P2
        M.append(row)
        c.append(quad_form(F, P1, a))                     # a^T P1 a
    return M, c


def sign(F, sk, pk, message, rng=None, max_tries=1000):
    """Sign message. Returns (signature, retries).

    signature: list of n = v + o field elements, s = (a + O y, y).
    retries  : how many times the vinegar had to be re-drawn (singular M).
    rng      : random.Random(seed) for reproducible tests, None -> secrets.
    """
    if rng is None:
        rng = secrets.SystemRandom()   # vinegar MUST be unpredictable in real use

    O = sk
    v = len(O)
    m = len(pk)
    t = hash_to_field(F, message, m)

    for retries in range(max_tries):
        a = random_vector(F, v, rng)              # 1. random vinegar
        M, c = linear_system(F, O, pk, a)         # 2. equations become linear
        y = solve(F, M, vec_sub(F, t, c))         # 3. solve M y = t - c
        if y is None:
            continue                              # singular: bad vinegar, retry
        s = vec_add(F, a, mat_vec(F, O, y)) + y   # 4. s = (a + O y, y)
        return s, retries

    raise RuntimeError("signing failed: too many singular systems")
