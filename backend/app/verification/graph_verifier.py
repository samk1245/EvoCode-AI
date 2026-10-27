"""Graph algorithm verification suite."""
import math
import random
from typing import Any, Callable, Dict, List, Optional, Tuple
from backend.app.verification.engine import VerificationEngine, VerificationResult
from algorithms.python.graphs import dijkstra as reference_dijkstra


def verify_dijkstra_invariants(actual: Any, expected: Any, args: Tuple[Any, ...]) -> Tuple[bool, Optional[str]]:
    """Verify Dijkstra result against reference ground truth and triangular inequality."""
    if not isinstance(actual, tuple) or len(actual) != 2:
        return False, f"Expected (distances_dict, predecessors_dict) tuple, got {type(actual).__name__}"

    actual_dists, _ = actual
    expected_dists, _ = expected
    graph = args[0]
    start = args[1]

    # Ground truth matching
    for node, expected_d in expected_dists.items():
        act_d = actual_dists.get(node)
        if act_d is None:
            return False, f"Missing distance entry for node {node}"
        if not math.isclose(act_d, expected_d, rel_tol=1e-5, abs_tol=1e-5):
            return False, f"Distance discrepancy at node {node}: expected {expected_d}, got {act_d}"

    # Triangular inequality verification
    for u, neighbors in graph.items():
        dist_u = actual_dists.get(u, math.inf)
        if dist_u == math.inf:
            continue
        for v, weight in neighbors:
            dist_v = actual_dists.get(v, math.inf)
            if dist_v > dist_u + weight + 1e-6:
                return False, f"Triangular inequality violated: dist({v})={dist_v} > dist({u})={dist_u} + weight={weight}"

    return True, None


def generate_graph_test_suite(seed: int = 42) -> List[Dict[str, Any]]:
    """Generate deterministic test suite for graph shortest path."""
    rng = random.Random(seed)
    test_cases: List[Dict[str, Any]] = []

    # 1. Single node
    g_single = {0: []}
    test_cases.append({
        "name": "Single Isolated Node",
        "args": (g_single, 0),
        "expected": reference_dijkstra(g_single, 0),
    })

    # 2. Simple Directed Triangle
    g_triangle = {
        0: [(1, 4.0), (2, 2.0)],
        1: [(2, 1.0)],
        2: [(1, 1.0)],
    }
    test_cases.append({
        "name": "Triangle Graph with Shortcut",
        "args": (g_triangle, 0),
        "expected": reference_dijkstra(g_triangle, 0),
    })

    # 3. Disconnected components
    g_disconn = {
        0: [(1, 5.0)],
        1: [],
        2: [(3, 10.0)],
        3: [],
    }
    test_cases.append({
        "name": "Disconnected Components",
        "args": (g_disconn, 0),
        "expected": reference_dijkstra(g_disconn, 0),
    })

    # 4. Dense random graph
    n = 20
    g_dense: Dict[int, List[Tuple[int, float]]] = {i: [] for i in range(n)}
    for i in range(n):
        for j in range(n):
            if i != j and rng.random() < 0.4:
                w = round(rng.uniform(1.0, 50.0), 2)
                g_dense[i].append((j, w))

    test_cases.append({
        "name": "Dense Random DAG/Cyclic Graph (20 Nodes)",
        "args": (g_dense, 0),
        "expected": reference_dijkstra(g_dense, 0),
    })

    return test_cases


def verify_graph_algorithm(candidate_fn: Callable[..., Any], seed: int = 42) -> VerificationResult:
    """Run full verification on a graph shortest path candidate."""
    engine = VerificationEngine()
    suite = generate_graph_test_suite(seed=seed)
    return engine.run_suite(candidate_fn, suite, verify_dijkstra_invariants)
