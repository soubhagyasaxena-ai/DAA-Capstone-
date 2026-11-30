#!/usr/bin/env python3
"""Mini-Courier Planner - command-line entry point.

Runs the full pipeline (sort -> knapsack DP -> Dijkstra -> nearest-neighbour route)
on one dataset, prints the report, runs the correctness checks and saves the report
to results/plan_<dataset>.txt.

Examples
    python main.py                                   # medium sample dataset
    python main.py --data data/tiny_dataset.json --show-dp --compare-greedy
    python main.py --data data/large_dataset.json
"""
from __future__ import annotations

import argparse
import os
import re
import sys

from courier.dataset import load_dataset
from courier.planner import plan_delivery, verify_plan
from courier.report import format_plan

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = os.path.join(ROOT, "data", "medium_dataset.json")
RESULTS_DIR = os.path.join(ROOT, "results")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Mini-Courier Planner: sort parcels, pick a load with dynamic "
                    "programming, and route with Dijkstra + nearest neighbour.")
    parser.add_argument("--data", default=DEFAULT_DATA,
                        help="path to a dataset JSON file (default: data/medium_dataset.json)")
    parser.add_argument("--show-dp", action="store_true",
                        help="print the DP table (works for small datasets such as tiny)")
    parser.add_argument("--compare-greedy", action="store_true",
                        help="also run the greedy baseline and compare it with the DP")
    parser.add_argument("--no-save", action="store_true",
                        help="do not write results/plan_<dataset>.txt")
    args = parser.parse_args(argv)

    try:
        dataset = load_dataset(args.data)
    except FileNotFoundError:
        print(f"Dataset not found: {args.data}")
        print("Tip: create one with  python generate_data.py  or pass a valid --data path.")
        return 1
    except (ValueError, KeyError, TypeError) as exc:
        print(f"Dataset is invalid: {exc}")
        return 1

    result = plan_delivery(dataset)
    checks = verify_plan(result)
    text = format_plan(result, checks, show_dp=args.show_dp, compare_greedy=args.compare_greedy)
    print(text)

    if not args.no_save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", dataset.name) or "dataset"
        path = os.path.join(RESULTS_DIR, f"plan_{safe_name}.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        print(f"Saved report to {os.path.relpath(path, ROOT)}")

    return 0 if all(passed for passed, _, _ in checks) else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:      # output was piped into head/less and closed early
        sys.exit(0)
