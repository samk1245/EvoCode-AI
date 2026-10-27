"""Benchmark measurement models and statistical aggregations."""
from dataclasses import dataclass, field
import math
from typing import List, Optional


@dataclass
class BenchmarkMeasurement:
    iteration: int
    duration_ms: float
    peak_memory_kb: float


@dataclass
class BenchmarkSummary:
    algorithm_name: str
    input_size: int
    iterations: int
    warmup_iterations: int
    mean_duration_ms: float
    median_duration_ms: float
    p95_duration_ms: float
    p99_duration_ms: float
    min_duration_ms: float
    max_duration_ms: float
    std_dev_ms: float
    peak_memory_kb: float
    measurements: List[BenchmarkMeasurement] = field(default_factory=list)
    speedup_vs_baseline: Optional[float] = None


def compute_statistics(durations: List[float], peak_memories: List[float]) -> dict:
    """Compute standard statistical summaries from raw measurements."""
    if not durations:
        return {
            "mean": 0.0,
            "median": 0.0,
            "p95": 0.0,
            "p99": 0.0,
            "min": 0.0,
            "max": 0.0,
            "std_dev": 0.0,
            "peak_memory_kb": 0.0,
        }

    sorted_d = sorted(durations)
    n = len(sorted_d)
    mean_val = sum(sorted_d) / n

    # Median
    if n % 2 == 1:
        median_val = sorted_d[n // 2]
    else:
        median_val = (sorted_d[n // 2 - 1] + sorted_d[n // 2]) / 2.0

    # Percentiles
    def get_percentile(p: float) -> float:
        idx = int(math.ceil(p * n)) - 1
        return sorted_d[max(0, min(idx, n - 1))]

    p95_val = get_percentile(0.95)
    p99_val = get_percentile(0.99)

    variance = sum((x - mean_val) ** 2 for x in sorted_d) / n if n > 1 else 0.0
    std_dev = math.sqrt(variance)

    max_mem = max(peak_memories) if peak_memories else 0.0

    return {
        "mean": mean_val,
        "median": median_val,
        "p95": p95_val,
        "p99": p99_val,
        "min": sorted_d[0],
        "max": sorted_d[-1],
        "std_dev": std_dev,
        "peak_memory_kb": max_mem,
    }
