"""Plain-text report for a finished plan.

Output is pure ASCII so it prints correctly on every console, including the
default Windows terminal.
"""
from __future__ import annotations

import textwrap
from typing import List, Sequence

from .knapsack import greedy_knapsack
from .models import WEIGHT_UNIT_KG
from .planner import Check, PlanResult

BAR = "=" * 74


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def line(cells: Sequence[str]) -> str:
        return " " + "  ".join(cell.ljust(widths[i]) for i, cell in enumerate(cells)).rstrip()

    lines = [line(headers), " " + "  ".join("-" * w for w in widths)]
    lines.extend(line(row) for row in rows)
    return "\n".join(lines)


def format_dp_table(parcels: Sequence, capacity_units: int, table: List[List[int]]) -> str:
    """Print dp[i][w] for small inputs so the DP can be checked by hand."""
    columns = capacity_units + 1
    if columns > 61:
        return (" (DP table not printed: it has "
                f"{len(parcels) + 1} x {columns} cells. Use a smaller dataset such as "
                "data/tiny_dataset.json.)")
    width = max(3, max(len(str(v)) for row in table for v in row) + 1)
    label_width = 26
    lines = [" dp[i][w] = best value using the first i parcels with w free units "
             "(1 unit = 0.1 kg)",
             "i / parcel".ljust(label_width)
             + "".join(str(w).rjust(width) for w in range(columns))]
    lines.append("0 / (none)".ljust(label_width)
                 + "".join(str(v).rjust(width) for v in table[0]))
    for i, parcel in enumerate(parcels, start=1):
        label = f"{i} / {parcel.parcel_id} (w={parcel.weight_units}, v={parcel.value})"
        lines.append(label.ljust(label_width)
                     + "".join(str(v).rjust(width) for v in table[i]))
    return "\n".join(lines)


def format_plan(result: PlanResult, checks: List[Check],
                show_dp: bool = False, compare_greedy: bool = False) -> str:
    ds = result.dataset
    kn = result.knapsack
    route = result.route
    out: List[str] = []

    def name(node: int) -> str:
        return ds.node_names[node]

    # ----- header ---------------------------------------------------------
    out += [BAR, f" MINI-COURIER PLANNER  |  dataset: {ds.name}", BAR]
    if ds.description:
        out.append(f" {ds.description}")
    out.append(f" Van capacity: {ds.capacity_kg:.1f} kg | parcels waiting: {len(ds.parcels)}"
               f" | customers: {len(ds.node_names) - 1} | road segments: {ds.graph.num_edges}")
    for warning in ds.warnings:
        out.append(f" WARNING: {warning}")

    # ----- 1. priority queue -----------------------------------------------
    out += ["", "[1] PRIORITY QUEUE  (merge sort: deadline ascending, then priority descending)",
            " Top 10 parcels:"]
    queue_rows = [[str(rank), p.parcel_id, f"day {p.deadline_day}", str(p.priority),
                   f"{p.weight_kg:.1f}", str(p.value), name(p.destination)]
                  for rank, p in enumerate(result.ordered_parcels[:10], start=1)]
    out.append(_table(["#", "Parcel", "Deadline", "Priority", "Weight kg", "Value", "Customer"],
                      queue_rows))

    # ----- 2. packing plan -------------------------------------------------
    out += ["", "[2] PACKING PLAN  (0/1 knapsack, dynamic programming)",
            f" Loaded {len(kn.selected)} of {len(ds.parcels)} parcels | "
            f"load {kn.total_weight_kg:.1f} / {ds.capacity_kg:.1f} kg | "
            f"total value {kn.total_value}"]
    load_rows = []
    running = 0
    for k, p in enumerate(kn.selected, start=1):
        running += p.weight_units
        load_rows.append([str(k), p.parcel_id, f"{p.weight_kg:.1f}",
                          f"{running * WEIGHT_UNIT_KG:.1f}", str(p.priority),
                          f"day {p.deadline_day}", str(p.value), name(p.destination)])
    out.append(_table(["#", "Parcel", "Weight kg", "Load kg", "Priority", "Deadline",
                       "Value", "Customer"], load_rows))

    total_units = sum(p.weight_units for p in ds.parcels)
    left_behind = len(ds.parcels) - len(kn.selected)
    left_kg = round((total_units - kn.total_weight_units) * WEIGHT_UNIT_KG, 1)
    out.append(f" Left for a later trip: {left_behind} parcels ({left_kg:.1f} kg)")
    chosen_ids = ", ".join(p.parcel_id for p in kn.selected) or "none"
    out.append(f" Chosen parcels: {chosen_ids}")
    if result.urgent_left_behind:
        urgent_ids = ", ".join(f"{p.parcel_id} ({p.weight_kg} kg, {name(p.destination)})"
                               for p in result.urgent_left_behind)
        out.append(f" WARNING: {len(result.urgent_left_behind)} parcel(s) due TODAY (day 1) did "
                   "not fit and need another van:")
        out.append(f"   {urgent_ids}")

    if compare_greedy:
        greedy = greedy_knapsack(result.ordered_parcels, ds.capacity_units)
        gap = kn.total_value - greedy.total_value
        out.append(f" Greedy baseline (highest value per kg first): value {greedy.total_value}, "
                   f"load {greedy.total_weight_kg} kg, {len(greedy.selected)} parcels")
        if gap > 0:
            out.append(f" The DP is better than greedy by {gap} value points.")
        else:
            out.append(" Greedy reached the same value as the DP on this dataset.")

    if show_dp and kn.table is not None:
        out += ["", " DP table (only for small inputs):",
                format_dp_table(result.ordered_parcels, ds.capacity_units, kn.table)]

    # ----- 3. delivery route -----------------------------------------------
    out += ["", "[3] DELIVERY ROUTE  (Dijkstra shortest paths + nearest-neighbour TSP)"]
    if not route.legs:
        out.append(" No customers to visit: nothing was selected for this trip.")
    else:
        full_path = " -> ".join(str(n) for n in route.node_sequence)
        out.append(" Full path driven (node ids from the dataset, 0 = depot):")
        out.append(textwrap.fill(full_path, width=72, initial_indent=" ",
                                 subsequent_indent="   ", break_long_words=False))
        out.append(" Legs (shortest road path between consecutive stops):")
        for leg in route.legs:
            via = [name(n) for n in leg.path[1:-1]]
            via_text = f" via {', '.join(via)}" if via else " (direct)"
            out.append(f"   {name(leg.start)} -> {name(leg.end)}: "
                       f"{leg.distance:.2f} km{via_text}")
        out.append(f" Route length: {route.total_distance:.2f} km | customers visited: "
                   f"{len(route.stops)} | Dijkstra runs: {route.dijkstra_runs}")

    # ----- 4. checks -------------------------------------------------------
    out += ["", "[4] CORRECTNESS CHECKS"]
    for passed, label, detail in checks:
        out.append(f"   [{'PASS' if passed else 'FAIL'}] {label} ({detail})")

    # ----- 5. runtime ------------------------------------------------------
    total_time = sum(result.timings.values())
    out += ["", "[5] RUNTIME OF MAJOR STEPS"]
    timing_rows = []
    for step, seconds in result.timings.items():
        share = (seconds / total_time * 100) if total_time > 0 else 0.0
        timing_rows.append([step, f"{seconds * 1000:.3f}", f"{share:.1f}%"])
    timing_rows.append(["Total", f"{total_time * 1000:.3f}", "100.0%"])
    out.append(_table(["Step", "ms", "Share"], timing_rows))
    out.append("")
    return "\n".join(out)
