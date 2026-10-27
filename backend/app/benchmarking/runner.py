"""Benchmark runner orchestrating warmups, repetitions, and memory profiling."""
import gc
import time
import tracemalloc
from typing import Any, Callable, Dict, List, Optional
from backend.app.benchmarking.metrics import (
    BenchmarkMeasurement,
    BenchmarkSummary,
    compute_statistics,
)


class BenchmarkRunner:
    """Accurate, reproducible benchmark runner for algorithm candidates."""

    def __init__(self, warmup_runs: int = 3, timed_runs: int = 10):
        self.warmup_runs = warmup_runs
        self.timed_runs = timed_runs

    def benchmark_callable(
        self,
        name: str,
        fn: Callable[..., Any],
        input_args_generator: Callable[[], tuple],
        input_size: int,
    ) -> BenchmarkSummary:
        """Run warmups and benchmark iterations on fn with freshly generated inputs."""
        # 1. Warm-up
        for _ in range(self.warmup_runs):
            args = input_args_generator()
            fn(*args)

        durations_ms: List[float] = []
        memories_kb: List[float] = []
        measurements: List[BenchmarkMeasurement] = []

        # 2. Timed Repetitions
        for i in range(1, self.timed_runs + 1):
            args = input_args_generator()

            gc.collect()
            gc.disable()
            tracemalloc.start()

            t0 = time.perf_counter_ns()
            fn(*args)
            t1 = time.perf_counter_ns()

            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            gc.enable()

            duration_ms = (t1 - t0) / 1_000_000.0
            peak_kb = peak / 1024.0

            durations_ms.append(duration_ms)
            memories_kb.append(peak_kb)
            measurements.append(
                BenchmarkMeasurement(
                    iteration=i,
                    duration_ms=duration_ms,
                    peak_memory_kb=peak_kb,
                )
            )

        stats = compute_statistics(durations_ms, memories_kb)

        return BenchmarkSummary(
            algorithm_name=name,
            input_size=input_size,
            iterations=self.timed_runs,
            warmup_iterations=self.warmup_runs,
            mean_duration_ms=round(stats["mean"], 4),
            median_duration_ms=round(stats["median"], 4),
            p95_duration_ms=round(stats["p95"], 4),
            p99_duration_ms=round(stats["p99"], 4),
            min_duration_ms=round(stats["min"], 4),
            max_duration_ms=round(stats["max"], 4),
            std_dev_ms=round(stats["std_dev"], 4),
            peak_memory_kb=round(stats["peak_memory_kb"], 2),
            measurements=measurements,
        )

    def run_scaling_benchmark(
        self,
        name: str,
        fn: Callable[..., Any],
        suite_generator: Callable[[int], tuple],
        sizes: List[int],
    ) -> List[BenchmarkSummary]:
        """Benchmark function across multiple input sizes to study scalability."""
        results: List[BenchmarkSummary] = []
        for n in sizes:
            summary = self.benchmark_callable(
                name=name,
                fn=fn,
                input_args_generator=lambda size=n: suite_generator(size),
                input_size=n,
            )
            results.append(summary)
        return results
