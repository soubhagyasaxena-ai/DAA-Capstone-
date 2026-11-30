"""The integrated planner: the four algorithm stages chained into one pipeline.

  parcels --[merge sort]----------------------> priority queue (deadline, then priority)
          --[0/1 knapsack, dynamic programming]--> packing plan (what fits in the van)
          --[Dijkstra + nearest neighbour]-------> route through the chosen customers
"""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
from typing import Dict, List, Optional, Tuple

from .dataset import Dataset
from .graph import Graph
from .knapsack import KnapsackResult, knapsack_dp
from .models import Parcel
from .routing import Route, nearest_neighbor_route
from .sorting import merge_sort

Check = Tuple[bool, str, str]     # (passed, label, detail)


def priority_key(parcel: Parcel) -> Tuple[int, int]:
    """Sort key: earliest deadline first; among equal deadlines, higher priority first."""
    return (parcel.deadline_day, -parcel.priority)


@dataclass
class PlanResult:
    dataset: Dataset
    ordered_parcels: List[Parcel]        # output of the merge sort
    knapsack: KnapsackResult             # output of the DP
    route: Route                         # output of Dijkstra + nearest neighbour
    timings: Dict[str, float] = field(default_factory=dict)   # seconds per step
    urgent_left_behind: List[Parcel] = field(default_factory=list)  # deadline day 1, not loaded


def plan_delivery(dataset: Dataset) -> PlanResult:
    """Run the whole pipeline on one dataset and time each major step."""
    timings: Dict[str, float] = {}

    start = perf_counter()
    ordered = merge_sort(dataset.parcels, key=priority_key)
    timings["1. Sort parcels (merge sort)"] = perf_counter() - start

    start = perf_counter()
    knap = knapsack_dp(ordered, dataset.capacity_units)
    timings["2. Pick parcels (0/1 knapsack DP)"] = perf_counter() - start

    stops = sorted({p.destination for p in knap.selected})
    start = perf_counter()
    route = nearest_neighbor_route(dataset.graph, dataset.depot, stops)
    timings["3. Build route (Dijkstra + nearest neighbour)"] = perf_counter() - start

    # The DP maximises TOTAL value, so a heavy urgent parcel can lose to several light ones.
    # Such cases are flagged for the dispatcher instead of being hidden.
    loaded_ids = {p.parcel_id for p in knap.selected}
    urgent_left = [p for p in ordered if p.deadline_day == 1 and p.parcel_id not in loaded_ids]

    return PlanResult(dataset=dataset, ordered_parcels=ordered, knapsack=knap,
                      route=route, timings=timings, urgent_left_behind=urgent_left)


def _edge_weight(graph: Graph, a: int, b: int) -> Optional[float]:
    for neighbour, weight in graph.adj[a]:
        if neighbour == b:
            return weight
    return None


def verify_plan(result: PlanResult) -> List[Check]:
    """Independent correctness checks on a finished plan."""
    ds, kn, route = result.dataset, result.knapsack, result.route
    checks: List[Check] = []

    checks.append((kn.total_weight_units <= ds.capacity_units,
                   "Load fits in the van",
                   f"{kn.total_weight_kg} kg of {ds.capacity_kg} kg"))

    value_ok = sum(p.value for p in kn.selected) == kn.total_value
    checks.append((value_ok, "DP value equals the sum of chosen parcel values",
                   f"value {kn.total_value}"))

    stops = sorted({p.destination for p in kn.selected})
    visited = sorted(leg.end for leg in route.legs if leg.end != ds.depot)
    checks.append((visited == stops, "Every chosen customer is visited exactly once",
                   f"{len(stops)} customers"))

    sequence = route.node_sequence
    checks.append((sequence[0] == ds.depot and sequence[-1] == ds.depot,
                   "Route starts and ends at the depot",
                   f"{len(sequence)} nodes in the full path"))

    steps = list(zip(sequence, sequence[1:]))
    weights = [_edge_weight(ds.graph, a, b) for a, b in steps]
    checks.append((all(w is not None for w in weights),
                   "Every step of the path follows a real road",
                   f"{len(steps)} road segments"))

    walked = sum(w for w in weights if w is not None)
    checks.append((abs(walked - route.total_distance) < 1e-6,
                   "Route length equals the sum of its road lengths",
                   f"{route.total_distance:.2f} km"))
    return checks
