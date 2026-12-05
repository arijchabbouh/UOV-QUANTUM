"""
Step 9b: comparison tables + plot (our toy UOV vs liboqs UOV/MAYO).

Reads   results/benchmark_summary.csv   (python benchmark.py)
        results/oqs_summary.csv         (python oqs_benchmark.py)
Writes  results/comparison.csv          one merged table
        results/comparison.md           tables ready to paste in the report
        results/size_vs_time.png        public key size vs signing time
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")                    # draw to a file, no window needed
import matplotlib.pyplot as plt

COLUMNS = ["set", "source", "family", "nist_level", "pk_bytes", "sk_bytes",
           "sig_bytes", "keygen_median_ms", "sign_median_ms", "verify_median_ms"]


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def merge(ours, theirs):
    """One list of rows with the same columns for both sources."""
    rows = []
    for r in ours:
        rows.append({**{c: r.get(c, "") for c in COLUMNS},
                     "set": f"ours-{r['set']}", "source": "ours (Python, toy)",
                     "family": "UOV", "nist_level": "none (toy)"})
    for r in theirs:
        rows.append({**{c: r.get(c, "") for c in COLUMNS}, "source": "liboqs (C)"})
    return rows


def markdown_table(rows):
    head = ("| scheme | source | NIST level | pk (B) | sk (B) | sig (B) "
            "| keygen (ms) | sign (ms) | verify (ms) |")
    lines = [head, "|" + "---|" * 9]
    for r in rows:
        lines.append(
            f"| {r['set']} | {r['source']} | {r['nist_level']} | {int(r['pk_bytes']):,} "
            f"| {int(r['sk_bytes']):,} | {int(r['sig_bytes']):,} "
            f"| {float(r['keygen_median_ms']):.3f} | {float(r['sign_median_ms']):.3f} "
            f"| {float(r['verify_median_ms']):.3f} |")
    return "\n".join(lines)


def plot(rows, path):
    """Log-log scatter: x = public key size, y = signing time.
    Log scales because values span several orders of magnitude."""
    styles = {"ours (Python, toy)": ("o", "tab:red"),
              ("liboqs (C)", "UOV"): ("s", "tab:blue"),
              ("liboqs (C)", "MAYO"): ("^", "tab:green")}
    fig, ax = plt.subplots(figsize=(9, 6))
    groups = {}
    for r in rows:
        key = r["source"] if r["source"].startswith("ours") else (r["source"], r["family"])
        groups.setdefault(key, []).append(r)
    for key, group in groups.items():
        marker, color = styles[key]
        label = key if isinstance(key, str) else f"{key[1]} - {key[0]}"
        xs = [int(r["pk_bytes"]) for r in group]
        ys = [float(r["sign_median_ms"]) for r in group]
        ax.scatter(xs, ys, marker=marker, color=color, s=60, label=label)
        for r, x, y in zip(group, xs, ys):
            ax.annotate(r["set"], (x, y), fontsize=7, xytext=(4, 4),
                        textcoords="offset points")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("public key size (bytes, log scale)")
    ax.set_ylabel("signing time, median (ms, log scale)")
    ax.set_title("Multivariate signatures: public key size vs signing time")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(results_dir="results"):
    ours = load(os.path.join(results_dir, "benchmark_summary.csv"))
    theirs = load(os.path.join(results_dir, "oqs_summary.csv"))
    rows = merge(ours, theirs)

    with open(os.path.join(results_dir, "comparison.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    table = markdown_table(rows)
    with open(os.path.join(results_dir, "comparison.md"), "w") as f:
        f.write(table + "\n")
    plot(rows, os.path.join(results_dir, "size_vs_time.png"))
    print(table)
    print(f"\nsaved {results_dir}/comparison.csv, comparison.md, size_vs_time.png")


if __name__ == "__main__":
    main()
