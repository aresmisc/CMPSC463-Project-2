"""Manual examples and independent shortest-path verification."""

from math import inf
from pathlib import Path
import random
import unittest

from careroute.data import load_dataset
from careroute.routing import dijkstra, reconstruct_path

ROOT = Path(__file__).resolve().parents[1]


def bellman_ford_oracle(graph, start):
    """Independent test oracle: repeated relaxation, without a priority queue."""
    distances = {node: inf for node in graph}
    distances[start] = 0
    for _ in range(len(graph) - 1):
        for node, neighbors in graph.items():
            for neighbor, weight in neighbors:
                distances[neighbor] = min(distances[neighbor], distances[node] + weight)
    return distances


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.toy = load_dataset(ROOT / "data" / "toy.json")

    def test_manual_distances(self):
        actual = dijkstra(self.toy.graph, "H")
        self.assertEqual(actual.distances, {"H": 0, "J": 1, "A": 2, "B": 5, "C": 8, "U": inf})

    def test_manual_route(self):
        actual = dijkstra(self.toy.graph, "H")
        self.assertEqual(reconstruct_path(actual.parents, "H", "C"), ["H", "J", "B", "C"])

    def test_manual_settlement_order(self):
        actual = dijkstra(self.toy.graph, "H", record_trace=True)
        self.assertEqual([row["settled"] for row in actual.trace], ["H", "J", "A", "B", "C"])
        self.assertEqual(actual.trace[1]["distances"]["C"], 10)
        self.assertEqual(actual.trace[3]["distances"]["C"], 8)

    def test_unreachable_route(self):
        actual = dijkstra(self.toy.graph, "H")
        self.assertEqual(reconstruct_path(actual.parents, "H", "U"), [])

    def test_origin_is_destination(self):
        actual = dijkstra(self.toy.graph, "H")
        self.assertEqual(reconstruct_path(actual.parents, "H", "H"), ["H"])

    def test_zero_weight_cycle(self):
        graph = {"A": [("B", 0)], "B": [("A", 0), ("C", 2)], "C": [("B", 2)]}
        actual = dijkstra(graph, "A")
        self.assertEqual(actual.distances, {"A": 0, "B": 0, "C": 2})
        self.assertEqual(reconstruct_path(actual.parents, "A", "C"), ["A", "B", "C"])

    def test_stale_heap_entry(self):
        graph = {"A": [("B", 10), ("C", 1)], "B": [], "C": [("B", 1)]}
        actual = dijkstra(graph, "A", record_trace=True)
        self.assertEqual(actual.distances["B"], 2)
        self.assertEqual([row["settled"] for row in actual.trace], ["A", "C", "B"])

    def test_invalid_edge_weights(self):
        for weight in [-1, float("inf"), float("nan"), True, "2"]:
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                dijkstra({"A": [("B", weight)], "B": []}, "A")

    def test_unknown_start(self):
        with self.assertRaises(ValueError):
            dijkstra(self.toy.graph, "missing")

    def test_unknown_endpoint(self):
        with self.assertRaises(ValueError):
            dijkstra({"A": [("missing", 1)]}, "A")

    def test_random_graphs_against_independent_oracle(self):
        rng = random.Random(470)
        for case in range(40):
            graph = {str(i): [] for i in range(rng.randint(2, 12))}
            for a in graph:
                for b in graph:
                    if a != b and rng.random() < 0.23:
                        graph[a].append((b, rng.randint(0, 15)))
            with self.subTest(case=case):
                actual = dijkstra(graph, "0")
                self.assertEqual(actual.distances, bellman_ford_oracle(graph, "0"))
                for destination, distance in actual.distances.items():
                    route = reconstruct_path(actual.parents, "0", destination)
                    if distance == inf:
                        self.assertEqual(route, [])
                    else:
                        total = sum(dict(graph[a])[b] for a, b in zip(route, route[1:]))
                        self.assertEqual(total, distance)


if __name__ == "__main__":
    unittest.main()
