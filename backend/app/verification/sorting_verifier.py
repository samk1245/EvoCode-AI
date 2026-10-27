"""Sorting verification suite including invariant checks, boundary cases, and differential tests."""
from collections import Counter
import random
from typing import Any, Callable, Dict, List, Optional, Tuple
from backend.app.verification.engine import VerificationEngine, VerificationResult


def verify_sorting_invariants(actual: Any, expected: Any, args: Tuple[Any, ...]) -> Tuple[bool, Optional[str]]:
    """Check:
    1. Output is a list.
    2. Length matches input length.
    3. Elements are monotonic (non-decreasing).
    4. Multiset of elements equals input multiset (conservation law).
    """
    if not isinstance(actual, (list, tuple)):
        return False, f"Expected list or tuple, got {type(actual).__name__}"

    original_input = args[0] if args else []
    if len(actual) != len(original_input):
        return False, f"Length mismatch: original had {len(original_input)}, got {len(actual)}"

    # Check monotonicity
    for i in range(len(actual) - 1):
        if actual[i] > actual[i + 1]:
            return False, f"Monotonicity violation at index {i}: {actual[i]} > {actual[i + 1]}"

    # Check element conservation
    if Counter(actual) != Counter(original_input):
        return False, "Element multiset mismatch: elements were corrupted or modified during sorting"

    return True, None


def generate_sorting_test_suite(seed: int = 42) -> List[Dict[str, Any]]:
    """Generate deterministic test suite for sorting."""
    rng = random.Random(seed)
    test_cases: List[Dict[str, Any]] = [
        {"name": "Empty List", "args": ([],), "expected": []},
        {"name": "Single Element", "args": ([42],), "expected": [42]},
        {"name": "Two Elements Sorted", "args": ([1, 2],), "expected": [1, 2]},
        {"name": "Two Elements Reversed", "args": ([2, 1],), "expected": [1, 2]},
        {"name": "All Identical Elements", "args": ([7, 7, 7, 7, 7],), "expected": [7, 7, 7, 7, 7]},
        {"name": "Already Sorted", "args": (list(range(50)),), "expected": list(range(50))},
        {"name": "Reverse Sorted", "args": (list(range(50, 0, -1)),), "expected": list(range(1, 51))},
        {
            "name": "Negative & Mixed Numbers",
            "args": ([-10, 5, 0, -20, 15, -5, 30],),
            "expected": [-20, -10, -5, 0, 5, 15, 30],
        },
        {
            "name": "Duplicates & Clustered",
            "args": ([3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5],),
            "expected": [1, 1, 2, 3, 3, 4, 5, 5, 5, 6, 9],
        },
    ]

    # Randomized stress cases with fixed seeds
    for size in [100, 500, 1000]:
        arr = [rng.randint(-5000, 5000) for _ in range(size)]
        test_cases.append({
            "name": f"Randomized Uniform Array (N={size})",
            "args": (arr,),
            "expected": sorted(arr),
        })

    # Nearly sorted array (e.g. 5 swaps)
    nearly_sorted = list(range(200))
    for _ in range(5):
        i, j = rng.randint(0, 199), rng.randint(0, 199)
        nearly_sorted[i], nearly_sorted[j] = nearly_sorted[j], nearly_sorted[i]

    test_cases.append({
        "name": "Nearly Sorted Array (N=200, 5 perturbations)",
        "args": (nearly_sorted,),
        "expected": list(range(200)),
    })

    return test_cases


def verify_sorting_algorithm(candidate_fn: Callable[..., Any], seed: int = 42) -> VerificationResult:
    """Run full verification on a sorting candidate."""
    engine = VerificationEngine()
    suite = generate_sorting_test_suite(seed=seed)
    return engine.run_suite(candidate_fn, suite, verify_sorting_invariants)
