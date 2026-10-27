"""Deterministic algorithmic templates and variants for candidate generation."""
from typing import Dict, List, Tuple


SORTING_TEMPLATES: List[Tuple[str, str, str]] = [
    (
        "Dual-Pivot Quicksort (Yaroslavskiy)",
        "sort",
        '''def sort(arr):
    if len(arr) <= 1:
        return list(arr)
    res = list(arr)
    
    def _dual_pivot_qs(a, low, high):
        if low >= high:
            return
        if high - low < 16:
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
    ),
    (
        "Median-of-Three Introsort",
        "sort",
        '''def sort(arr):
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

    def _sift_down(a, start, end):
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end and a[child] < a[child + 1]:
                child += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break

    def _heapsort(a, low, high):
        length = high - low + 1
        # Build heap
        for start in range(length // 2 - 1, -1, -1):
            _sift_down(a, low + start, high)
        for end in range(high, low, -1):
            a[low], a[end] = a[end], a[low]
            _sift_down(a, low, end - 1)

    def _introsort(a, low, high, depth_limit):
        size = high - low + 1
        if size <= 16:
            _insertion(a, low, high)
            return
        if depth_limit == 0:
            _heapsort(a, low, high)
            return

        # Median of three
        mid = low + size // 2
        if a[low] > a[mid]: a[low], a[mid] = a[mid], a[low]
        if a[low] > a[high]: a[low], a[high] = a[high], a[low]
        if a[mid] > a[high]: a[mid], a[high] = a[high], a[mid]
        pivot = a[mid]
        a[mid], a[high - 1] = a[high - 1], a[mid]

        i = low
        j = high - 1
        while True:
            i += 1
            while a[i] < pivot:
                i += 1
            j -= 1
            while a[j] > pivot:
                j -= 1
            if i >= j:
                break
            a[i], a[j] = a[j], a[i]
        a[i], a[high - 1] = a[high - 1], a[i]

        _introsort(a, low, i - 1, depth_limit - 1)
        _introsort(a, i + 1, high, depth_limit - 1)

    _introsort(res, 0, len(res) - 1, max_depth)
    return res
''',
    ),
    (
        "Iterative Bottom-Up Merge Sort",
        "sort",
        '''def sort(arr):
    if len(arr) <= 1:
        return list(arr)
    n = len(arr)
    res = list(arr)
    buf = [None] * n

    width = 1
    while width < n:
        for i in range(0, n, 2 * width):
            left = i
            mid = min(i + width, n)
            right = min(i + 2 * width, n)
            l_idx, r_idx, out = left, mid, left
            while l_idx < mid and r_idx < right:
                if res[l_idx] <= res[r_idx]:
                    buf[out] = res[l_idx]
                    l_idx += 1
                else:
                    buf[out] = res[r_idx]
                    r_idx += 1
                out += 1
            while l_idx < mid:
                buf[out] = res[l_idx]
                l_idx += 1
                out += 1
            while r_idx < right:
                buf[out] = res[r_idx]
                r_idx += 1
                out += 1
            res[left:right] = buf[left:right]
        width *= 2

    return res
''',
    ),
    (
        "Adaptive Galloping TimSort Variant",
        "sort",
        '''def sort(arr):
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

    size = threshold
    while size < n:
        for left in range(0, n, 2 * size):
            mid = min(left + size, n)
            right = min(left + 2 * size, n)
            if mid < right:
                left_part = res[left:mid]
                right_part = res[mid:right]
                i = j = 0
                k = left
                while i < len(left_part) and j < len(right_part):
                    if left_part[i] <= right_part[j]:
                        res[k] = left_part[i]
                        i += 1
                    else:
                        res[k] = right_part[j]
                        j += 1
                    k += 1
                while i < len(left_part):
                    res[k] = left_part[i]
                    i += 1
                    k += 1
                while j < len(right_part):
                    res[k] = right_part[j]
                    j += 1
                    k += 1
        size *= 2
    return res
''',
    ),
]


GRAPH_TEMPLATES: List[Tuple[str, str, str]] = [
    (
        "Indexed Priority Queue Dijkstra",
        "dijkstra",
        '''def dijkstra(graph, start, target=None):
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
    ),
    (
        "Distance-Pruning Dijkstra",
        "dijkstra",
        '''def dijkstra(graph, start, target=None):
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
    ),
]


SCHEDULING_TEMPLATES: List[Tuple[str, str, str]] = [
    (
        "Fast Bisect Interval Scheduler",
        "schedule",
        '''def schedule(intervals):
    if not intervals:
        return []
    # Sort strictly by end time, then start
    sorted_invs = sorted(intervals, key=lambda x: (x.end, x.start))
    selected = [sorted_invs[0]]
    last_end = sorted_invs[0].end

    for inv in sorted_invs[1:]:
        if inv.start >= last_end:
            selected.append(inv)
            last_end = inv.end

    return selected
''',
    ),
]


def get_templates_for_family(family: str) -> List[Tuple[str, str, str]]:
    family_lower = family.lower()
    if "sort" in family_lower:
        return SORTING_TEMPLATES
    elif "graph" in family_lower:
        return GRAPH_TEMPLATES
    elif "schedul" in family_lower:
        return SCHEDULING_TEMPLATES
    return SORTING_TEMPLATES
