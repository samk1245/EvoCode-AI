"""Sorting algorithms suite for baseline comparison and verification.

All implementations take a list of comparable elements and return a new sorted list
or sort in-place with a consistent return interface.
"""
from typing import List, TypeVar

T = TypeVar("T")


def insertion_sort(arr: List[T]) -> List[T]:
    """Insertion Sort: O(N^2) baseline."""
    res = list(arr)
    for i in range(1, len(res)):
        key = res[i]
        j = i - 1
        while j >= 0 and res[j] > key:
            res[j + 1] = res[j]
            j -= 1
        res[j + 1] = key
    return res


def merge_sort(arr: List[T]) -> List[T]:
    """Merge Sort: O(N log N) divide-and-conquer baseline."""
    if len(arr) <= 1:
        return list(arr)

    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])

    merged: List[T] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def quick_sort(arr: List[T]) -> List[T]:
    """Quick Sort: Standard 3-way partition baseline."""
    if len(arr) <= 1:
        return list(arr)

    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quick_sort(left) + middle + quick_sort(right)


def heap_sort(arr: List[T]) -> List[T]:
    """Heap Sort: O(N log N) in-place heapification baseline."""
    res = list(arr)
    n = len(res)

    def heapify(length: int, i: int) -> None:
        largest = i
        left = 2 * i + 1
        right = 2 * i + 2

        if left < length and res[left] > res[largest]:
            largest = left
        if right < length and res[right] > res[largest]:
            largest = right

        if largest != i:
            res[i], res[largest] = res[largest], res[i]
            heapify(length, largest)

    for i in range(n // 2 - 1, -1, -1):
        heapify(n, i)

    for i in range(n - 1, 0, -1):
        res[0], res[i] = res[i], res[0]
        heapify(i, 0)

    return res


def hybrid_timsort(arr: List[T], threshold: int = 32) -> List[T]:
    """Hybrid Sort: Combines Insertion Sort for small runs with Merge Sort."""
    n = len(arr)
    res = list(arr)

    # Insertion sort for runs of length 'threshold'
    for start in range(0, n, threshold):
        end = min(start + threshold - 1, n - 1)
        for i in range(start + 1, end + 1):
            key = res[i]
            j = i - 1
            while j >= start and res[j] > key:
                res[j + 1] = res[j]
                j -= 1
            res[j + 1] = key

    # Merge runs
    size = threshold
    while size < n:
        for left in range(0, n, 2 * size):
            mid = min(n - 1, left + size - 1)
            right = min(left + 2 * size - 1, n - 1)
            if mid < right:
                _merge(res, left, mid, right)
        size *= 2

    return res


def _merge(arr: List[T], left: int, mid: int, right: int) -> None:
    len1, len2 = mid - left + 1, right - mid
    left_arr = arr[left : left + len1]
    right_arr = arr[mid + 1 : mid + 1 + len2]

    i = j = 0
    k = left
    while i < len1 and j < len2:
        if left_arr[i] <= right_arr[j]:
            arr[k] = left_arr[i]
            i += 1
        else:
            arr[k] = right_arr[j]
            j += 1
        k += 1

    while i < len1:
        arr[k] = left_arr[i]
        i += 1
        k += 1

    while j < len2:
        arr[k] = right_arr[j]
        j += 1
        k += 1
