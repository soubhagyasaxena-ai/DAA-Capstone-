"""Load, validate and describe delivery datasets stored as JSON.

JSON layout
-----------
{
  "name": "tiny",
  "description": "free text",
  "vehicle_capacity_kg": 3.0,
  "depot": 0,                                    (must be 0)
  "nodes": [{"id": 0, "name": "Depot"}, ...],    (ids 0..N-1, no gaps)
  "edges": [{"u": 0, "v": 1, "km": 2.0}, ...],   (undirected road segments)
  "parcels": [{"id": "P01", "weight_kg": 1.0, "priority": 3,
               "deadline_day": 6, "destination": 1}, ...]
}
Extra fields (for example "x" and "y" coordinates) are ignored.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List

from .graph import Graph
from .models import (MAX_DEADLINE_DAY, MAX_PRIORITY, MIN_PRIORITY,
                     WEIGHT_UNIT_KG, Parcel)


@dataclass
class Dataset:
    name: str
    description: str
    capacity_kg: float
    capacity_units: int
    depot: int
    node_names: Dict[int, str]
    graph: Graph
    parcels: List[Parcel]
    warnings: List[str] = field(default_factory=list)


def parse_dataset(raw: Dict[str, Any]) -> Dataset:
    """Validate an already-decoded JSON object and build a Dataset.

    Raises ValueError with a readable message if anything is wrong.
    """
    warnings: List[str] = []

    capacity_kg = float(raw["vehicle_capacity_kg"])
    if capacity_kg <= 0:
        raise ValueError("vehicle_capacity_kg must be positive")
    capacity_units = round(capacity_kg / WEIGHT_UNIT_KG)

    nodes = raw["nodes"]
    if not nodes:
        raise ValueError("the dataset needs at least the depot node")
    ids = sorted(int(node["id"]) for node in nodes)
    if ids != list(range(len(ids))):
        raise ValueError("node ids must be 0, 1, 2, ... with no gaps or duplicates")
    if int(raw.get("depot", 0)) != 0:
        raise ValueError("the depot must be node 0")
    node_names = {int(node["id"]): str(node.get("name", f"Node {node['id']}"))
                  for node in nodes}

    graph = Graph(len(nodes))
    for road in raw["edges"]:
        try:
            graph.add_edge(int(road["u"]), int(road["v"]), float(road["km"]))
        except KeyError as missing:
            raise ValueError(f"a road is missing the field {missing}") from None

    parcels: List[Parcel] = []
    seen_ids = set()
    for item in raw["parcels"]:
        pid = str(item["id"])
        if pid in seen_ids:
            raise ValueError(f"duplicate parcel id {pid}")
        seen_ids.add(pid)

        kg = float(item["weight_kg"])
        units = round(kg / WEIGHT_UNIT_KG)
        if kg <= 0 or units == 0:
            raise ValueError(f"{pid}: weight must be at least 0.05 kg")
        if abs(units * WEIGHT_UNIT_KG - kg) > 1e-9:
            warnings.append(f"{pid}: weight {kg} kg rounded to {units * WEIGHT_UNIT_KG:.1f} kg")

        priority = int(item["priority"])
        if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
            raise ValueError(f"{pid}: priority must be between {MIN_PRIORITY} and {MAX_PRIORITY}")

        deadline = int(item["deadline_day"])
        if not 1 <= deadline <= MAX_DEADLINE_DAY:
            raise ValueError(f"{pid}: deadline_day must be between 1 and {MAX_DEADLINE_DAY}")

        destination = int(item["destination"])
        if not 1 <= destination < len(nodes):
            raise ValueError(f"{pid}: destination must be a customer node (1 to {len(nodes) - 1})")

        parcel = Parcel(pid, units, priority, deadline, destination)
        if units > capacity_units:
            warnings.append(f"{pid} ({parcel.weight_kg} kg) is heavier than the van "
                            f"and can never be loaded")
        parcels.append(parcel)

    return Dataset(
        name=str(raw.get("name", "unnamed")),
        description=str(raw.get("description", "")),
        capacity_kg=capacity_kg,
        capacity_units=capacity_units,
        depot=0,
        node_names=node_names,
        graph=graph,
        parcels=parcels,
        warnings=warnings,
    )


def load_dataset(path: str) -> Dataset:
    """Read a JSON file from disk and validate it."""
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    return parse_dataset(raw)
