---
title: "Mini-Courier Planner"
subtitle: "Capstone Assignment: Design and Analysis of Algorithms (ETCCDA302)"
---

| Item | Details |
|---|---|
| Institution | K.R. Mangalam University, Gurugram, Haryana |
| Programme | B.Tech CSE & Specializations |
| Course | Design & Analysis of Algorithms (ETCCDA302) |
| Faculty | Dr. Shweta Agarwal |
| Student name / roll number | ____________________ / ____________________ |
| Language and tools | Python 3.8 or newer (tested with 3.12); standard library only; matplotlib optional (for the chart) |
| Code location | Project folder `courier-planner/` (submitted as a zip file or as a GitHub repository) |

# 1. Phase 1: Problem Design and Planning

## 1.1 Problem statement

A courier van leaves the depot with a set of parcels. Each parcel has a weight, a priority set by the sender, and a deadline. Each parcel must be delivered to one customer, and the customers sit on a road network. The planner has to decide three things in order. First, it must rank the waiting parcels by urgency. Second, it must choose the subset of parcels that fits in the van and gives the greatest delivered value. Third, it must produce a short route that visits the customers of the chosen parcels and returns to the depot.

## 1.2 Assumptions

The model is deliberately simple so that every algorithm can be explained and checked. There is one van and one trip, and parcels that are not loaded wait for a later trip. The van capacity is given in kilograms, and parcel weights are stored in units of 0.1 kg so that the knapsack table can be indexed by integers. The value of a parcel is urgency-weighted: value = priority × (8 − deadline_day), which gives a multiplier of 7 for a parcel due today and 1 for a parcel due on day 7. The road network is undirected, road lengths are positive, and the cost being minimised is distance in kilometres (travel time is ignored). Several parcels may share one customer, and a customer may be visited once per trip.

## 1.3 Data design

The planner reads one JSON file per dataset. Each parcel carries the attributes below.

| Field | Type | Allowed values | Meaning |
|---|---|---|---|
| `id` | text | unique | Parcel identifier, e.g. `P0007` |
| `weight_kg` | number | above 0 (0.1 kg resolution) | Physical weight |
| `priority` | integer | 1 to 5 | Sender's urgency rating (5 = urgent) |
| `deadline_day` | integer | 1 to 7 | Latest acceptable delivery day (1 = today) |
| `destination` | integer | 1 to N−1 | Node id of the customer receiving the parcel |

The road network is stored in two lists. The `nodes` list gives every location an integer id, where node 0 is always the depot and nodes 1 to N−1 are customers. The `edges` list gives every road segment as a pair of node ids together with its length in kilometres. The van capacity is given as `vehicle_capacity_kg`. A short example is shown below.

```json
{
  "vehicle_capacity_kg": 3.0,
  "depot": 0,
  "nodes": [{"id": 0, "name": "Depot"}, {"id": 1, "name": "Customer 1"}],
  "edges": [{"u": 0, "v": 1, "km": 2.0}],
  "parcels": [{"id": "P01", "weight_kg": 1.0, "priority": 3,
               "deadline_day": 6, "destination": 1}]
}
```

The parser checks every value and rejects malformed input with a message that names the problem, for example "P07: priority must be between 1 and 5". A parcel heavier than the van is accepted but flagged with a warning, because the planner can never load it.

## 1.4 Algorithm selection and justification

Each stage of the planner was chosen by comparing it with realistic alternatives. The table below summarises the choices. The reasons are given in the paragraphs that follow it.

| Stage | Chosen algorithm | Alternatives considered | Main reason | Complexity |
|---|---|---|---|---|
| Parcel ordering | Merge sort on (deadline, −priority) | Quick sort, heap sort, built-in `sorted` | Guaranteed O(n log n) and stable | O(n log n) time, O(n) space |
| Packing | 0/1 knapsack by dynamic programming | Greedy by value per kg, exhaustive search | Optimal; exhaustive search is 2ⁿ | O(nW) time and space |
| Shortest paths | Dijkstra with a binary heap | Bellman-Ford, Floyd-Warshall, A* | All road lengths are non-negative; sparse graph | O((V + E) log V) per source |
| Route | Nearest-neighbour heuristic for TSP | Exact TSP (Held-Karp), MST doubling, Christofides | Fast enough for hundreds of stops; the assignment asks for it | O(m · (V + E) log V) |

**Ordering.** Merge sort was chosen over quick sort because a dispatcher needs a predictable ordering. Merge sort never degrades to quadratic time, and it is stable, which means parcels with the same deadline and priority keep their arrival order, so the queue is fair. Quick sort is faster in plain Python on random data, but its worst case is O(n²) and it is not stable. Both are implemented, and the benchmark in Section 3 compares them.

**Packing.** The packing problem is a 0/1 knapsack: each parcel is either loaded or not. Greedy selection by value per kilogram is fast, but it is not always optimal. A concrete counterexample is given in Section 2.2. Exhaustive search is optimal but needs 2ⁿ steps, which is hopeless for 60 parcels. Dynamic programming gives an optimal answer in O(nW) time. This is "pseudo-polynomial", meaning it depends on the numeric value of the capacity. It is an excellent fit for a van, because W is only a few hundred units when weights are measured in 0.1 kg.

**Shortest paths.** Road lengths are never negative, so Dijkstra's algorithm applies. It is the standard choice for single-source shortest paths on sparse graphs. Bellman-Ford handles negative weights, which are not needed here, and it is slower. Floyd-Warshall computes all pairs in O(V³), which is more work than the route needs. A* could speed up Dijkstra with a straight-line heuristic, but its guarantees depend on the heuristic being admissible, and it adds complexity without changing the result. The implementation rejects negative road lengths outright.

**Route.** The travelling-salesman problem is NP-hard, so exact solutions are only practical for about 15 stops. The nearest-neighbour heuristic is simple and runs quickly. It does not guarantee the shortest tour, and Section 3.3 measures how far it falls short on small instances. The implementation runs one Dijkstra search from the current stop at every step, because a single search returns the distance to every other node at once.

## 1.5 How the algorithms work together

The four stages form a pipeline in which each stage narrows the problem for the next one.

```
  parcels.json
       |
       v
  [1] merge sort by (deadline ascending, priority descending)
       |   output: priority queue of all waiting parcels
       v
  [2] 0/1 knapsack DP with capacity = van load limit (in 0.1 kg units)
       |   output: chosen parcels -> set of customer stops
       v
  [3] Dijkstra from the current location (one run per stop)
       |   output: distance to every node and the road path to each one
       v
  [4] nearest-neighbour TSP over the stops, returning to the depot
       |   output: ordered route with total length in km
       v
  report: queue, packing plan, route, correctness checks, timings
```

The order of the stages has a reason. Sorting comes first so that the queue shown to the dispatcher is in urgency order, and so that the greedy baseline and the tie-breaking behave consistently. The optimal total value found by the DP does not depend on this order, and the report says so openly. The DP runs before routing because only the customers of the chosen parcels need to be visited. Dropping unloaded parcels from the route is what keeps the drive short. Dijkstra sits inside step 4 because the nearest-neighbour rule needs the road distance from the current stop to every remaining stop.

## 1.6 Graph format

The road network is stored as an **adjacency list**: for each node there is a list of (neighbour, length) pairs. The network is sparse, because each customer connects to only a few nearby customers, so an adjacency list needs O(V + E) memory. An adjacency matrix would need O(V²) memory, most of it empty, and would make each Dijkstra step slower because it scans many zeros. Each road is stored in both directions because the roads are undirected. The sample generator creates the network so that each customer is linked to its four nearest neighbours and a minimum spanning tree is added to guarantee that every location is reachable from the depot.

# 2. Phases 2 and 3: Implementation

## 2.1 Project structure

```
courier-planner/
├── main.py              command-line entry point (runs the whole pipeline)
├── generate_data.py     creates random datasets with a fixed seed
├── benchmark.py         Phase 4 experiments, CSV, summary and chart
├── courier/
│   ├── models.py        Parcel class and constants
│   ├── sorting.py       merge sort (used) and quick sort (comparison)
│   ├── knapsack.py      DP knapsack, greedy baseline, brute-force checker
│   ├── graph.py         Graph class, Dijkstra, path reconstruction
│   ├── routing.py       nearest-neighbour route
│   ├── dataset.py       JSON loading and validation
│   ├── generator.py     random city and parcel generator
│   ├── planner.py       the integrated pipeline and correctness checks
│   └── report.py        console and text report
├── tests/test_algorithms.py   20 unit tests
├── data/                tiny, small, medium and large sample datasets
├── results/             saved plans, benchmark CSV, summary and chart
└── docs/CAPSTONE_REPORT.md    this report
```

## 2.2 Phase 2: Package prioritisation and box filling

**Merge sort.** The sort works by divide and conquer. The list is split in half, each half is sorted recursively, and the two sorted halves are merged by repeatedly taking the smaller front element. The key is the tuple (deadline_day, −priority), so comparing two keys sorts by deadline first and by priority second, with the higher priority first. Because the merge takes the left element whenever the keys are equal, equal parcels keep their original order. The recurrence is T(n) = 2T(n/2) + O(n), which solves to O(n log n).

**Knapsack dynamic programming.** Let dp[i][w] be the best total value achievable using only the first i parcels when w units of capacity are free. The recurrence is:

- dp[0][w] = 0 for every w (no parcels, no value);
- dp[i][w] = dp[i−1][w] if parcel i is heavier than w;
- dp[i][w] = max(dp[i−1][w], value_i + dp[i−1][w − weight_i]) otherwise.

Each cell is decided by one of two options: leave parcel i behind, or load it and use the remaining space. The answer is dp[n][W]. The table has (n + 1)(W + 1) cells, so the time and space are both O(nW).

**Backtracking.** The chosen parcels are recovered by walking back from dp[n][W]. If dp[i][w] differs from dp[i−1][w], then parcel i must have been loaded, so it is added to the selection and its weight is subtracted from w. If the two values are equal, parcel i was not needed.

**Worked example (tiny dataset).** The tiny dataset has a 3.0 kg van, which is 30 units, and four parcels. P01 weighs 10 units and has value 6. P02 weighs 20 units and has value 10. P03 weighs 16 units and has value 9. P04 weighs 8 units and has value 35, because it is due on day 1 with priority 5. The full table has 31 columns, which is too wide for a printed page. Table 2.1 therefore shows the columns that the trace uses (w = 10 and w = 30) together with the columns where the values change. The complete table is printed by `python main.py --data data/tiny_dataset.json --show-dp`.

| Row (parcel, weight, value) | w = 0 | w = 2 | w = 8 | w = 10 | w = 16 | w = 18 | w = 24 | w = 28 | w = 30 |
|---|---|---|---|---|---|---|---|---|---|
| 0 (no parcels) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1: P04 (8 units, value 35) | 0 | 0 | 35 | 35 | 35 | 35 | 35 | 35 | 35 |
| 2: P03 (16 units, value 9) | 0 | 0 | 35 | 35 | 35 | 35 | 44 | 44 | 44 |
| 3: P02 (20 units, value 10) | 0 | 0 | 35 | 35 | 35 | 35 | 44 | 45 | 45 |
| 4: P01 (10 units, value 6) | 0 | 0 | 35 | 35 | 35 | 41 | 44 | 45 | 45 |

*Table 2.1. Selected cells of the DP table for the tiny dataset (capacity 30 units).*

The answer is dp[4][30] = 45. To trace the choice, start at the bottom right. Row 4 and row 3 both hold 45 in column 30, so P01 is not loaded. Row 3 holds 45 while row 2 holds 44, so P02 is loaded, and the remaining capacity becomes 30 − 20 = 10. Column 10 is 35 in both row 2 and row 1, so P03 is not loaded. Row 1 holds 35 while row 0 holds 0, so P04 is loaded, and the remaining capacity becomes 10 − 8 = 2. The chosen set is {P04, P02}, with weight 28 units (2.8 kg) and value 45.

**Greedy comparison.** Greedy selection takes parcels in order of value per kilogram. P04 has density 35/8 = 4.4, P01 has 6/10 = 0.6, P03 has 9/16 = 0.56, and P02 has 10/20 = 0.5. Greedy takes P04 and then P01, which gives a total of 35 + 6 = 41 with 18 units used. P03 and P02 no longer fit. The DP's answer of 45 beats greedy's 41, which is the reason the DP is used. The program prints this comparison with the flag `--compare-greedy`.

## 2.3 Phase 3: Customer graph, Dijkstra and the delivery route

**Dijkstra's algorithm.** The algorithm keeps a table of tentative distances and a priority queue ordered by distance. It repeatedly removes the closest unprocessed node and relaxes its edges: whenever the distance through the current node is shorter than the known distance to a neighbour, that distance is updated and the node's predecessor is recorded. The implementation uses Python's `heapq`, and it skips stale heap entries when they are popped (lazy deletion). This costs O((V + E) log V). The predecessor table is used to rebuild the actual road path, so the program can print every node on each leg of the journey.

**Nearest-neighbour route.** Starting at the depot, the algorithm runs Dijkstra from the current stop, finds the closest unvisited customer, travels along the shortest road path to that customer, and repeats. When no customers remain, it returns to the depot. One Dijkstra run per stop is needed, plus one for the return, so a route through m customers costs m + 1 runs.

**Trace on the tiny graph.** The tiny road network has four nodes and six roads: 0–1 (2.0 km), 0–2 (4.0 km), 1–2 (1.5 km), 1–3 (4.0 km), 2–3 (2.5 km) and 0–3 (5.0 km). The chosen customers are 1 and 2. Dijkstra from the depot settles nodes in the order 0, 1, 2, 3. Node 1 is reached at 2.0 km. Node 2 is first reached directly at 4.0 km, but the path through node 1 costs 2.0 + 1.5 = 3.5 km, so the shorter path is used and node 2's predecessor becomes node 1. The table below traces the route.

| Step | Current location | Remaining customers and distances | Chosen | Road path |
|---|---|---|---|---|
| 1 | Depot (0) | Customer 1: 2.0 km; Customer 2: 3.5 km | Customer 1 | 0 → 1 |
| 2 | Customer 1 | Customer 2: 1.5 km | Customer 2 | 1 → 2 |
| 3 | Customer 2 | Return to depot: 3.5 km (direct road is 4.0 km) | Depot | 2 → 1 → 0 |

The total length is 2.0 + 1.5 + 3.5 = 7.0 km, and the full node sequence is 0 → 1 → 2 → 1 → 0. Node 1 is passed through twice, once as a customer and once on the return road, which is correct because the van really does drive through it. The program output matches this trace exactly.

**Route output.** The complete tiny run, as printed by the program, is:

```
MINI-COURIER PLANNER  |  dataset: tiny
Hand-checkable example: 4 parcels, 3.0 kg van, 3 customers.
Van capacity: 3.0 kg | parcels waiting: 4 | customers: 3 | road segments: 6

[1] PRIORITY QUEUE  (merge sort: deadline ascending, then priority descending)
 Top 10 parcels:
 #  Parcel  Deadline  Priority  Weight kg  Value  Customer
 -  ------  --------  --------  ---------  -----  ---------------------
 1  P04     day 1     5         0.8        35     Customer 1 (Hill Rd)
 2  P03     day 5     3         1.6        9      Customer 3 (Mill Ln)
 3  P02     day 6     5         2.0        10     Customer 2 (Lake Ave)
 4  P01     day 6     3         1.0        6      Customer 1 (Hill Rd)

[2] PACKING PLAN  (0/1 knapsack, dynamic programming)
 Loaded 2 of 4 parcels | load 2.8 / 3.0 kg | total value 45
 #  Parcel  Weight kg  Load kg  Priority  Deadline  Value  Customer
 -  ------  ---------  -------  --------  --------  -----  ---------------------
 1  P04     0.8        0.8      5         day 1     35     Customer 1 (Hill Rd)
 2  P02     2.0        2.8      5         day 6     10     Customer 2 (Lake Ave)
 Left for a later trip: 2 parcels (2.6 kg)
 Chosen parcels: P04, P02
 Greedy baseline (highest value per kg first): value 41, load 1.8 kg, 2 parcels
 The DP is better than greedy by 4 value points.

[3] DELIVERY ROUTE  (Dijkstra shortest paths + nearest-neighbour TSP)
 Full path driven (node ids from the dataset, 0 = depot):
 0 -> 1 -> 2 -> 1 -> 0
 Legs (shortest road path between consecutive stops):
   Depot -> Customer 1 (Hill Rd): 2.00 km (direct)
   Customer 1 (Hill Rd) -> Customer 2 (Lake Ave): 1.50 km (direct)
   Customer 2 (Lake Ave) -> Depot: 3.50 km via Customer 1 (Hill Rd)
 Route length: 7.00 km | customers visited: 2 | Dijkstra runs: 3

[4] CORRECTNESS CHECKS
   [PASS] Load fits in the van (2.8 kg of 3.0 kg)
   [PASS] DP value equals the sum of chosen parcel values (value 45)
   [PASS] Every chosen customer is visited exactly once (2 customers)
   [PASS] Route starts and ends at the depot (5 nodes in the full path)
   [PASS] Every step of the path follows a real road (4 road segments)
   [PASS] Route length equals the sum of its road lengths (7.00 km)
```

# 3. Phase 4: Performance Testing and Optimisation

## 3.1 Test strategy

Testing is organised around one principle: every algorithm is checked against an independent reference, so the expected answer does not come from the code being tested. The unit test suite contains 20 tests, and all of them pass. The command is `python -m unittest discover -s tests -v`.

| Test group | Tests | What is verified | Reference used |
|---|---|---|---|
| Sorting | 4 | Merge sort and quick sort match `sorted()` on 80 list sizes; merge sort is stable; the parcel queue order is correct | Built-in `sorted()` |
| Knapsack | 3 | DP equals the brute-force optimum on 300 random instances; DP beats greedy on a counterexample; edge cases (no parcels, zero capacity) | Exhaustive search over all subsets |
| Graph | 3 | Dijkstra distances match on 40 random graphs; a path's cost equals the sum of its roads; negative road lengths are rejected | Floyd-Warshall |
| Routing | 3 | Tiny route equals the hand-computed 0 → 1 → 2 → 1 → 0 (7.0 km); each stop visited once; legs connect; empty route | Hand calculation |
| Dataset validation | 4 | Valid input parses; out-of-range priority, deadline and destination are rejected; node ids with gaps are rejected; overweight parcels produce a warning | Specified rules |
| Pipeline | 3 | Tiny plan selects {P04, P02} with value 45; the DP is optimal and greedy is not on the tiny case; a random 60-parcel dataset passes every check | Brute force and hand calculation |

Beyond the unit tests, every run of `main.py` verifies its own output with six independent checks, shown in part [4] of the printed report: the load fits the van; the DP value equals the sum of the chosen values; each chosen customer is visited exactly once; the route starts and ends at the depot; each step follows a real road; and the route length equals the sum of the road lengths. The tests and the run-time checks are different in kind. The tests compare algorithms against trusted references, while the run-time checks confirm that a particular output is internally consistent.

The sample datasets were chosen to cover small and large inputs. The table below shows the outcome of each one.

| Dataset | Parcels | Customers | Roads | Loaded | Load (kg) | Value | Route (km) | Checks |
|---|---|---|---|---|---|---|---|---|
| tiny (hand-made) | 4 | 3 | 6 | 2 | 2.8 of 3.0 | 45 | 7.00 | 6 of 6 pass |
| small | 15 | 8 | 25 | 6 | 15.0 of 15.0 | 84 | 38.35 | 6 of 6 pass |
| medium | 60 | 25 | 65 | 14 | 39.7 of 40.0 | 204 | 80.45 | 6 of 6 pass |
| large | 400 | 120 | 295 | 42 | 60.0 of 60.0 | 758 | 165.95 | 6 of 6 pass |

The tiny dataset is small enough to check by hand and is the basis of the trace in Section 2. The large dataset tests the planner at realistic scale, with a 400-parcel queue and 35 customers on one route.

## 3.2 Runtime results

Each step of the pipeline was timed on the four sample datasets, using the best of three runs to reduce noise. The times below were measured on the development machine and are given in milliseconds.

| Dataset | Sort (merge) | Pick (DP) | Route (Dijkstra + NN) | Total |
|---|---|---|---|---|
| tiny (4 parcels) | 0.003 | 0.007 | 0.008 | 0.018 |
| small (15 parcels) | 0.013 | 0.065 | 0.017 | 0.095 |
| medium (60 parcels) | 0.068 | 0.870 | 0.112 | 1.049 |
| large (400 parcels) | 0.634 | 10.307 | 1.784 | 12.725 |

The DP dominates the pipeline on every dataset, which is the expected behaviour for an O(nW) algorithm. The scaling experiments measure each algorithm alone, over a range of sizes.

**Sorting (milliseconds).**

| Parcels | Merge sort | Quick sort | Built-in `sorted` |
|---|---|---|---|
| 1,000 | 2.96 | 1.02 | 0.17 |
| 5,000 | 10.23 | 4.85 | 1.04 |
| 10,000 | 23.45 | 9.75 | 2.34 |
| 25,000 | 66.30 | 26.45 | 6.49 |
| 50,000 | 151.21 | 61.92 | 13.68 |
| 100,000 | 336.16 | 140.75 | 29.12 |

**Knapsack with W fixed at 50 kg (milliseconds).**

| Parcels (n) | DP | Greedy |
|---|---|---|
| 100 | 1.99 | 0.02 |
| 200 | 4.02 | 0.03 |
| 400 | 8.31 | 0.07 |
| 800 | 18.60 | 0.16 |
| 1,600 | 37.98 | 0.31 |
| 3,200 | 77.94 | 0.70 |

**Knapsack with n fixed at 500 parcels (milliseconds).**

| Capacity (units of 0.1 kg) | DP |
|---|---|
| 100 | 1.28 |
| 500 | 10.66 |
| 1,000 | 26.66 |
| 2,000 | 55.08 |
| 4,000 | 117.17 |
| 8,000 | 244.69 |

**Routing (milliseconds, every customer visited).**

| Customers | Dijkstra runs | Time |
|---|---|---|
| 10 | 11 | 0.05 |
| 25 | 26 | 0.29 |
| 50 | 51 | 1.08 |
| 100 | 101 | 4.36 |
| 200 | 201 | 17.68 |
| 400 | 401 | 78.31 |

The four-panel chart below was drawn by the benchmark script from the same measurements.

![Runtime of each algorithm as the input grows (best of three runs). Panels: (a) sorting, (b) knapsack versus number of parcels, (c) knapsack versus capacity, (d) routing versus number of customers.](../results/runtime_chart.png)

## 3.3 Analysis of the results

**Why merge sort is slower than quick sort here.** Both algorithms are O(n log n) on random data, so their growth rates are the same. The difference is a constant factor. The implementation of merge sort in this project is recursive, slices the list at every level, and performs its merge with an explicit index loop in Python. The quick sort builds its partitions with list comprehensions, which the interpreter runs faster. The built-in `sorted` is implemented in C. At 100,000 parcels it is about five times faster than quick sort and about eleven times faster than merge sort. This result should not be read as "quick sort is better". Quick sort's worst case is O(n²) on adversarial input, and it is not stable. Merge sort keeps its O(n log n) guarantee and its stability, and those are what the courier queue requires. The measurements confirm the growth rate: doubling n from 50,000 to 100,000 raises merge sort's time by a factor of 2.2, close to the 2.1 predicted by n log n.

**Knapsack scaling.** The DP's time is linear in the number of parcels (doubling n roughly doubles the time) and linear in the capacity (doubling W roughly doubles the time). Both match the O(nW) analysis. Greedy is roughly a hundred times faster, because it only sorts the parcels once. The greedy baseline is useful for comparison, but it is not guaranteed to be optimal. On the benchmark's 30 random instances with 100 parcels, greedy was suboptimal in 17 cases, falling short by 0.43% on average and by 2.16% in the worst case. The tiny dataset shows a larger gap of about 9%, which is why the DP is kept.

**Routing scaling.** Each stop requires one Dijkstra run, and each run costs O((V + E) log V). The road network is sparse, so E grows in proportion to V, and the total cost is about O(m² log m) for m stops. The measurements confirm this: doubling the customers from 200 to 400 multiplies the time by 4.4, which is close to the factor of 4 from a quadratic model.

**Route quality.** On 20 random instances with seven customers, the exact optimum was found by trying all 5,040 visiting orders. The nearest-neighbour route averaged 1.078 times the optimum, with a best case of exactly the optimum and a worst case of 1.287 times it. The heuristic is therefore usually within about 8% on these instances, and it is always fast. Its worst case is known to grow with the logarithm of the number of stops (Rosenkrantz, Stearns and Lewis, 1977), so the gap can widen on very large inputs.

## 3.4 Optimisation comments

**Dijkstra with a heap instead of a linear scan.** The implementation uses a binary heap, which costs O((V + E) log V). A simpler version that scans every unsettled node to find the next minimum costs O(V²) per run, which becomes noticeable on larger maps. The heap version handled a 400-customer route in about 78 ms.

**Caching the distance matrix.** The route makes m + 1 Dijkstra runs, and it is the same set of distances every time the same customers are visited. If several trips are planned for the same map, computing the distances once between all pairs of stops and reusing them would avoid repeating the work. This trades memory of O(m²) for time.

**Vectorising the DP.** Each row of the DP is computed by a Python loop. Replacing that loop with a NumPy vector operation, which shifts the previous row by the parcel's weight and takes the element-wise maximum, would run the inner step in compiled code. The backtracking can stay the same. This is the most effective single optimisation for the large dataset, where the DP takes 81% of the total time.

**Shrinking the DP memory.** The full table holds (n + 1)(W + 1) integers. For the backtracking step it is possible to keep only one decision bit per cell, which uses much less memory, or to use Hirschberg's divide-and-conquer method. These matter only for very large capacities.

**Improving the route with 2-opt.** The nearest-neighbour tour can be shortened afterwards by repeatedly reversing a segment of the tour whenever that reduces the total length. This 2-opt step is cheap, typically brings the tour within a few percent of optimal, and would not change the planner's structure.

**Handling several trips.** The current planner packs one trip. A real courier would repeat the pipeline on the parcels that were left behind, which turns the single knapsack into a sequence of knapsacks. Parcels with deadline day 1 that do not fit should be reserved first, before the DP runs on the remainder. Section 5 returns to this point.

# 4. Phase 5: Results, Demonstration and Documentation

## 4.1 Reading a larger result

The medium dataset has 60 parcels for 40 kg of capacity. The planner loads 14 parcels, uses 39.7 kg of the 40.0 kg, and delivers value 204 along a route of 80.45 km through 10 customers. The report also shows a warning: six parcels due today did not fit. The DP maximises total value, not the number of urgent parcels, so a heavy urgent parcel can lose to several lighter ones. This is a real trade-off in courier planning, and the program makes it visible rather than hiding it. The dispatcher can then send a second van for the urgent parcels. Section 5 discusses how a future version could reserve urgent parcels before the DP runs.

## 4.2 Documentation and execution steps

The README.md file in the project folder gives the full execution steps, which are summarised here. The planner needs Python 3.8 or newer and no third-party packages. The chart needs matplotlib, which is installed with `pip install matplotlib`.

1. Run the planner on the tiny example: `python main.py --data data/tiny_dataset.json --show-dp --compare-greedy`.
2. Run the planner on the default medium dataset: `python main.py`.
3. Run the unit tests: `python -m unittest discover -s tests -v`.
4. Generate a new dataset, such as an unseen one: `python generate_data.py --name unseen --customers 40 --parcels 120 --capacity 30 --seed 7`, and then run `python main.py --data data/unseen_dataset.json`.
5. Run the benchmark: `python benchmark.py`. It writes the CSV, the summary and the chart into the results folder.

Each run saves its report to the results folder, so the output can be submitted as evidence along with the screenshots.

## 4.3 Preparation for the viva

The table below lists questions that the demonstration may raise, with short answers that refer to the code.

| Question | Answer |
|---|---|
| Why merge sort rather than quick sort? | Merge sort is O(n log n) in the worst case and stable, so equal parcels keep their order. Quick sort is O(n²) in the worst case and unstable, even though it can be faster in practice. |
| Why is the knapsack called pseudo-polynomial? | Its time is O(nW), which depends on the numeric size of the capacity, not on its number of digits. With W = 400 units it is cheap; with W in the billions it would not be. |
| Why does the DP table have n + 1 rows? | Row 0 is the base case, with no parcels and value 0, so the recurrence has a starting point. |
| How are the chosen parcels recovered? | By backtracking. If dp[i][w] differs from dp[i−1][w], parcel i was loaded, and its weight is subtracted from w. |
| Why can Dijkstra not handle negative roads? | A node that has been settled might later be improved through a negative road, which breaks the rule that the closest unsettled node is final. The code rejects negative lengths. |
| Is the nearest-neighbour route optimal? | No. It is a greedy heuristic. On the test instances it averaged 1.078 times the optimum. |
| What is the complexity of the whole program? | O(n log n + nW + m² log m), where n is the number of parcels, W the capacity in units and m the number of stops. |
| How do you know the DP is correct? | The tests compare it with exhaustive search on 300 random instances, and the run-time checks confirm that the value equals the sum of the loaded parcels. |
| Why is the value priority × (8 − deadline)? | It gives urgent and high-priority parcels a larger weight in the optimisation. Any function that rises with urgency would work; this one is simple and always a whole number. |
| Why run Dijkstra from each stop? | The nearest-neighbour rule needs the distance from the current stop to all the remaining stops. One Dijkstra run returns all of them. |
| Can you run an unseen dataset? | Yes. Either generate one with `generate_data.py` using a new seed, or write a JSON file that follows the schema in Section 1.3. |

# 5. Limitations and Future Work

The planner makes several simplifications, and each one is a deliberate choice rather than an oversight. It plans a single trip, so parcels that are left behind are reported but not scheduled. It does not reserve urgent parcels before optimising, which is the reason for the warnings shown in Section 4.1. The road network is synthetic: road lengths are the straight-line distance multiplied by 1.2, rather than taken from real map data. There are no time windows, no vehicle-hours limit, and no fleet of several vans. The DP is exact but its cost grows with the capacity, and the weights are rounded to 0.1 kg. The nearest-neighbour route is a heuristic, so its tours can be a little longer than optimal.

Future work would address these points in order of value. First, reserve all parcels due today before the DP runs, so that urgent parcels are never left behind when they could fit. Second, plan several trips in sequence by repeating the pipeline on the remaining parcels. Third, add a 2-opt improvement to the route. Fourth, use real road data, such as OpenStreetMap, instead of the synthetic network. Fifth, vectorise the DP with NumPy to reduce its time on large inputs.

# 6. Conclusion

The Mini-Courier Planner integrates four algorithms into one working system, and each one was chosen for a stated reason and measured against a reference. Merge sort gives a stable, predictable parcel queue. The 0/1 knapsack DP gives the optimal load, and a greedy baseline shows where simpler methods fall short. Dijkstra's algorithm gives exact shortest road paths, and the nearest-neighbour heuristic turns them into a delivery route that is fast and typically within a few percent of optimal. The 20 unit tests pass, every run verifies its own output, and the benchmark confirms the expected growth rates of each algorithm. The result is a program that can be run, tested, explained and extended, which is what the assignment asked for.

# 7. References

Cormen, T. H., Leiserson, C. E., Rivest, R. L., and Stein, C. (2022). *Introduction to Algorithms* (4th ed.). MIT Press. Chapters on sorting, dynamic programming and single-source shortest paths.

Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.

Rosenkrantz, D. J., Stearns, R. E., and Lewis, P. M. (1977). An analysis of several heuristics for the traveling salesman problem. *SIAM Journal on Computing*, 6(3), 563–581.
