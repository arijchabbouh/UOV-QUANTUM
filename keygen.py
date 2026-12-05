"""
Step 3: key generation for (simplified) UOV.

Variables: n = v + o, split into v "vinegar" and o "oil" variables.
Number of public equations: m = o.

Secret key  : O, a random v x o matrix.
              The secret "oil subspace" is every vector of the form (O*y, y),
              i.e. pick any o numbers y, the first v coordinates are then O*y.
Public key  : m matrices P_k (n x n, upper triangular).
              Equation k of the public key is  P_k(x) = x^T P_k x.

The trick: each P_k is built so that P_k(O*y, y) = 0 for EVERY y.
Nobody can see this from P_k alone (it looks random), but the signer,
who knows O, will use it to make signing easy (step 5).
"""

import secrets

from linalg import (transpose, mat_mul, mat_add, random_matrix, random_upper,
                    mat_vec, upper)


def negate_matrix(F, M):
    """-M entry by entry. Uses F.neg so it is correct in GF31 (where -a != a)."""
    return [[F.neg(x) for x in row] for row in M]


def make_P3(F, O, P1, P2):
    """Compute P3 = -upper(O^T P1 O + O^T P2).

    WHY: on an oil vector (O*y, y), the public equation splits into three parts:
        (O y)^T P1 (O y)   +   (O y)^T P2 y   +   y^T P3 y
      = y^T (O^T P1 O) y   +   y^T (O^T P2) y  +   y^T P3 y
      = y^T  M  y          +   y^T P3 y          with M = O^T P1 O + O^T P2.
    We want the total to be 0 for every y, so we choose P3 to be "minus M".
    upper() only folds M into upper-triangular form WITHOUT changing the value
    of y^T M y (see linalg.upper), so the two parts cancel exactly.
    """
    Ot = transpose(O)
    M = mat_add(F, mat_mul(F, mat_mul(F, Ot, P1), O),   # O^T P1 O   (o x o)
                   mat_mul(F, Ot, P2))                   # O^T P2     (o x o)
    return negate_matrix(F, upper(F, M))


def assemble(P1, P2, P3):
    """Glue the blocks into one n x n matrix:

        [ P1  P2 ]     P1: v x v  (vinegar x vinegar)
        [ 0   P3 ]     P2: v x o  (vinegar x oil)
                       P3: o x o  (oil x oil)

    The bottom-left block is 0 because the matrix is upper triangular:
    the product "oil * vinegar" is already counted once, in P2.
    """
    o = len(P3)
    top = [r1 + r2 for r1, r2 in zip(P1, P2)]
    bottom = [[0] * len(P1) + r3 for r3 in P3]
    assert len(top) + len(bottom) == len(P1) + o
    return top + bottom


def keygen(F, v, o, rng=None):
    """Generate a UOV key pair over field F.

    rng: a random generator with .randrange(). Use random.Random(seed) in tests
         (reproducible); leave None for real keys -> secrets.SystemRandom()
         (cryptographically secure, the normal 'random' module is predictable).

    Returns (sk, pk):
        sk = O              (v x o matrix)
        pk = [P_1, ..., P_m] (m = o matrices, each n x n upper triangular)
    """
    if rng is None:
        rng = secrets.SystemRandom()

    m = o                                   # as many equations as oil variables
    O = random_matrix(F, v, o, rng)         # the secret

    pk = []
    for _ in range(m):
        P1 = random_upper(F, v, rng)        # random: vinegar x vinegar
        P2 = random_matrix(F, v, o, rng)    # random: vinegar x oil
        P3 = make_P3(F, O, P1, P2)          # NOT random: forced by O
        pk.append(assemble(P1, P2, P3))
    return O, pk


def oil_vector(F, O, y):
    """The point (O*y, y) of the secret oil subspace (length n = v + o)."""
    return mat_vec(F, O, y) + list(y)
