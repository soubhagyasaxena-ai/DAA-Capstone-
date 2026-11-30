"""Sorting algorithms used to build the parcel priority queue.

merge_sort is the one the planner uses:
  * it always runs in O(n log n), even on the worst input;
  * it is STABLE: parcels with equal keys keep their arrival order.

quick_sort is kept only for the performance comparison in benchmark.py.
Its average is O(n log n) but its worst case is O(n^2), and it is not stable.
"""
from __future__ import annotations

import random
from typing import Callable, List, Sequence, TypeVar

T = TypeVar("T")
KeyFunc = Callable[[T], object]


def _identity(item):
    return item


def merge_sort(items: Sequence[T], key: KeyFunc = _identity) -> List[T]:
    """Return a NEW sorted list. Time O(n log n), extra space O(n), stable."""
    data = list(items)
    if len(data) <= 1:
        return data
    middle = len(data) // 2
    left = merge_sort(data[:middle], key)     # divide
    right = merge_sort(data[middle:], key)
    return _merge(left, right, key)           # conquer


def _merge(left: List[T], right: List[T], key: KeyFunc) -> List[T]:
    """Merge two already-sorted lists into one sorted list."""
    merged: List[T] = []
    i = j = 0
    while i < len(left) and j < len(right):
        # "<=" takes the LEFT item on ties, which is what keeps the sort stable.
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def quick_sort(items: Sequence[T], key: KeyFunc = _identity) -> List[T]:
    """Randomised quick sort returning a NEW list (for benchmarking only)."""
    data = list(items)
    if len(data) <= 1:
        return data
    pivot = key(random.choice(data))
    less = [x for x in data if key(x) < pivot]
    equal = [x for x in data if key(x) == pivot]
    greater = [x for x in data if key(x) > pivot]
    return quick_sort(less, key) + equal + quick_sort(greater, key)
