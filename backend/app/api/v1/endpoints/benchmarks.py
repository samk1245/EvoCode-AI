"""Endpoints for on-demand scaling benchmarks and complexity fitting."""
import random
from typing import List
from fastapi import APIRouter, HTTPException
from backend.app.benchmarking.complexity import fit_complexity
from backend.app.benchmarking.runner import BenchmarkRunner
from backend.app.sandbox.executor import SandboxedExecutor
from backend.app.schemas.run import BenchmarkRequest, BenchmarkScalingResponse, ComplexityFitResponse

router = APIRouter()


@router.post("/benchmarks/scaling", response_model=BenchmarkScalingResponse)
def run_scaling_benchmark(req: BenchmarkRequest):
    """Benchmark a function across multiple input sizes and compute empirical complexity."""
    sandbox = SandboxedExecutor()
    try:
        fn = sandbox.compile_and_load(req.source_code, req.entrypoint)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Code failed validation or compilation: {str(e)}")

    runner = BenchmarkRunner(warmup_runs=2, timed_runs=5)
    rng = random.Random(42)

    family = req.algorithm_family.lower()
    if "sort" in family:
        def gen(size: int):
            return ([rng.randint(-10000, 10000) for _ in range(size)],)
    elif "graph" in family:
        def gen(size: int):
            g = {i: [] for i in range(size)}
            for i in range(size):
                for _ in range(min(4, size)):
                    v = rng.randint(0, size - 1)
                    if v != i:
                        g[i].append((v, round(rng.uniform(1.0, 20.0), 2)))
            return (g, 0)
    else:
        from algorithms.python.scheduling import Interval
        def gen(size: int):
            invs = []
            for i in range(size):
                s = rng.uniform(0, 1000)
                invs.append(Interval(str(i), round(s, 2), round(s + rng.uniform(1, 50), 2)))
            return (invs,)

    data_points = []
    sizes = sorted(req.sizes)
    times = []

    for n in sizes:
        summary = runner.benchmark_callable(
            name=f"scale_{n}",
            fn=fn,
            input_args_generator=lambda s=n: gen(s),
            input_size=n,
        )
        times.append(summary.median_duration_ms)
        data_points.append({
            "size": n,
            "median_ms": summary.median_duration_ms,
            "mean_ms": summary.mean_duration_ms,
            "p95_ms": summary.p95_duration_ms,
            "p99_ms": summary.p99_duration_ms,
            "peak_memory_kb": summary.peak_memory_kb,
        })

    complexity_res = fit_complexity(sizes, times)

    return BenchmarkScalingResponse(
        algorithm_family=req.algorithm_family,
        entrypoint=req.entrypoint,
        data_points=data_points,
        complexity=ComplexityFitResponse(
            best_fit=complexity_res["best_fit"],
            r_squared=complexity_res["r_squared"],
            models=complexity_res["models"],
        ),
    )
