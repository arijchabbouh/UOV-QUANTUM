"""
Step 8: benchmark of our UOV: key/signature sizes and keygen/sign/verify times.

Usage:   python benchmark.py [repeats]      (default 200 sign/verify, 20 keygen)
Output:  results/benchmark_raw.csv      one line per measured run (raw data)
         results/benchmark_summary.csv  sizes + mean/median/stdev per operation

Method:
  - warm-up runs first, NOT recorded (imports, caches: first runs are slower)
  - many repetitions, timed with time.perf_counter() (most precise clock)
  - report mean AND median: the median ignores rare slow runs (OS interrupts)
  - secure randomness (secrets), as in real use
"""

import csv
import math
import os
import statistics
import sys
import time

from params import PARAMS, get_params
from keygen import keygen
from sign import sign
from verify import verify


# ---------------------------------------------------------------- sizes

def sizes_in_elements(v, o):
    """Number of field elements in sk, pk and a signature."""
    m, n = o, v + o
    return {
        "sk": v * o,                     # the matrix O
        "pk": m * n * (n + 1) // 2,      # m upper-triangular n x n matrices
        "sig": n,                        # one vector of length n
    }


def elements_to_bytes(count, q):
    """Ideal size in bytes: each element needs log2(q) bits (4 for GF16).

    For GF31, log2(31) ~ 4.95 bits: this assumes perfect packing; a simple
    implementation storing 5 bits per element would be slightly bigger.
    """
    return math.ceil(count * math.log2(q) / 8)


# ---------------------------------------------------------------- timing

def time_runs(func, repeats, warmup):
    """Call func() warmup times (ignored), then repeats times; return seconds list."""
    for _ in range(warmup):
        func()
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        func()
        samples.append(time.perf_counter() - start)
    return samples


def summarize(samples):
    return {"mean_ms": statistics.mean(samples) * 1000,
            "median_ms": statistics.median(samples) * 1000,
            "stdev_ms": (statistics.stdev(samples) * 1000) if len(samples) > 1 else 0.0}


def benchmark_set(name, repeats, keygen_repeats, warmup=3):
    """Time keygen, sign, verify for one parameter set. Returns {op: samples}."""
    F, v, o, m, n = get_params(name)

    keygen_samples = time_runs(lambda: keygen(F, v, o), keygen_repeats, warmup)

    sk, pk = keygen(F, v, o)
    counter = {"i": 0}
    signed = []                          # keep (msg, sig) pairs to verify later

    def one_sign():
        msg = f"benchmark message {counter['i']}"   # a new message each run
        counter["i"] += 1
        s, _ = sign(F, sk, pk, msg)
        signed.append((msg, s))

    sign_samples = time_runs(one_sign, repeats, warmup)

    # verify the signatures we just produced (all valid -> realistic full check)
    it = iter(signed * 2)                # enough pairs for warm-up + repeats

    def one_verify():
        msg, s = next(it)
        assert verify(F, pk, msg, s)

    verify_samples = time_runs(one_verify, repeats, warmup)

    return {"keygen": keygen_samples, "sign": sign_samples, "verify": verify_samples}


# ---------------------------------------------------------------- main

def run(names, repeats, keygen_repeats, out_dir="results"):
    os.makedirs(out_dir, exist_ok=True)
    raw_rows, summary_rows = [], []

    for name in names:
        F, v, o, m, n = get_params(name)
        el = sizes_in_elements(v, o)
        print(f"benchmarking {name} (q={F.q}, v={v}, o={o}) ...", flush=True)
        results = benchmark_set(name, repeats, keygen_repeats)

        row = {"set": name, "q": F.q, "v": v, "o": o, "m": m, "n": n}
        for key in ("sk", "pk", "sig"):
            row[f"{key}_elements"] = el[key]
            row[f"{key}_bytes"] = elements_to_bytes(el[key], F.q)
        for op, samples in results.items():
            for run_index, sec in enumerate(samples):
                raw_rows.append({"set": name, "op": op, "run": run_index,
                                 "seconds": f"{sec:.9f}"})
            for stat, value in summarize(samples).items():
                row[f"{op}_{stat}"] = round(value, 4)
        summary_rows.append(row)

    with open(os.path.join(out_dir, "benchmark_raw.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["set", "op", "run", "seconds"])
        w.writeheader()
        w.writerows(raw_rows)
    with open(os.path.join(out_dir, "benchmark_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        w.writeheader()
        w.writerows(summary_rows)
    return summary_rows


def print_table(rows):
    print(f"\n{'set':<7} {'sk B':>6} {'pk B':>7} {'sig B':>6} | "
          f"{'keygen ms':>10} {'sign ms':>9} {'verify ms':>10}   (median)")
    for r in rows:
        print(f"{r['set']:<7} {r['sk_bytes']:>6} {r['pk_bytes']:>7} {r['sig_bytes']:>6} | "
              f"{r['keygen_median_ms']:>10.2f} {r['sign_median_ms']:>9.2f} "
              f"{r['verify_median_ms']:>10.2f}")


if __name__ == "__main__":
    repeats = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    rows = run(list(PARAMS), repeats, keygen_repeats=max(5, repeats // 10))
    print_table(rows)
    print("\nsaved results/benchmark_raw.csv and results/benchmark_summary.csv")
