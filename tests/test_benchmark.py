import csv
import pytest
from benchmark import sizes_in_elements, elements_to_bytes, time_runs, summarize, run


def test_sizes_tiny():
    # Tiny: v=12, o=6 -> n=18, m=6
    el = sizes_in_elements(12, 6)
    assert el == {"sk": 72, "pk": 6 * 18 * 19 // 2, "sig": 18}
    assert el["pk"] == 1026
    # GF16: 4 bits per element -> half a byte
    assert elements_to_bytes(72, 16) == 36
    assert elements_to_bytes(1026, 16) == 513
    assert elements_to_bytes(18, 16) == 9


def test_gf31_bytes_use_log2_31_bits():
    # 8 elements * 4.954 bits = 39.6 bits -> 5 bytes (rounded up)
    assert elements_to_bytes(8, 31) == 5


def test_time_runs_and_summarize():
    calls = []
    samples = time_runs(lambda: calls.append(1), repeats=10, warmup=3)
    assert len(samples) == 10 and len(calls) == 13     # warm-up runs are not recorded
    assert all(s >= 0 for s in samples)
    s = summarize([0.001, 0.002, 0.009])
    assert s["median_ms"] == pytest.approx(2.0)
    assert s["mean_ms"] == pytest.approx(4.0)


def test_run_writes_csv(tmp_path):
    rows = run(["Tiny"], repeats=3, keygen_repeats=2, out_dir=tmp_path)
    assert rows[0]["pk_bytes"] == 513
    with open(tmp_path / "benchmark_raw.csv") as f:
        raw = list(csv.DictReader(f))
    assert len(raw) == 2 + 3 + 3                       # keygen + sign + verify runs
    assert (tmp_path / "benchmark_summary.csv").exists()
