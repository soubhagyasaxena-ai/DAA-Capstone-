#!/usr/bin/env python3
"""Phase 4 - performance testing and quality experiments.

    python benchmark.py          (roughly 20-60 seconds on a normal laptop)

Writes into results/:
    benchmark_results.csv   every timing measurement (experiment, method, size, seconds)
    benchmark_summary.txt   quality results and the per-step pipeline table
    runtime_chart.png       four-panel runtime chart (needs matplotlib; skipped if missing)

Each timing is the BEST of three runs, which reduces noise from other programs.
Absolute numbers depend on your computer; the shape of the curves is what matters.
"""
from __future__ import annotations

import csv
import itertools
import os
import random
import sys
import time
from typing import Callable, Dict, List, Sequence

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from courier.dataset import load_dataset, parse_dataset                  # noqa: E402
from courier.generator import generate_dataset                           # noqa: E402
from courier.graph import dijkstra                                       # noqa: E402
from courier.knapsack import greedy_knapsack, knapsack_dp                # noqa: E402
from courier.models import Parcel                                        # noqa: E402
from courier.planner import plan_delivery, priority_key                  # noqa: E402
from courier.routing import nearest_neighbor_route                       # noqa: E402
from courier.sorting import merge_sort, quick_sort                       # noqa: E402

SEED = 2026
RESULTS = os.path.join(ROOT, "results")
SAMPLE_FILES = ["tiny_dataset.json", "small_dataset.json",
                "medium_dataset.json", "large_dataset.json"]

Row = Dict[str, object]


def best_of(func: Callable[[], object], repeats: int = 3) -> float:
    """Smallest wall-clock time over several runs, in seconds."""
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        func()
        best = min(best, time.perf_counter() - start)
    return best


def random_parcels(rng: random.Random, n: int) -> List[Parcel]:
    return [Parcel(f"R{i:05d}", rng.randint(5, 120), rng.randint(1, 5),
                   rng.randint(1, 7), 1) for i in range(n)]


def add(rows: List[Row], experiment: str, method: str, size, seconds: float) -> None:
    rows.append({"experiment": experiment, "method": method, "size": size,
                 "seconds": round(seconds, 6)})


# ---------------------------------------------------------------- experiments
def experiment_sorting(rng: random.Random, rows: List[Row]) -> None:
    for n in (1000, 5000, 10000, 25000, 50000, 100000):
        parcels = random_parcels(rng, n)
        add(rows, "sorting", "merge sort", n,
            best_of(lambda: merge_sort(parcels, priority_key)))
        add(rows, "sorting", "quick sort", n,
            best_of(lambda: quick_sort(parcels, priority_key)))
        add(rows, "sorting", "built-in sorted", n,
            best_of(lambda: sorted(parcels, key=priority_key)))


def experiment_knapsack(rng: random.Random, rows: List[Row]) -> None:
    # (a) fixed capacity W = 500 units (50 kg), growing number of parcels n
    for n in (100, 200, 400, 800, 1600, 3200):
        parcels = random_parcels(rng, n)
        add(rows, "knapsack_n", "DP", n, best_of(lambda: knapsack_dp(parcels, 500)))
        add(rows, "knapsack_n", "greedy", n, best_of(lambda: greedy_knapsack(parcels, 500)))
    # (b) fixed n = 500 parcels, growing capacity W
    parcels = random_parcels(rng, 500)
    for capacity in (100, 500, 1000, 2000, 4000, 8000):
        add(rows, "knapsack_w", "DP", capacity,
            best_of(lambda: knapsack_dp(parcels, capacity)))


def experiment_routing(rows: List[Row]) -> Dict[int, int]:
    """Time the nearest-neighbour route for growing numbers of customers.
    Returns {customers: dijkstra runs} for the summary."""
    runs_by_size = {}
    for m in (10, 25, 50, 100, 200, 400):
        ds = parse_dataset(generate_dataset("route", customers=m, num_parcels=0,
                                            capacity_kg=50, seed=SEED + m))
        stops = list(range(1, m + 1))           # visit every customer
        add(rows, "routing", "Dijkstra + nearest neighbour", m,
            best_of(lambda: nearest_neighbor_route(ds.graph, 0, stops)))
        runs_by_size[m] = nearest_neighbor_route(ds.graph, 0, stops).dijkstra_runs
    return runs_by_size


def experiment_pipeline(rows: List[Row]) -> Dict[str, Dict[str, float]]:
    """Per-step timings of the complete pipeline on each sample dataset (best of 3)."""
    breakdown = {}
    for filename in SAMPLE_FILES:
        path = os.path.join(ROOT, "data", filename)
        if not os.path.exists(path):
            continue
        ds = load_dataset(path)
        runs = [plan_delivery(ds).timings for _ in range(3)]
        steps = {step: min(run[step] for run in runs) for step in runs[0]}
        breakdown[f"{ds.name} ({len(ds.parcels)} parcels)"] = steps
        for step, seconds in steps.items():
            add(rows, "pipeline", step, f"{ds.name} ({len(ds.parcels)} parcels)", seconds)
    return breakdown


# ---------------------------------------------------------------- quality
def optimal_tour_length(graph, depot: int, stops: Sequence[int]) -> float:
    """Exact shortest tour by trying every visiting order (use only for <= 8 stops)."""
    nodes = [depot, *stops]
    dist = {u: dijkstra(graph, u)[0] for u in nodes}
    best = float("inf")
    for order in itertools.permutations(stops):
        length = dist[depot][order[0]]
        for a, b in zip(order, order[1:]):
            length += dist[a][b]
        length += dist[order[-1]][depot]
        best = min(best, length)
    return best


def experiment_quality(rng: random.Random) -> List[str]:
    lines = []

    # (1) knapsack: DP is optimal by construction; how often and by how much does greedy lose?
    gaps, worse = [], 0
    for _ in range(30):
        parcels = random_parcels(rng, 100)
        dp_value = knapsack_dp(parcels, 300).total_value
        greedy_value = greedy_knapsack(parcels, 300).total_value
        gaps.append((dp_value - greedy_value) / dp_value * 100)
        worse += greedy_value < dp_value
    lines.append("Knapsack quality (30 random instances, 100 parcels, 30 kg van):")
    lines.append(f"  greedy was suboptimal in {worse} of 30 instances")
    lines.append(f"  average greedy shortfall vs DP: {sum(gaps) / len(gaps):.2f}%  "
                 f"(worst case {max(gaps):.2f}%)")

    # (2) routing: nearest neighbour length divided by the exact optimum (7 customers)
    ratios = []
    for trial in range(20):
        ds = parse_dataset(generate_dataset("quality", customers=7, num_parcels=0,
                                            capacity_kg=10, seed=SEED * 10 + trial))
        stops = list(range(1, 8))
        nn = nearest_neighbor_route(ds.graph, 0, stops).total_distance
        optimum = optimal_tour_length(ds.graph, 0, stops)
        ratios.append(nn / optimum)
    lines.append("")
    lines.append("Route quality (20 random instances, 7 customers, exact optimum by brute force):")
    lines.append(f"  nearest neighbour average length = {sum(ratios) / len(ratios):.3f} x optimum")
    lines.append(f"  worst instance = {max(ratios):.3f} x optimum  "
                 f"(best = {min(ratios):.3f} x optimum)")
    lines.append("  Nearest neighbour is a heuristic: it is fast but not guaranteed optimal.")
    return lines


# ---------------------------------------------------------------- output
def write_csv(rows: List[Row], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["experiment", "method", "size", "seconds"])
        writer.writeheader()
        writer.writerows(rows)


def _series(ax, rows: List[Row], experiment: str, title: str, xlabel: str) -> None:
    subset = [r for r in rows if r["experiment"] == experiment]
    methods = []
    for r in subset:
        if r["method"] not in methods:
            methods.append(r["method"])
    for method in methods:
        points = sorted((r["size"], r["seconds"]) for r in subset if r["method"] == method)
        ax.plot([x for x, _ in points], [y * 1000 for _, y in points], marker="o", label=method)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("milliseconds")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)


def draw_chart(rows: List[Row], path: str) -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")               # draw to a file, no window needed
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, so the chart was skipped "
              "(pip install matplotlib).")
        return False
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    _series(axes[0][0], rows, "sorting", "(a) Sorting time vs number of parcels", "parcels")
    _series(axes[0][1], rows, "knapsack_n", "(b) Knapsack time vs number of parcels (W = 50 kg)",
            "parcels")
    _series(axes[1][0], rows, "knapsack_w", "(c) Knapsack time vs van capacity (n = 500)",
            "capacity (units of 0.1 kg)")
    _series(axes[1][1], rows, "routing", "(d) Route time vs number of customers", "customers")
    fig.suptitle("Mini-Courier Planner - measured runtime (best of 3 runs)")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return True


def main() -> int:
    os.makedirs(RESULTS, exist_ok=True)
    rng = random.Random(SEED)
    rows: List[Row] = []

    print("[1/5] Sorting experiment ...")
    experiment_sorting(rng, rows)
    print("[2/5] Knapsack experiments ...")
    experiment_knapsack(rng, rows)
    print("[3/5] Routing experiment ...")
    runs_by_size = experiment_routing(rows)
    print("[4/5] Pipeline step timings on the sample datasets ...")
    breakdown = experiment_pipeline(rows)
    print("[5/5] Quality experiments (DP vs greedy, nearest neighbour vs optimum) ...")
    quality_lines = experiment_quality(rng)

    summary: List[str] = ["MINI-COURIER PLANNER - BENCHMARK SUMMARY", "=" * 60, ""]
    summary.append("Per-step runtime on the sample datasets (ms, best of 3):")
    for dataset_name, steps in breakdown.items():
        summary.append(f"  {dataset_name}")
        for step, seconds in steps.items():
            summary.append(f"    {step:<48} {seconds * 1000:9.3f}")
        summary.append(f"    {'Total':<48} {sum(steps.values()) * 1000:9.3f}")
    summary.append("")
    summary.append("Dijkstra runs used by nearest neighbour (one per stop, plus the return leg):")
    for m, runs in runs_by_size.items():
        summary.append(f"  {m:>4} customers -> {runs} Dijkstra runs")
    summary.append("")
    summary += quality_lines

    csv_path = os.path.join(RESULTS, "benchmark_results.csv")
    summary_path = os.path.join(RESULTS, "benchmark_summary.txt")
    chart_path = os.path.join(RESULTS, "runtime_chart.png")
    write_csv(rows, csv_path)
    with open(summary_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(summary) + "\n")
    print()
    print("\n".join(summary))
    print()
    if draw_chart(rows, chart_path):
        print(f"Chart saved to {os.path.relpath(chart_path, ROOT)}")
    print(f"Timings saved to {os.path.relpath(csv_path, ROOT)}")
    print(f"Summary saved to {os.path.relpath(summary_path, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
