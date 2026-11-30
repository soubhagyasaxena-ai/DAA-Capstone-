#!/usr/bin/env python3
"""Generate a random delivery dataset (repeatable thanks to --seed).

Examples
    python generate_data.py --name demo --customers 40 --parcels 120 --capacity 30 --seed 7
    python generate_data.py --name big --customers 200 --parcels 800 --capacity 60
The file is written to data/<name>_dataset.json unless --out is given.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from courier.generator import generate_dataset

ROOT = os.path.dirname(os.path.abspath(__file__))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate a random courier dataset.")
    parser.add_argument("--name", default="generated", help="dataset name")
    parser.add_argument("--customers", type=int, default=30, help="number of customers (>= 1)")
    parser.add_argument("--parcels", type=int, default=80, help="number of parcels (>= 0)")
    parser.add_argument("--capacity", type=float, default=30.0, help="van capacity in kg")
    parser.add_argument("--seed", type=int, default=1, help="random seed (same seed = same data)")
    parser.add_argument("--out", default=None, help="output file (default data/<name>_dataset.json)")
    args = parser.parse_args(argv)

    if args.customers < 1:
        parser.error("--customers must be at least 1")
    if args.parcels < 0:
        parser.error("--parcels cannot be negative")
    if args.capacity <= 0:
        parser.error("--capacity must be positive")

    raw = generate_dataset(name=args.name, customers=args.customers,
                           num_parcels=args.parcels, capacity_kg=args.capacity, seed=args.seed)
    out_path = args.out or os.path.join(ROOT, "data", f"{args.name}_dataset.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(raw, handle, indent=2)
    print(f"Wrote {len(raw['parcels'])} parcels, {args.customers} customers and "
          f"{len(raw['edges'])} roads to {os.path.relpath(out_path, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
