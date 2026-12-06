"""Reproduce the report's scenario results, toy trace, and timing comparison.

Run: python experiments.py
Uses only Python's standard library. Output files are written to results/.
"""

import csv
from datetime import datetime, timezone
import json
from math import inf, isfinite
from pathlib import Path
import platform
import random
from statistics import median
from time import perf_counter_ns

from careroute.data import load_dataset
from careroute.routing import dijkstra, validate_graph
from careroute.selection import parse_budget, recommend

ROOT = Path(__file__).resolve().parent


def scan_dijkstra(graph, start):
    """Comparison baseline: choose the next vertex by a linear scan.

    O(V^2 + E) time. This is used only in experiments, not in the web app.
    """
    validate_graph(graph)
    distances = {node: inf for node in graph}
    distances[start] = 0
    remaining = set(graph)
    while remaining:
        current = min(remaining, key=lambda node: (distances[node], node))
        if not isfinite(distances[current]):
            break
        remaining.remove(current)
        for neighbor, weight in graph[current]:
            candidate = distances[current] + weight
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
    return distances


def make_sparse_graph(size, seed=463):
    """Connected, simple, undirected graph with exactly 3V roads."""
    rng = random.Random(seed + size)
    graph = {str(i): [] for i in range(size)}
    edges = set()

    def add(a, b):
        key = tuple(sorted((a, b)))
        if a == b or key in edges:
            return
        edges.add(key)
        weight = rng.randint(1, 20)
        graph[str(a)].append((str(b), weight))
        graph[str(b)].append((str(a), weight))

    for node in range(size - 1):
        add(node, node + 1)
    while len(edges) < 3 * size:
        add(rng.randrange(size), rng.randrange(size))
    return graph, len(edges)


def run_benchmarks():
    rows = []
    for size in [50, 100, 250, 500, 1000, 2000]:
        graph, edges = make_sparse_graph(size)
        expected = scan_dijkstra(graph, "0")
        assert dijkstra(graph, "0").distances == expected
        heap_times, scan_times = [], []
        for repetition in range(7):
            # Alternate execution order after warming up both implementations.
            methods = [("heap", dijkstra), ("scan", scan_dijkstra)]
            if repetition % 2:
                methods.reverse()
            for name, method in methods:
                start = perf_counter_ns()
                actual = method(graph, "0")
                duration_ms = (perf_counter_ns() - start) / 1_000_000
                distances = actual.distances if name == "heap" else actual
                assert distances == expected
                (heap_times if name == "heap" else scan_times).append(duration_ms)
        heap_ms, scan_ms = median(heap_times), median(scan_times)
        rows.append({"vertices": size, "roads": edges,
                     "heap_median_ms": round(heap_ms, 6),
                     "scan_median_ms": round(scan_ms, 6),
                     "scan_over_heap": round(scan_ms / heap_ms, 2),
                     "distance_results_match": True})
    return rows


def run_scenarios():
    dataset = load_dataset()
    scenarios = [
        ("Default search", "H", "Primary care", "Community Plan", "50"),
        ("Lower budget", "H", "Primary care", "Community Plan", "30"),
        ("No affordable reachable clinic", "H", "Primary care", "Community Plan", "15"),
        ("Exact budget boundary", "H", "Primary care", "Community Plan", "40"),
        ("One cent below boundary", "H", "Primary care", "Community Plan", "39.99"),
        ("Higher budget", "H", "Primary care", "Community Plan", "80"),
        ("Different insurance", "H", "Primary care", "Standard Plan", "50"),
        ("Self-pay", "H", "Primary care", "Self-pay", "50"),
        ("Dental service", "H", "Dental care", "Community Plan", "50"),
        ("Vaccination", "H", "Vaccination", "Community Plan", "20"),
        ("Other road component", "R", "Primary care", "Community Plan", "10"),
        ("Already at a clinic", "B", "Primary care", "Community Plan", "50"),
    ]
    rows = []
    for name, origin, service, plan, budget in scenarios:
        result = recommend(dataset, origin, service, plan, parse_budget(budget))
        best = result["best"]
        rows.append({"scenario": name, "origin": origin, "service": service,
                     "plan": plan, "budget_dollars": budget,
                     "clinic": best["id"] if best else "None",
                     "distance_miles": best["distance"] if best else None,
                     "appointment_cents": best["price_cents"] if best else None,
                     "route": " -> ".join(result["path"]),
                     "eligible_count": result["eligible_count"]})
    return rows


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    scenarios = run_scenarios()
    benchmarks = run_benchmarks()
    toy = load_dataset(ROOT / "data" / "toy.json")
    shortest = dijkstra(toy.graph, "H", record_trace=True)
    trace = [{"settled": row["settled"], **{
        node: value if isfinite(value) else "inf"
        for node, value in row["distances"].items()}} for row in shortest.trace]
    write_csv(output / "scenarios.csv", scenarios)
    write_csv(output / "benchmarks.csv", benchmarks)
    write_csv(output / "toy_trace.csv", trace)
    metadata = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "python": platform.python_version(), "platform": platform.platform(),
                "benchmark_repetitions": 7, "benchmark_seed": 463,
                "timing_scope": "Shortest-path computation including graph validation; excludes graph generation, clinic selection, HTTP, and drawing.",
                "scenarios": scenarios, "benchmarks": benchmarks, "toy_trace": trace}
    (output / "execution_results.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    lines = ["CAREROUTE EXECUTION RESULTS", "", "SCENARIOS"]
    for row in scenarios:
        lines.append(f"{row['scenario']}: clinic={row['clinic']}, miles={row['distance_miles']}, route={row['route'] or 'None'}")
    lines.extend(["", "TOY TRACE (after relaxing each settled node)"])
    lines.extend(str(row) for row in trace)
    lines.extend(["", "BENCHMARKS (median of 7 runs, milliseconds)"])
    for row in benchmarks:
        lines.append(f"V={row['vertices']}, E={row['roads']}: heap={row['heap_median_ms']:.4f}, scan={row['scan_median_ms']:.4f}, speed ratio={row['scan_over_heap']:.2f}x")
    text = "\n".join(lines) + "\n"
    (output / "execution_summary.txt").write_text(text, encoding="utf-8")
    print(text)
    print("Results written to results/.")


if __name__ == "__main__":
    main()
