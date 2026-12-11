"""Endpoints for on-demand scaling benchmarks and complexity fitting in an isolated subprocess."""
import json
import os
import subprocess
import sys
from fastapi import APIRouter, HTTPException

from backend.app.benchmarking.complexity import fit_complexity
from backend.app.core.config import settings
from backend.app.sandbox.security import ASTSecurityValidator, SecurityViolationError
from backend.app.schemas.run import BenchmarkRequest, BenchmarkScalingResponse, ComplexityFitResponse

router = APIRouter()

_BENCHMARK_WORKER = r'''
import builtins
import bisect
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
import gc
import heapq
import json
import math
import random
import sys
import time
import tracemalloc

@dataclass
class Interval:
    id: str
    start: float
    end: float
    weight: float = 1.0

SAFE_BUILTINS = {
    "abs": builtins.abs, "all": builtins.all, "any": builtins.any,
    "bool": builtins.bool, "dict": builtins.dict, "divmod": builtins.divmod,
    "enumerate": builtins.enumerate, "filter": builtins.filter, "float": builtins.float,
    "int": builtins.int, "isinstance": builtins.isinstance, "len": builtins.len,
    "list": builtins.list, "map": builtins.map, "max": builtins.max, "min": builtins.min,
    "next": builtins.next, "pow": builtins.pow, "print": lambda *a, **kw: None,
    "range": builtins.range, "reversed": builtins.reversed, "round": builtins.round,
    "set": builtins.set, "slice": builtins.slice, "sorted": builtins.sorted,
    "str": builtins.str, "sum": builtins.sum, "tuple": builtins.tuple, "zip": builtins.zip,
    "True": True, "False": False, "None": None,
    "ValueError": ValueError, "TypeError": TypeError, "IndexError": IndexError, "KeyError": KeyError,
}

def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    allowed = {
        "math": math, "heapq": heapq, "bisect": bisect,
        "collections": __import__("collections"),
        "itertools": __import__("itertools"),
        "functools": __import__("functools"),
        "typing": __import__("typing"),
    }
    root = name.split(".")[0]
    if root in allowed:
        return allowed[root]
    raise ImportError(f"Module '{name}' is blocked inside benchmark sandbox.")

SAFE_BUILTINS["__import__"] = safe_import

def compute_stats(durations, memories):
    s = sorted(durations)
    n = len(s)
    med = s[n // 2] if n % 2 == 1 else (s[n // 2 - 1] + s[n // 2]) / 2.0
    def pct(p):
        idx = max(0, min(int(math.ceil(p * n)) - 1, n - 1))
        return s[idx]
    return {
        "median_ms": round(med, 4),
        "mean_ms": round(sum(s) / n, 4),
        "p95_ms": round(pct(0.95), 4),
        "p99_ms": round(pct(0.99), 4),
        "peak_memory_kb": round(max(memories) if memories else 0.0, 2),
    }

def main():
    payload = json.loads(sys.stdin.read())
    code = payload["source_code"]
    entrypoint = payload["entrypoint"]
    family = payload["family"].lower()
    sizes = payload["sizes"]

    env_globals = {
        "__builtins__": SAFE_BUILTINS,
        "math": math, "heapq": heapq, "bisect": bisect,
        "deque": deque, "Counter": Counter, "defaultdict": defaultdict,
    }
    env_locals = {}
    exec(compile(code, "<benchmark_candidate>", "exec"), env_globals, env_locals)
    fn = env_locals.get(entrypoint) or env_globals.get(entrypoint)
    if not callable(fn):
        raise ValueError(f"Entrypoint '{entrypoint}' not found or not callable.")

    rng = random.Random(42)
    def gen(size):
        if "sort" in family:
            return ([rng.randint(-10000, 10000) for _ in range(size)],)
        elif "graph" in family:
            g = {i: [] for i in range(size)}
            for i in range(size):
                for _ in range(min(4, size)):
                    v = rng.randint(0, size - 1)
                    if v != i:
                        g[i].append((v, round(rng.uniform(1.0, 20.0), 2)))
            return (g, 0)
        else:
            invs = []
            for i in range(size):
                s = rng.uniform(0, 1000)
                invs.append(Interval(str(i), round(s, 2), round(s + rng.uniform(1, 50), 2)))
            return (invs,)

    points = []
    for n in sizes:
        for _ in range(2):
            fn(*gen(n))
        durs, mems = [], []
        for _ in range(5):
            args = gen(n)
            gc.collect()
            gc.disable()
            tracemalloc.start()
            t0 = time.perf_counter_ns()
            fn(*args)
            t1 = time.perf_counter_ns()
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            gc.enable()
            durs.append((t1 - t0) / 1_000_000.0)
            mems.append(peak / 1024.0)
        st = compute_stats(durs, mems)
        points.append({"size": n, **st})

    sys.stdout.write(json.dumps({"ok": True, "data_points": points}))

if __name__ == "__main__":
    main()
'''


@router.post("/benchmarks/scaling", response_model=BenchmarkScalingResponse)
def run_scaling_benchmark(req: BenchmarkRequest):
    """Benchmark a function across multiple input sizes inside an isolated subprocess and compute empirical complexity."""
    sizes = sorted(set(req.sizes))
    if len(sizes) < 3 or any(n < 1 or n > 20000 for n in sizes):
        raise HTTPException(
            status_code=400,
            detail="Provide at least 3 distinct input sizes between 1 and 20,000.",
        )

    validator = ASTSecurityValidator()
    try:
        validator.validate_code(req.source_code)
    except SecurityViolationError as exc:
        raise HTTPException(status_code=400, detail=f"Code failed security validation: {str(exc)}") from exc

    clean_env = {
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    if os.name == "nt" and "SYSTEMROOT" in os.environ:
        clean_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]

    payload = json.dumps({
        "source_code": req.source_code,
        "entrypoint": req.entrypoint,
        "family": req.algorithm_family,
        "sizes": sizes,
    })

    timeout_sec = max(settings.SANDBOX_TIMEOUT_SECONDS * 2.5, 10.0)
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _BENCHMARK_WORKER],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            env=clean_env,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=408,
            detail=f"Benchmark timed out after {timeout_sec:.1f}s (possible infinite loop or excessive complexity).",
        ) from exc

    if proc.returncode != 0 or not proc.stdout.strip():
        err_msg = (proc.stderr or "Benchmark subprocess failed").strip().splitlines()[-1]
        raise HTTPException(status_code=400, detail=f"Benchmark failed: {err_msg[:300]}")

    try:
        res = json.loads(proc.stdout)
        data_points = res["data_points"]
    except (json.JSONDecodeError, KeyError) as exc:
        raise HTTPException(status_code=500, detail="Malformed benchmark worker response.") from exc

    times = [pt["median_ms"] for pt in data_points]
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
