"""Delivery route with the nearest-neighbour heuristic for the travelling-salesman problem.

Finding the shortest tour through all customers is NP-hard, so we use a fast approximation:
  1. start at the depot;
  2. run Dijkstra from the current location (one run gives the distance to EVERY node);
  3. drive to the closest unvisited customer along the shortest road path;
  4. repeat until all customers are visited, then drive back to the depot.

benchmark.py compares the result with the exact optimum on small instances.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence

from .graph import INF, Graph, dijkstra, reconstruct_path


@dataclass
class Leg:
    """One part of the journey: a shortest road path between two consecutive stops."""
    start: int
    end: int
    distance: float
    path: List[int]          # every node on the road path, from start to end


@dataclass
class Route:
    depot: int
    stops: List[int]         # customer nodes in the order they are visited
    legs: List[Leg]
    total_distance: float
    dijkstra_runs: int

    @property
    def node_sequence(self) -> List[int]:
        """Every node driven through, starting and ending at the depot."""
        sequence = [self.depot]
        for leg in self.legs:
            sequence.extend(leg.path[1:])
        return sequence


def nearest_neighbor_route(graph: Graph, depot: int, stops: Sequence[int]) -> Route:
    """Visit every stop with the nearest-neighbour rule and return to the depot."""
    remaining = {s for s in stops if s != depot}
    order: List[int] = []
    legs: List[Leg] = []
    runs = 0
    current = depot

    while remaining:
        dist, prev = dijkstra(graph, current)          # distances from here to all nodes
        runs += 1
        nearest = min(remaining, key=lambda v: (dist[v], v))  # ties broken by node id
        if dist[nearest] == INF:
            raise RuntimeError(f"customer {nearest} cannot be reached from node {current}")
        legs.append(Leg(current, nearest, dist[nearest],
                        reconstruct_path(prev, current, nearest)))
        order.append(nearest)
        remaining.remove(nearest)
        current = nearest

    if order:                                          # drive back to the depot
        dist, prev = dijkstra(graph, current, depot)
        runs += 1
        if dist[depot] == INF:
            raise RuntimeError("the depot cannot be reached from the last stop")
        legs.append(Leg(current, depot, dist[depot], reconstruct_path(prev, current, depot)))

    total = sum(leg.distance for leg in legs)
    return Route(depot=depot, stops=order, legs=legs, total_distance=total, dijkstra_runs=runs)
