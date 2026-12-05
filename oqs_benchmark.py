"""
Step 9a: benchmark the multivariate signatures of liboqs (UOV and MAYO).

Same method as benchmark.py (warm-up, repetitions, perf_counter, mean/median)
so the numbers are comparable with our own implementation.

Requires liboqs-python (see README). Usage:
    python oqs_benchmark.py [repeats]          (default 100)
Output:
    results/oqs_raw.csv      one line per measured run
    results/oqs_summary.csv  sizes (bytes) + mean/median/stdev per operation

Note: the timings include the small cost of calling C from Python (ctypes),
which matters only for the fastest operations (well under a millisecond).
"""

import csv
import os
import sys

import oqs

from benchmark import time_runs, summarize

# NIST security level of each family (category 1 ~ AES-128, 3 ~ AES-192, 5 ~ AES-256)
LEVELS = {"OV-Is": 1, "OV-Ip": 1, "OV-III": 3, "OV-V": 5,
          "MAYO-1": 1, "MAYO-2": 1, "MAYO-3": 3, "MAYO-5": 5}


def multivariate_algorithms():
    """All enabled liboqs signatures that belong to the UOV or MAYO families."""
    return [name for name in oqs.get_enabled_sig_mechanisms()
            if name.startswith("OV-") or name.startswith("MAYO-")]


def family(name):
    return "MAYO" if name.startswith("MAYO") else "UOV"


def level(name):
    """'OV-Ip-pkc-skc' -> look up 'OV-Ip'."""
    base = "-".join(name.split("-")[:2])
    return LEVELS.get(base, "")


def benchmark_algorithm(name, repeats, keygen_repeats, warmup=3):
    message = b"benchmark message"
    with oqs.Signature(name) as signer, oqs.Signature(name) as verifier:
        details = signer.details

        keygen_samples = time_runs(signer.generate_keypair, keygen_repeats, warmup)

        public_key = signer.generate_keypair()      # the key used for sign/verify
        signature = signer.sign(message)

        sign_samples = time_runs(lambda: signer.sign(message), repeats, warmup)
        assert verifier.verify(message, signature, public_key)
        verify_samples = time_runs(
            lambda: verifier.verify(message, signature, public_key), repeats, warmup)

    sizes = {"pk_bytes": details["length_public_key"],
             "sk_bytes": details["length_secret_key"],
             "sig_bytes": details["length_signature"]}
    return sizes, {"keygen": keygen_samples, "sign": sign_samples,
                   "verify": verify_samples}


def main(repeats=100):
    os.makedirs("results", exist_ok=True)
    algorithms = multivariate_algorithms()
    print(f"liboqs {oqs.oqs_version()} - multivariate signatures enabled:")
    print("  " + ", ".join(algorithms))

    raw_rows, summary_rows = [], []
    for name in algorithms:
        print(f"benchmarking {name} ...", flush=True)
        # keygen of big UOV keys is slow-ish: fewer repetitions
        sizes, results = benchmark_algorithm(name, repeats, max(5, repeats // 10))
        row = {"set": name, "family": family(name), "nist_level": level(name), **sizes}
        for op, samples in results.items():
            for i, sec in enumerate(samples):
                raw_rows.append({"set": name, "op": op, "run": i, "seconds": f"{sec:.9f}"})
            for stat, value in summarize(samples).items():
                row[f"{op}_{stat}"] = round(value, 4)
        summary_rows.append(row)

    with open("results/oqs_raw.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["set", "op", "run", "seconds"])
        w.writeheader()
        w.writerows(raw_rows)
    with open("results/oqs_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        w.writeheader()
        w.writerows(summary_rows)

    print(f"\n{'algorithm':<16} {'lvl':>3} {'pk B':>9} {'sk B':>9} {'sig B':>6} | "
          f"{'keygen ms':>10} {'sign ms':>8} {'verify ms':>9}  (median)")
    for r in summary_rows:
        print(f"{r['set']:<16} {r['nist_level']:>3} {r['pk_bytes']:>9} {r['sk_bytes']:>9} "
              f"{r['sig_bytes']:>6} | {r['keygen_median_ms']:>10.3f} "
              f"{r['sign_median_ms']:>8.3f} {r['verify_median_ms']:>9.3f}")
    print("\nsaved results/oqs_raw.csv and results/oqs_summary.csv")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
