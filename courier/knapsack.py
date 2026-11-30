"""0/1 knapsack: choose which parcels fit into one van so total value is maximal.

Why dynamic programming?
    Each parcel is either loaded or left behind (0/1). Choosing by "highest value per
    kg first" (greedy) can miss the best combination. On the tiny sample dataset the
    greedy choice is worth 41 while the DP finds a load worth 45.

Recurrence, with i = number of parcels considered and w = capacity still free:
    dp[0][w] = 0
    dp[i][w] = dp[i-1][w]                                          if weight_i > w
    dp[i][w] = max(dp[i-1][w],  value_i + dp[i-1][w - weight_i])   otherwise

Time  O(n * W)   Space O(n * W)   (W = van capacity in 0.1 kg units)
This is "pseudo-polynomial": it is fast when W is moderate, which is the case for vans.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from .models import WEIGHT_UNIT_KG, Parcel


@dataclass
class KnapsackResult:
    method: str
    selected: List[Parcel]                    # chosen parcels, in the input order
    total_value: int
    total_weight_units: int
    capacity_units: int
    table: Optional[List[List[int]]] = None   # full DP table (None for greedy)

    @property
    def total_weight_kg(self) -> float:
        return round(self.total_weight_units * WEIGHT_UNIT_KG, 1)


def knapsack_dp(parcels: Sequence[Parcel], capacity_units: int) -> KnapsackResult:
    """Optimal parcel selection by dynamic programming."""
    if capacity_units < 0:
        raise ValueError("capacity cannot be negative")
    n = len(parcels)
    capacity = capacity_units

    # Build the table bottom-up: dp[i][w] for i = 0..n and w = 0..capacity.
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        parcel = parcels[i - 1]
        weight, value = parcel.weight_units, parcel.value
        previous_row, current_row = dp[i - 1], dp[i]
        for w in range(capacity + 1):
            best = previous_row[w]                      # option 1: leave parcel i behind
            if weight <= w:
                taken = value + previous_row[w - weight]  # option 2: load parcel i
                if taken > best:
                    best = taken
            current_row[w] = best

    # Backtrack from dp[n][capacity] to find which parcels were loaded.
    chosen_indices: List[int] = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:   # value changed when parcel i was added -> it was taken
            chosen_indices.append(i - 1)
            w -= parcels[i - 1].weight_units
    chosen_indices.reverse()

    selected = [parcels[i] for i in chosen_indices]
    return KnapsackResult(
        method="0/1 knapsack (dynamic programming)",
        selected=selected,
        total_value=dp[n][capacity],
        total_weight_units=sum(p.weight_units for p in selected),
        capacity_units=capacity,
        table=dp,
    )


def _density(parcel: Parcel) -> float:
    """Value per unit of weight, used by the greedy heuristic."""
    if parcel.weight_units == 0:
        return float("inf")
    return parcel.value / parcel.weight_units


def greedy_knapsack(parcels: Sequence[Parcel], capacity_units: int) -> KnapsackResult:
    """Baseline: take parcels in order of value per kg while they still fit.

    Fast (O(n log n)) but NOT always optimal. Used only for comparison.
    """
    order = sorted(range(len(parcels)), key=lambda i: _density(parcels[i]), reverse=True)
    chosen = set()
    used = 0
    value = 0
    for i in order:
        parcel = parcels[i]
        if used + parcel.weight_units <= capacity_units:
            chosen.add(i)
            used += parcel.weight_units
            value += parcel.value
    selected = [parcels[i] for i in sorted(chosen)]
    return KnapsackResult(
        method="greedy (value per kg)",
        selected=selected,
        total_value=value,
        total_weight_units=used,
        capacity_units=capacity_units,
        table=None,
    )


def brute_force_knapsack(parcels: Sequence[Parcel], capacity_units: int) -> int:
    """Try every subset and return the best value. Exponential: only for tiny test inputs."""
    n = len(parcels)
    if n > 20:
        raise ValueError("brute force is limited to 20 parcels")
    best = 0
    for mask in range(1 << n):
        weight = 0
        value = 0
        for i in range(n):
            if mask >> i & 1:
                weight += parcels[i].weight_units
                value += parcels[i].value
        if weight <= capacity_units and value > best:
            best = value
    return best
