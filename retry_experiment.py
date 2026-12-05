"""
Step 7 experiment: how often does signing need a retry?

For each parameter set, sign many messages and count the attempts whose linear
system was singular. Compare the measured rate with the theory
(params.singular_probability), which assumes M behaves like a random matrix.

Usage:   python retry_experiment.py [signatures_per_set]     (default 2000)
Output:  table on screen + results/retry_rate.csv
"""

import csv
import math
import os
import random
import sys

from params import PARAMS, get_params, singular_probability
from keygen import keygen
from sign import sign


def measure_retry_rate(name, n_signatures, seed=0):
    """Sign n_signatures messages; return (attempts, failed_attempts)."""
    F, v, o, m, n = get_params(name)
    rng = random.Random(seed)              # reproducible experiment
    sk, pk = keygen(F, v, o, rng)
    failed = 0
    for i in range(n_signatures):
        _, retries = sign(F, sk, pk, f"msg {i}", rng)
        failed += retries                  # each retry = one singular system
    attempts = n_signatures + failed       # every signature ends with 1 success
    return attempts, failed


def main(n_signatures=2000):
    os.makedirs("results", exist_ok=True)
    rows = []
    print(f"{'set':<7} {'q':>3} {'v':>3} {'o':>3} {'attempts':>9} {'failed':>7} "
          f"{'measured':>9} {'theory':>8}  95% interval")
    for name in PARAMS:
        F, v, o, m, n = get_params(name)
        attempts, failed = measure_retry_rate(name, n_signatures)
        rate = failed / attempts
        theory = singular_probability(F.q, o)
        # 95% confidence interval of a measured proportion: rate +- 1.96 * std error.
        # If the theory falls inside it, measurement and theory agree.
        half = 1.96 * math.sqrt(rate * (1 - rate) / attempts)
        print(f"{name:<7} {F.q:>3} {v:>3} {o:>3} {attempts:>9} {failed:>7} "
              f"{rate:>9.2%} {theory:>8.2%}  [{rate - half:.2%}, {rate + half:.2%}]")
        rows.append({"set": name, "q": F.q, "v": v, "o": o,
                     "signatures": n_signatures, "attempts": attempts,
                     "failed": failed, "measured_rate": round(rate, 5),
                     "theory": round(theory, 5),
                     "ci95_low": round(rate - half, 5),
                     "ci95_high": round(rate + half, 5)})

    with open("results/retry_rate.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print("saved results/retry_rate.csv")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2000)
