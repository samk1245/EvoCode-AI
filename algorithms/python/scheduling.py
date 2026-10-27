"""Scheduling and task allocation algorithms suite for baseline comparison and verification.

Supports:
- Interval Scheduling (Maximize count of non-overlapping intervals)
- Weighted Interval Scheduling (Dynamic Programming with binary search)
- Earliest Deadline First (EDF) Scheduling
"""
from bisect import bisect_right
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class Interval:
    id: str
    start: float
    end: float
    weight: float = 1.0


@dataclass
class Task:
    id: str
    duration: float
    deadline: float
    release_time: float = 0.0


def greedy_interval_scheduling(intervals: List[Interval]) -> List[Interval]:
    """Greedy Interval Scheduling: Maximum subset of mutually compatible intervals.
    
    Greedy choice: Earliest finishing time first.
    Complexity: O(N log N).
    """
    if not intervals:
        return []

    # Sort primarily by end time
    sorted_intervals = sorted(intervals, key=lambda x: (x.end, x.start))
    selected = [sorted_intervals[0]]

    for item in sorted_intervals[1:]:
        if item.start >= selected[-1].end:
            selected.append(item)

    return selected


def weighted_interval_scheduling(intervals: List[Interval]) -> Tuple[float, List[Interval]]:
    """Weighted Interval Scheduling using Dynamic Programming and binary search.
    
    Complexity: O(N log N).
    Returns (maximum_total_weight, selected_intervals).
    """
    if not intervals:
        return 0.0, []

    sorted_intervals = sorted(intervals, key=lambda x: x.end)
    n = len(sorted_intervals)
    end_times = [inv.end for inv in sorted_intervals]

    # p[i] is the largest index j < i such that interval j is compatible with interval i
    p: List[int] = []
    for i in range(n):
        idx = bisect_right(end_times, sorted_intervals[i].start) - 1
        p.append(idx)

    # dp[i] stores the max weight achievable using a subset of {0, ..., i-1}
    dp = [0.0] * (n + 1)
    take = [False] * (n + 1)

    for i in range(1, n + 1):
        incl = sorted_intervals[i - 1].weight + (dp[p[i - 1] + 1] if p[i - 1] != -1 else 0.0)
        excl = dp[i - 1]
        if incl > excl:
            dp[i] = incl
            take[i] = True
        else:
            dp[i] = excl
            take[i] = False

    # Backtrack to reconstruct solution
    selected: List[Interval] = []
    curr = n
    while curr > 0:
        if take[curr]:
            selected.append(sorted_intervals[curr - 1])
            curr = p[curr - 1] + 1 if p[curr - 1] != -1 else 0
        else:
            curr -= 1

    selected.reverse()
    return dp[n], selected


def earliest_deadline_first(tasks: List[Task]) -> Tuple[bool, List[Task], float]:
    """Earliest Deadline First (EDF) single-processor scheduling.
    
    Returns (all_met_deadlines, schedule_order, max_lateness).
    """
    if not tasks:
        return True, [], 0.0

    # Sort tasks by deadline
    sorted_tasks = sorted(tasks, key=lambda t: t.deadline)

    current_time = 0.0
    max_lateness = 0.0
    all_met = True

    for task in sorted_tasks:
        start_time = max(current_time, task.release_time)
        completion_time = start_time + task.duration
        lateness = completion_time - task.deadline
        if lateness > 0:
            all_met = False
            max_lateness = max(max_lateness, lateness)
        current_time = completion_time

    return all_met, sorted_tasks, max_lateness
