"""Algorithm catalog endpoints providing pre-configured baselines and specs."""
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

router = APIRouter()

ALGORITHM_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "sorting",
        "name": "Comparison & Hybrid Sorting",
        "family": "sorting",
        "description": "Sorting arbitrary comparable arrays with stability and minimal comparisons.",
        "theoretical_complexity": {
            "time_best": "O(N)",
            "time_average": "O(N log N)",
            "time_worst": "O(N^2)",
            "space": "O(N) / O(1)",
        },
        "default_entrypoint": "sort",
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
    },
    {
        "id": "graphs",
        "name": "Single-Source Shortest Path (SSSP)",
        "family": "graphs",
        "description": "Finding shortest paths in non-negatively weighted graphs using priority queues.",
        "theoretical_complexity": {
            "time_best": "O((V + E) log V)",
            "time_average": "O((V + E) log V)",
            "time_worst": "O(V^2)",
            "space": "O(V)",
        },
        "default_entrypoint": "dijkstra",
        "baseline_code": '''def dijkstra(graph, start, target=None):
    """Dijkstra algorithm baseline with priority queue."""
    import heapq
    import math

    distances = {node: math.inf for node in graph}
    predecessors = {node: None for node in graph}

    if start not in graph:
        return distances, predecessors

    distances[start] = 0.0
    pq = [(0.0, start)]
    visited = set()

    while pq:
        curr_dist, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        if target is not None and u == target:
            break
        if curr_dist > distances[u]:
            continue

        for v, weight in graph.get(u, []):
            new_dist = curr_dist + weight
            if new_dist < distances.get(v, math.inf):
                distances[v] = new_dist
                predecessors[v] = u
                heapq.heappush(pq, (new_dist, v))

    return distances, predecessors
''',
    },
    {
        "id": "scheduling",
        "name": "Interval Task Scheduling",
        "family": "scheduling",
        "description": "Selecting maximal compatible intervals without temporal collision.",
        "theoretical_complexity": {
            "time_best": "O(N log N)",
            "time_average": "O(N log N)",
            "time_worst": "O(N log N)",
            "space": "O(N)",
        },
        "default_entrypoint": "greedy_interval_scheduling",
        "baseline_code": '''def greedy_interval_scheduling(intervals):
    """Greedy interval scheduler baseline."""
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda x: (x.end, x.start))
    selected = [sorted_intervals[0]]

    for item in sorted_intervals[1:]:
        if item.start >= selected[-1].end:
            selected.append(item)

    return selected
''',
    },
]


@router.get("/algorithms")
def list_algorithms():
    """Returns the library of supported algorithm families and baselines."""
    return ALGORITHM_CATALOG


@router.get("/algorithms/{family}")
def get_algorithm(family: str):
    """Returns details for a specific algorithm family."""
    for item in ALGORITHM_CATALOG:
        if item["family"].lower() == family.lower() or item["id"] == family:
            return item
    raise HTTPException(status_code=404, detail=f"Algorithm family '{family}' not found.")
