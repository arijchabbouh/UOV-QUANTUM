"""
Step 7: parameter sets.

TOY parameters, chosen to be fast in Python and easy to measure.
They are NOT secure (real UOV uses e.g. q=16, v=112, o=44).

In every set v = 2*o: more vinegar than oil ("Unbalanced"). With v = o
("balanced" Oil and Vinegar) the scheme is broken (Kipnis-Shamir attack).
"""

from field import GF16, GF31

PARAMS = {
    "Tiny":   {"q": 16, "v": 12, "o": 6},
    "Medium": {"q": 16, "v": 16, "o": 8},
    "Large":  {"q": 16, "v": 20, "o": 10},
    "Prime":  {"q": 31, "v": 16, "o": 8},
}

_FIELDS = {16: GF16(), 31: GF31()}     # build the tables once, reuse everywhere


def get_field(q):
    return _FIELDS[q]


def get_params(name):
    """Return (F, v, o, m, n) for a named parameter set. m = o, n = v + o."""
    p = PARAMS[name]
    v, o = p["v"], p["o"]
    return get_field(p["q"]), v, o, o, v + o


def singular_probability(q, o):
    """Probability that a uniformly random o x o matrix over GF(q) is singular.

    Build the matrix row by row: row i (i = 1..o) must avoid the q^(i-1) vectors
    spanned by the previous rows, out of q^o possible rows. So
        P(invertible) = (1 - 1/q^o)(1 - 1/q^(o-1)) ... (1 - 1/q)
    and P(singular) = 1 - P(invertible) ~ 1/q + 1/q^2  (the 1/q term dominates).
    """
    p_inv = 1.0
    for i in range(1, o + 1):
        p_inv *= 1 - q ** (-i)
    return 1 - p_inv
