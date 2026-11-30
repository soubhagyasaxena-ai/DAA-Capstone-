# Mini-Courier Planner

A Python prototype that plans one courier trip. It sorts waiting parcels by urgency, chooses
the load that fits the van using dynamic programming, and builds a delivery route with
Dijkstra's shortest paths and a nearest-neighbour TSP approximation.

Built for the Design & Analysis of Algorithms capstone (ETCCDA302). The full write-up is in
`docs/CAPSTONE_REPORT.md`.

## 1. Requirements

- Python 3.8 or newer (tested with Python 3.12)
- No third-party packages are needed to run the planner or the tests
- `matplotlib` is optional and is used only to draw the runtime chart

## 2. Setup

Open a terminal in the project folder (the folder that contains `main.py`).

```bash
# optional but recommended: a virtual environment
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt      # installs matplotlib only (for the chart)
```

On Windows, use `py` in place of `python` if `python` is not recognised.

## 3. Run the program

| Command | What it does |
|---|---|
| `python main.py` | Runs the planner on the medium sample dataset |
| `python main.py --data data/tiny_dataset.json --show-dp --compare-greedy` | Hand-checkable example, prints the DP table and the greedy comparison |
| `python main.py --data data/large_dataset.json` | Runs the planner on 400 parcels and 120 customers |
| `python main.py --data PATH --no-save` | Prints the report without writing a file |

Every run prints five sections: the priority queue, the packing plan, the delivery route, six
correctness checks and the runtime of each step. The report is also saved to
`results/plan_<dataset>.txt`. The program exits with code 0 when every check passes.

## 4. Run the tests

```bash
python -m unittest discover -s tests -v
```

There are 20 tests. They compare each algorithm with an independent reference: the merge sort
with `sorted()`, the knapsack DP with exhaustive search, Dijkstra with Floyd-Warshall, and the
route with a hand-computed answer.

## 5. Generate a new dataset

```bash
python generate_data.py --name unseen --customers 40 --parcels 120 --capacity 30 --seed 7
python main.py --data data/unseen_dataset.json
```

The same seed always gives the same dataset. Options: `--customers` (at least 1), `--parcels`,
`--capacity` (van limit in kg), `--seed` and `--out` (output path).

## 6. Run the benchmark (Phase 4)

```bash
python benchmark.py
```

This takes about 10 seconds. It writes:

- `results/benchmark_results.csv`: every timing measurement
- `results/benchmark_summary.txt`: per-step timings, Dijkstra run counts and quality results
- `results/runtime_chart.png`: four-panel runtime chart (needs matplotlib)

Each timing is the best of three runs. Your numbers will differ from those in the report, but
the shape of the curves should match.

## 7. Input format

Each dataset is a JSON file with this layout:

```json
{
  "name": "tiny",
  "description": "optional text",
  "vehicle_capacity_kg": 3.0,
  "depot": 0,
  "nodes":   [{"id": 0, "name": "Depot"}, {"id": 1, "name": "Customer 1"}],
  "edges":   [{"u": 0, "v": 1, "km": 2.0}],
  "parcels": [{"id": "P01", "weight_kg": 1.0, "priority": 3,
               "deadline_day": 6, "destination": 1}]
}
```

- Node ids must be 0, 1, 2 … with no gaps. Node 0 is the depot and must be listed.
- Each edge is an undirected road with a length in kilometres (zero or more).
- `priority` is 1 to 5, where 5 is urgent. `deadline_day` is 1 to 7, where 1 means today.
- `destination` must be a customer node (1 or more), not the depot.
- Weights are rounded to 0.1 kg. A warning is printed if rounding changes a value.
- A parcel heavier than the van is accepted, but the warning says it can never be loaded.

Invalid files are rejected with a message that names the problem, for example
`Dataset is invalid: P07: priority must be between 1 and 5`.

## 8. Project layout

```
courier-planner/
├── main.py               run the full pipeline and print the report
├── generate_data.py      create random datasets (fixed seed)
├── benchmark.py          Phase 4 experiments, CSV, summary and chart
├── requirements.txt      matplotlib (optional)
├── courier/
│   ├── models.py         Parcel and constants
│   ├── sorting.py        merge sort (used), quick sort (comparison)
│   ├── knapsack.py       0/1 knapsack DP, greedy baseline, brute force
│   ├── graph.py          graph (adjacency list), Dijkstra, path rebuilding
│   ├── routing.py        nearest-neighbour route
│   ├── dataset.py        JSON loading and validation
│   ├── generator.py      random city and parcel generator
│   ├── planner.py        pipeline and correctness checks
│   └── report.py         console report
├── tests/test_algorithms.py
├── data/                 tiny, small, medium and large sample datasets
├── results/              saved plans, benchmark output and chart
└── docs/CAPSTONE_REPORT.md
```

## 9. Troubleshooting

- **`python` is not recognised (Windows):** use `py main.py`, or reinstall Python with the
  "Add to PATH" option ticked.
- **Chart not created:** install matplotlib with `pip install matplotlib`. Everything else
  works without it.
- **`ModuleNotFoundError: courier`:** run the commands from the project folder, the one that
  contains `main.py`.
