"""Random city, road network and parcels for sample and benchmark datasets.

Road network rule (easy to explain in a viva):
  * the city is a 20 km x 20 km square; the depot sits in the centre;
  * every point is joined to its 4 nearest neighbours;
  * a minimum spanning tree is added so that every point is reachable from the depot;
  * road length = straight-line distance x 1.2 (roads are longer than the crow flies).
The same seed always produces the same dataset, so experiments are repeatable.
"""
from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Tuple

from .models import MAX_DEADLINE_DAY

AREA_KM = 20.0
ROAD_FACTOR = 1.2
NEAREST_K = 4

Point = Tuple[float, float]


def _distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _minimum_spanning_tree(points: List[Point]) -> List[Tuple[int, int]]:
    """Prim's algorithm, O(V^2). Returns the tree as (u, v) pairs."""
    n = len(points)
    if n <= 1:
        return []
    in_tree = [False] * n
    in_tree[0] = True
    best = [(_distance(points[0], points[v]), 0) for v in range(n)]   # (distance, parent)
    pairs = []
    for _ in range(n - 1):
        v = min((j for j in range(n) if not in_tree[j]), key=lambda j: best[j][0])
        parent = best[v][1]
        in_tree[v] = True
        pairs.append((min(parent, v), max(parent, v)))
        for j in range(n):
            if not in_tree[j]:
                d = _distance(points[v], points[j])
                if d < best[j][0]:
                    best[j] = (d, v)
    return pairs


def build_city(num_customers: int, rng: random.Random) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (nodes, edges) for a depot plus `num_customers` customers."""
    points: List[Point] = [(AREA_KM / 2, AREA_KM / 2)]        # node 0 = depot
    for _ in range(num_customers):
        points.append((round(rng.uniform(0, AREA_KM), 2), round(rng.uniform(0, AREA_KM), 2)))

    n = len(points)
    roads = set()
    for u in range(n):
        nearest = sorted((_distance(points[u], points[v]), v) for v in range(n) if v != u)
        for _, v in nearest[:NEAREST_K]:
            roads.add((min(u, v), max(u, v)))
    roads.update(_minimum_spanning_tree(points))             # guarantees connectivity

    nodes = [{"id": i, "name": "Depot" if i == 0 else f"Customer {i}",
              "x": round(x, 2), "y": round(y, 2)}
             for i, (x, y) in enumerate(points)]
    edges = [{"u": u, "v": v, "km": round(_distance(points[u], points[v]) * ROAD_FACTOR, 2)}
             for u, v in sorted(roads)]
    return nodes, edges


def make_parcels(rng: random.Random, num_parcels: int, num_customers: int) -> List[Dict[str, Any]]:
    """Random parcels: weight 0.5-12 kg, skewed priorities, deadlines day 1-7."""
    parcels = []
    for i in range(1, num_parcels + 1):
        parcels.append({
            "id": f"P{i:04d}",
            "weight_kg": round(rng.uniform(0.5, 12.0), 1),
            "priority": rng.choices([1, 2, 3, 4, 5], weights=[25, 25, 20, 18, 12])[0],
            "deadline_day": rng.randint(1, MAX_DEADLINE_DAY),
            "destination": rng.randint(1, num_customers),
        })
    return parcels


def generate_dataset(name: str, customers: int, num_parcels: int, capacity_kg: float,
                     seed: int, description: str = "") -> Dict[str, Any]:
    """Build a complete dataset dictionary in the JSON layout described in dataset.py."""
    if customers < 1:
        raise ValueError("need at least one customer")
    rng = random.Random(seed)
    nodes, edges = build_city(customers, rng)
    parcels = make_parcels(rng, num_parcels, customers)
    return {
        "name": name,
        "description": description or
        f"Generated: {customers} customers, {num_parcels} parcels, seed {seed}",
        "vehicle_capacity_kg": capacity_kg,
        "depot": 0,
        "nodes": nodes,
        "edges": edges,
        "parcels": parcels,
    }
