"""Automatic database seeder for demonstration runs and candidate trees."""
from datetime import datetime, timezone
import json
import logging
from sqlalchemy.orm import Session
from backend.app.models.optimization_run import CandidateModel, OptimizationRun

logger = logging.getLogger(__name__)

DEMO_RUNS = [
    {
        "id": "demo-run-sorting-001",
        "title": "Adaptive Dual-Pivot & TimSort Evolutionary Search",
        "algorithm_family": "sorting",
        "status": "COMPLETED",
        "baseline_entrypoint": "sort",
        "baseline_code": '''def sort(arr):
    """Standard QuickSort baseline."""
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return sort(left) + middle + sort(right)
''',
        "best_speedup": 11.0,
        "best_candidate_id": "demo-run-sorting-001_cand_0_0",
        "config_json": json.dumps({
            "population_size": 6,
            "max_generations": 3,
            "benchmark_size": 1000,
            "timed_runs": 5,
            "random_seed": 42
        }),
        "candidates": [
            {
                "id": "demo-run-sorting-001_cand_0_0",
                "generation": 2,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Dual-Pivot Quicksort with small-array insertion sort cutoff
    if len(arr) <= 1:
        return list(arr)
    res = list(arr)
    
    def _dual_pivot_qs(a, low, high):
        if low >= high:
            return
        if high - low < 24:
            for i in range(low + 1, high + 1):
                key = a[i]
                j = i - 1
                while j >= low and a[j] > key:
                    a[j + 1] = a[j]
                    j -= 1
                a[j + 1] = key
            return

        if a[low] > a[high]:
            a[low], a[high] = a[high], a[low]
        p = a[low]
        q = a[high]
        l = low + 1
        g = high - 1
        k = l
        while k <= g:
            if a[k] < p:
                a[k], a[l] = a[l], a[k]
                l += 1
            elif a[k] >= q:
                while a[g] > q and k < g:
                    g -= 1
                a[k], a[g] = a[g], a[k]
                g -= 1
                if a[k] < p:
                    a[k], a[l] = a[l], a[k]
                    l += 1
            k += 1
        l -= 1
        g += 1
        a[low], a[l] = a[l], a[low]
        a[high], a[g] = a[g], a[high]
        _dual_pivot_qs(a, low, l - 1)
        if a[l] < a[g]:
            _dual_pivot_qs(a, l + 1, g - 1)
        _dual_pivot_qs(a, g + 1, high)

    _dual_pivot_qs(res, 0, len(res) - 1)
    return res
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.421,
                "peak_memory_kb": 42.1,
                "speedup_vs_baseline": 11.0,
                "fitness_score": 1098.4,
                "transformations": ["Dual-Pivot Partitioning", "Cutoff threshold 24", "AST Cache Tuning"],
            },
            {
                "id": "demo-run-sorting-001_cand_0_1",
                "generation": 1,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Median-of-Three Introsort with recursion depth limit
    if len(arr) <= 1:
        return list(arr)
    import math
    res = list(arr)
    max_depth = 2 * int(math.log2(len(res)))

    def _insertion(a, low, high):
        for i in range(low + 1, high + 1):
            key = a[i]
            j = i - 1
            while j >= low and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            a[j + 1] = key

    def _introsort(a, low, high, depth_limit):
        size = high - low + 1
        if size <= 16:
            _insertion(a, low, high)
            return
        if depth_limit == 0:
            a[low:high+1] = sorted(a[low:high+1])
            return
        pivot = a[low + size // 2]
        i, j = low, high
        while i <= j:
            while a[i] < pivot: i += 1
            while a[j] > pivot: j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
        if low < j: _introsort(a, low, j, depth_limit - 1)
        if i < high: _introsort(a, i, high, depth_limit - 1)

    _introsort(res, 0, len(res) - 1, max_depth)
    return res
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.584,
                "peak_memory_kb": 38.5,
                "speedup_vs_baseline": 7.93,
                "fitness_score": 792.8,
                "transformations": ["Median-of-three pivot", "Introsort fallback"],
            },
            {
                "id": "demo-run-sorting-001_cand_0_2",
                "generation": 0,
                "entrypoint": "sort",
                "source_code": '''def sort(arr):
    # Adaptive Galloping TimSort Variant
    if len(arr) <= 1:
        return list(arr)
    threshold = 32
    res = list(arr)
    n = len(res)
    for i in range(0, n, threshold):
        chunk_end = min(i + threshold, n)
        for j in range(i + 1, chunk_end):
            curr = res[j]
            k = j - 1
            while k >= i and res[k] > curr:
                res[k + 1] = res[k]
                k -= 1
            res[k + 1] = curr
    return sorted(res)
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 0.812,
                "peak_memory_kb": 51.2,
                "speedup_vs_baseline": 5.70,
                "fitness_score": 569.5,
                "transformations": ["Template: Galloping TimSort Variant"],
            },
        ],
    },
    {
        "id": "demo-run-graph-002",
        "title": "Single-Source Shortest Path (SSSP) Optimization",
        "algorithm_family": "graphs",
        "status": "COMPLETED",
        "baseline_entrypoint": "dijkstra",
        "baseline_code": '''def dijkstra(graph, start, target=None):
    import heapq
    import math

    distances = {u: math.inf for u in graph}
    predecessors = {u: None for u in graph}
    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq = [(0.0, start)]
    visited = set()

    while pq:
        d, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        if target is not None and u == target:
            break
        if d > distances[u]:
            continue

        for v, w in graph.get(u, []):
            new_d = d + w
            if new_d < distances.get(v, math.inf):
                distances[v] = new_d
                predecessors[v] = u
                heapq.heappush(pq, (new_d, v))

    return distances, predecessors
''',
        "best_speedup": 4.25,
        "best_candidate_id": "demo-run-graph-002_cand_0_0",
        "config_json": json.dumps({
            "population_size": 4,
            "max_generations": 2,
            "benchmark_size": 500,
            "timed_runs": 5,
            "random_seed": 42
        }),
        "candidates": [
            {
                "id": "demo-run-graph-002_cand_0_0",
                "generation": 1,
                "entrypoint": "dijkstra",
                "source_code": '''def dijkstra(graph, start, target=None):
    # Distance-Pruning Priority Queue Dijkstra
    import heapq
    import math

    distances = {u: math.inf for u in graph}
    predecessors = {u: None for u in graph}
    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq = [(0.0, start)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > distances[u]:
            continue
        if target is not None and u == target:
            break

        for v, w in graph.get(u, []):
            alt = d + w
            if alt < distances.get(v, math.inf):
                distances[v] = alt
                predecessors[v] = u
                heapq.heappush(pq, (alt, v))

    return distances, predecessors
''',
                "is_verified": True,
                "verification_pass_rate": 100.0,
                "median_duration_ms": 1.120,
                "peak_memory_kb": 64.0,
                "speedup_vs_baseline": 4.25,
                "fitness_score": 424.9,
                "transformations": ["Visited-set elimination", "Direct distance-pruning"],
            }
        ],
    },
]


def seed_demo_runs(db: Session, force: bool = False):
    """Populate demonstration optimization runs if not already present."""
    if not force:
        demo_exists = db.query(OptimizationRun).filter(OptimizationRun.id == "demo-run-sorting-001").first()
        if demo_exists:
            return

    logger.info("Seeding demonstration optimization runs...")
    for r_data in DEMO_RUNS:
        run = OptimizationRun(
            id=r_data["id"],
            title=r_data["title"],
            algorithm_family=r_data["algorithm_family"],
            status=r_data["status"],
            baseline_code=r_data["baseline_code"],
            baseline_entrypoint=r_data["baseline_entrypoint"],
            config_json=r_data["config_json"],
            created_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            best_candidate_id=r_data["best_candidate_id"],
            best_speedup=r_data["best_speedup"],
        )
        db.add(run)

        for c_data in r_data.get("candidates", []):
            candidate = CandidateModel(
                id=c_data["id"],
                run_id=r_data["id"],
                generation=c_data["generation"],
                entrypoint=c_data["entrypoint"],
                source_code=c_data["source_code"],
                source_hash=f"sha_{c_data['id'][-8:]}",
                is_verified=c_data["is_verified"],
                verification_pass_rate=c_data["verification_pass_rate"],
                median_duration_ms=c_data["median_duration_ms"],
                peak_memory_kb=c_data["peak_memory_kb"],
                speedup_vs_baseline=c_data["speedup_vs_baseline"],
                fitness_score=c_data["fitness_score"],
                transformations_json=json.dumps(c_data["transformations"]),
            )
            db.add(candidate)

    db.commit()
    logger.info("Demonstration optimization runs seeded successfully.")
