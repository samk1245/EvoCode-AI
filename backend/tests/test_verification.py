"""Unit and property tests for verification suite."""
from algorithms.python.sorting import quick_sort, merge_sort, heap_sort, hybrid_timsort, insertion_sort
from algorithms.python.graphs import dijkstra
from algorithms.python.scheduling import greedy_interval_scheduling, weighted_interval_scheduling, Interval
from backend.app.verification.sorting_verifier import verify_sorting_algorithm
from backend.app.verification.graph_verifier import verify_graph_algorithm
from backend.app.verification.scheduling_verifier import verify_scheduling_algorithm


def test_sorting_verifiers():
    # All baseline sorts must pass verification
    for sort_fn in [quick_sort, merge_sort, heap_sort, hybrid_timsort, insertion_sort]:
        res = verify_sorting_algorithm(sort_fn)
        assert res.is_valid, f"{sort_fn.__name__} failed verification: {res.failure_reason}"
        assert res.pass_rate == 100.0


def test_broken_sorting_fails():
    # Intentionally broken sort that drops elements
    def broken_sort(arr):
        return [0] * len(arr)

    res = verify_sorting_algorithm(broken_sort)
    assert not res.is_valid
    assert any(tc.error_message and "Element multiset mismatch" in tc.error_message for tc in res.test_cases)


def test_unsorted_fails():
    # Intentionally broken sort that preserves elements but does not sort
    def broken_sort(arr):
        return list(arr)

    res = verify_sorting_algorithm(broken_sort)
    assert not res.is_valid


def test_graph_verifier():
    res = verify_graph_algorithm(dijkstra)
    assert res.is_valid, f"Dijkstra failed verification: {res.failure_reason}"


def test_scheduling_verifier():
    res = verify_scheduling_algorithm(greedy_interval_scheduling)
    assert res.is_valid, f"Greedy interval scheduling failed: {res.failure_reason}"


def test_weighted_interval_scheduling():
    intervals = [
        Interval("1", 0, 3, 2.0),
        Interval("2", 1, 5, 4.0),
        Interval("3", 4, 6, 4.0),
        Interval("4", 2, 7, 7.0),
    ]
    max_weight, selected = weighted_interval_scheduling(intervals)
    assert max_weight == 7.0  # Interval 4 (weight 7) is superior to Interval 1 + 3 (weight 6)
    assert len(selected) == 1
    assert selected[0].id == "4"
