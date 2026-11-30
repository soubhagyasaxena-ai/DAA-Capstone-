"""Unit tests for every algorithm and the integrated pipeline.

Run from the project folder:
    python -m unittest discover -s tests -v
Each algorithm is checked against an independent reference:
    merge sort / quick sort  -> built-in sorted()
    0/1 knapsack DP          -> brute force over all subsets
    Dijkstra                 -> Floyd-Warshall
    nearest-neighbour route  -> hand-computed answer on the tiny dataset
"""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from courier.dataset import load_dataset, parse_dataset                 # noqa: E402
from courier.generator import generate_dataset                          # noqa: E402
from courier.graph import INF, Graph, dijkstra, shortest_path           # noqa: E402
from courier.knapsack import (brute_force_knapsack, greedy_knapsack,    # noqa: E402
                              knapsack_dp)
from courier.models import Parcel                                       # noqa: E402
from courier.planner import plan_delivery, priority_key, verify_plan    # noqa: E402
from courier.routing import nearest_neighbor_route                      # noqa: E402
from courier.sorting import merge_sort, quick_sort                      # noqa: E402

TINY = os.path.join(ROOT, "data", "tiny_dataset.json")


def random_parcels(rng, n, max_weight=120):
    return [Parcel(f"R{i}", rng.randint(1, max_weight), rng.randint(1, 5),
                   rng.randint(1, 7), 1) for i in range(n)]


class SortingTests(unittest.TestCase):

    def test_merge_sort_matches_builtin(self):
        rng = random.Random(1)
        for n in range(0, 80):
            data = [rng.randint(-50, 50) for _ in range(n)]
            self.assertEqual(merge_sort(data), sorted(data))

    def test_merge_sort_is_stable(self):
        items = [(1, "a"), (0, "b"), (1, "c"), (0, "d")]
        result = merge_sort(items, key=lambda t: t[0])
        self.assertEqual(result, [(0, "b"), (0, "d"), (1, "a"), (1, "c")])

    def test_quick_sort_matches_builtin(self):
        rng = random.Random(2)
        for n in range(0, 80):
            data = [rng.randint(0, 9) for _ in range(n)]
            self.assertEqual(quick_sort(data), sorted(data))

    def test_parcel_queue_order(self):
        rng = random.Random(3)
        parcels = random_parcels(rng, 200)
        ordered = merge_sort(parcels, key=priority_key)
        keys = [priority_key(p) for p in ordered]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(ordered), len(parcels))


class KnapsackTests(unittest.TestCase):

    def test_dp_matches_brute_force_on_random_instances(self):
        rng = random.Random(7)
        for _ in range(300):
            parcels = random_parcels(rng, rng.randint(0, 10), max_weight=30)
            capacity = rng.randint(0, 80)
            result = knapsack_dp(parcels, capacity)
            self.assertEqual(result.total_value, brute_force_knapsack(parcels, capacity))
            self.assertLessEqual(result.total_weight_units, capacity)
            self.assertEqual(sum(p.value for p in result.selected), result.total_value)

    def test_dp_beats_greedy_on_counterexample(self):
        # Values 6, 10, 9 with weights 10, 20, 15 and capacity 30.
        a = Parcel("A", 10, 3, 6, 1)   # value 3 * 2 = 6
        b = Parcel("B", 20, 5, 6, 1)   # value 5 * 2 = 10
        c = Parcel("C", 15, 3, 5, 1)   # value 3 * 3 = 9
        self.assertEqual(greedy_knapsack([a, b, c], 30).total_value, 15)  # takes A and C
        dp = knapsack_dp([a, b, c], 30)
        self.assertEqual(dp.total_value, 16)                              # takes A and B
        self.assertEqual(sorted(p.parcel_id for p in dp.selected), ["A", "B"])

    def test_empty_and_zero_capacity(self):
        self.assertEqual(knapsack_dp([], 10).total_value, 0)
        rng = random.Random(4)
        parcels = random_parcels(rng, 5)
        self.assertEqual(knapsack_dp(parcels, 0).selected, [])


class GraphTests(unittest.TestCase):

    def test_dijkstra_matches_floyd_warshall(self):
        rng = random.Random(3)
        for _ in range(40):
            n = rng.randint(2, 9)
            graph = Graph(n)
            for v in range(1, n):                       # a chain keeps the graph connected
                graph.add_edge(v - 1, v, rng.uniform(0.5, 5))
            for _ in range(n):
                u, v = rng.sample(range(n), 2)
                graph.add_edge(u, v, rng.uniform(0.5, 9))
            # Reference: Floyd-Warshall on the same edges (keeps the smaller parallel edge)
            d = [[0.0 if i == j else INF for j in range(n)] for i in range(n)]
            for u in range(n):
                for v, w in graph.adj[u]:
                    d[u][v] = min(d[u][v], w)
            for k in range(n):
                for i in range(n):
                    for j in range(n):
                        d[i][j] = min(d[i][j], d[i][k] + d[k][j])
            for s in range(n):
                dist, _ = dijkstra(graph, s)
                for t in range(n):
                    self.assertAlmostEqual(dist[t], d[s][t], places=9)

    def test_shortest_path_cost_equals_walked_cost(self):
        ds = load_dataset(TINY)
        dist, path = shortest_path(ds.graph, 2, 0)
        self.assertEqual(path, [2, 1, 0])               # goes through customer 1
        self.assertAlmostEqual(dist, 3.5)

    def test_negative_edge_rejected(self):
        with self.assertRaises(ValueError):
            Graph(2).add_edge(0, 1, -1.0)


class RoutingTests(unittest.TestCase):

    def test_tiny_route_by_hand(self):
        ds = load_dataset(TINY)
        route = nearest_neighbor_route(ds.graph, 0, [1, 2])
        self.assertEqual(route.stops, [1, 2])
        self.assertEqual(route.node_sequence, [0, 1, 2, 1, 0])
        self.assertAlmostEqual(route.total_distance, 7.0)

    def test_every_stop_visited_once_and_legs_connect(self):
        rng = random.Random(9)
        raw = generate_dataset("r", customers=30, num_parcels=0, capacity_kg=10, seed=9)
        ds = parse_dataset(raw)
        stops = rng.sample(range(1, 31), 12)
        route = nearest_neighbor_route(ds.graph, 0, stops)
        self.assertEqual(sorted(route.stops), sorted(stops))
        self.assertEqual(route.legs[0].start, 0)
        self.assertEqual(route.legs[-1].end, 0)
        for first, second in zip(route.legs, route.legs[1:]):
            self.assertEqual(first.end, second.start)
        self.assertAlmostEqual(route.total_distance, sum(leg.distance for leg in route.legs))

    def test_no_stops_gives_empty_route(self):
        ds = load_dataset(TINY)
        route = nearest_neighbor_route(ds.graph, 0, [])
        self.assertEqual(route.legs, [])
        self.assertEqual(route.node_sequence, [0])
        self.assertEqual(route.total_distance, 0)


class DatasetTests(unittest.TestCase):

    @staticmethod
    def _minimal_raw():
        return {
            "vehicle_capacity_kg": 5,
            "nodes": [{"id": 0}, {"id": 1}],
            "edges": [{"u": 0, "v": 1, "km": 1.0}],
            "parcels": [{"id": "X1", "weight_kg": 1.0, "priority": 2,
                         "deadline_day": 3, "destination": 1}],
        }

    def test_valid_minimal_dataset_parses(self):
        ds = parse_dataset(self._minimal_raw())
        self.assertEqual(ds.capacity_units, 50)
        self.assertEqual(ds.parcels[0].weight_units, 10)

    def test_bad_inputs_are_rejected(self):
        broken_cases = {
            "priority out of range": ("priority", 9),
            "deadline out of range": ("deadline_day", 0),
            "parcel sent to depot": ("destination", 0),
        }
        for label, (field, bad_value) in broken_cases.items():
            raw = self._minimal_raw()
            raw["parcels"][0][field] = bad_value
            with self.subTest(label):
                with self.assertRaises(ValueError):
                    parse_dataset(raw)

    def test_node_ids_must_have_no_gaps(self):
        raw = self._minimal_raw()
        raw["nodes"] = [{"id": 0}, {"id": 2}]
        with self.assertRaises(ValueError):
            parse_dataset(raw)

    def test_heavy_parcel_produces_warning(self):
        raw = self._minimal_raw()
        raw["parcels"][0]["weight_kg"] = 9.0
        ds = parse_dataset(raw)
        self.assertTrue(any("can never be loaded" in w for w in ds.warnings))


class PipelineTests(unittest.TestCase):

    def test_tiny_plan_matches_hand_calculation(self):
        ds = load_dataset(TINY)
        result = plan_delivery(ds)
        self.assertEqual([p.parcel_id for p in result.knapsack.selected], ["P04", "P02"])
        self.assertEqual(result.knapsack.total_value, 45)
        self.assertEqual(result.knapsack.total_weight_units, 28)
        self.assertEqual(result.route.node_sequence, [0, 1, 2, 1, 0])
        self.assertTrue(all(passed for passed, _, _ in verify_plan(result)))

    def test_tiny_dp_is_optimal_and_greedy_is_not(self):
        ds = load_dataset(TINY)
        self.assertEqual(brute_force_knapsack(ds.parcels, ds.capacity_units), 45)
        self.assertEqual(greedy_knapsack(ds.parcels, ds.capacity_units).total_value, 41)

    def test_generated_dataset_passes_all_checks(self):
        raw = generate_dataset("g", customers=25, num_parcels=60, capacity_kg=25, seed=5)
        result = plan_delivery(parse_dataset(raw))
        checks = verify_plan(result)
        self.assertTrue(all(passed for passed, _, _ in checks), checks)
        self.assertEqual(set(result.timings), {
            "1. Sort parcels (merge sort)",
            "2. Pick parcels (0/1 knapsack DP)",
            "3. Build route (Dijkstra + nearest neighbour)",
        })


if __name__ == "__main__":
    unittest.main(verbosity=2)
