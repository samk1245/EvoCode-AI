"""Unit tests for benchmarking runner and complexity fitting."""
from backend.app.benchmarking.complexity import fit_complexity
from backend.app.benchmarking.metrics import compute_statistics
from backend.app.benchmarking.runner import BenchmarkRunner


def test_compute_statistics():
    durations = [10.0, 12.0, 11.0, 15.0, 9.0]
    memories = [100.0, 105.0, 98.0, 110.0, 102.0]
    stats = compute_statistics(durations, memories)
    assert stats["min"] == 9.0
    assert stats["max"] == 15.0
    assert stats["median"] == 11.0
    assert stats["peak_memory_kb"] == 110.0


def test_complexity_fitting():
    # Linear data: y = 2 * x
    sizes = [100, 200, 400, 800, 1600]
    times = [0.2, 0.4, 0.8, 1.6, 3.2]
    fit = fit_complexity(sizes, times)
    assert fit["best_fit"] == "O(N)"
    assert fit["r_squared"] > 0.99


def test_benchmark_runner_callable():
    runner = BenchmarkRunner(warmup_runs=1, timed_runs=3)
    
    def sample_sort(arr):
        return sorted(arr)

    summary = runner.benchmark_callable(
        name="test_sort",
        fn=sample_sort,
        input_args_generator=lambda: ([3, 1, 2],),
        input_size=3,
    )

    assert summary.iterations == 3
    assert summary.mean_duration_ms > 0
    assert len(summary.measurements) == 3
