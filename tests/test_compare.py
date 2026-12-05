import csv
import pytest
from compare import merge, markdown_table, main

OURS = [{"set": "Tiny", "pk_bytes": "513", "sk_bytes": "36", "sig_bytes": "9",
         "keygen_median_ms": "8.7", "sign_median_ms": "5.9", "verify_median_ms": "0.7"}]
THEIRS = [{"set": "MAYO-1", "family": "MAYO", "nist_level": "1", "pk_bytes": "1420",
           "sk_bytes": "24", "sig_bytes": "454", "keygen_median_ms": "0.1",
           "sign_median_ms": "0.3", "verify_median_ms": "0.1"},
          {"set": "OV-Is", "family": "UOV", "nist_level": "1", "pk_bytes": "412160",
           "sk_bytes": "348704", "sig_bytes": "96", "keygen_median_ms": "20",
           "sign_median_ms": "0.1", "verify_median_ms": "0.05"}]


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def test_merge_labels_sources():
    rows = merge(OURS, THEIRS)
    assert rows[0]["set"] == "ours-Tiny" and rows[0]["family"] == "UOV"
    assert rows[1]["source"] == "liboqs (C)"
    assert "| ours-Tiny |" in markdown_table(rows)


def test_main_writes_table_and_plot(tmp_path):
    write(tmp_path / "benchmark_summary.csv", OURS)
    write(tmp_path / "oqs_summary.csv", THEIRS)
    main(str(tmp_path))
    assert (tmp_path / "size_vs_time.png").stat().st_size > 0
    assert "OV-Is" in (tmp_path / "comparison.md").read_text()


def test_oqs_benchmark_if_available():
    """Runs only where liboqs-python is installed (skipped otherwise)."""
    oqs = pytest.importorskip("oqs")
    from oqs_benchmark import multivariate_algorithms, benchmark_algorithm
    algs = multivariate_algorithms()
    assert algs, "no UOV/MAYO algorithm enabled in liboqs"
    name = next((a for a in algs if a.startswith("MAYO")), algs[0])
    sizes, results = benchmark_algorithm(name, repeats=2, keygen_repeats=1, warmup=0)
    assert sizes["sig_bytes"] > 0 and len(results["sign"]) == 2
