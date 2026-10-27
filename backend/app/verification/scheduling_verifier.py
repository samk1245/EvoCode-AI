"""Scheduling algorithm verification suite."""
import random
from typing import Any, Callable, Dict, List, Optional, Tuple
from backend.app.verification.engine import VerificationEngine, VerificationResult
from algorithms.python.scheduling import Interval, greedy_interval_scheduling


def verify_interval_invariants(actual: Any, expected: Any, args: Tuple[Any, ...]) -> Tuple[bool, Optional[str]]:
    """Verify that:
    1. Result is a list of Intervals.
    2. No two intervals in the result overlap.
    3. Result is a subset of input intervals.
    4. Result size equals expected optimal size.
    """
    if not isinstance(actual, list):
        return False, f"Expected list of intervals, got {type(actual).__name__}"

    input_intervals: List[Interval] = args[0]
    input_ids = {inv.id for inv in input_intervals}

    # Verify subset
    for inv in actual:
        if inv.id not in input_ids:
            return False, f"Interval {inv.id} was not in input set"

    # Verify non-overlapping
    sorted_res = sorted(actual, key=lambda x: x.start)
    for i in range(len(sorted_res) - 1):
        if sorted_res[i].end > sorted_res[i + 1].start:
            return False, (
                f"Overlap detected between [{sorted_res[i].start}, {sorted_res[i].end}] "
                f"and [{sorted_res[i+1].start}, {sorted_res[i+1].end}]"
            )

    # Check optimality count
    if len(actual) != len(expected):
        return False, f"Suboptimal result: expected {len(expected)} intervals, got {len(actual)}"

    return True, None


def generate_scheduling_test_suite(seed: int = 42) -> List[Dict[str, Any]]:
    """Generate deterministic test suite for interval scheduling."""
    rng = random.Random(seed)
    test_cases: List[Dict[str, Any]] = [
        {"name": "Empty Interval List", "args": ([],), "expected": []},
        {"name": "Single Interval", "args": ([Interval("1", 0, 10)],), "expected": [Interval("1", 0, 10)]},
        {
            "name": "Completely Non-Overlapping",
            "args": ([Interval("1", 0, 2), Interval("2", 3, 5), Interval("3", 6, 8)],),
            "expected": [Interval("1", 0, 2), Interval("2", 3, 5), Interval("3", 6, 8)],
        },
        {
            "name": "Heavily Overlapping Nested",
            "args": ([
                Interval("1", 0, 10),
                Interval("2", 1, 3),
                Interval("3", 2, 4),
                Interval("4", 3, 5),
                Interval("5", 4, 6),
            ],),
            "expected": greedy_interval_scheduling([
                Interval("1", 0, 10),
                Interval("2", 1, 3),
                Interval("3", 2, 4),
                Interval("4", 3, 5),
                Interval("5", 4, 6),
            ]),
        },
    ]

    # Randomized stress case
    random_invs = []
    for i in range(50):
        s = rng.uniform(0, 100)
        e = s + rng.uniform(1, 20)
        random_invs.append(Interval(str(i), round(s, 2), round(e, 2)))

    test_cases.append({
        "name": "Randomized 50 Tasks Batch",
        "args": (random_invs,),
        "expected": greedy_interval_scheduling(random_invs),
    })

    return test_cases


def verify_scheduling_algorithm(candidate_fn: Callable[..., Any], seed: int = 42) -> VerificationResult:
    """Run full verification on an interval scheduling candidate."""
    engine = VerificationEngine()
    suite = generate_scheduling_test_suite(seed=seed)
    return engine.run_suite(candidate_fn, suite, verify_interval_invariants)
