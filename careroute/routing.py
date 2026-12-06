"""Handwritten Dijkstra algorithm using Python's binary minimum heap.

Road lengths must be finite and nonnegative. The optional trace is for the
small manual-verification example; normal searches do not copy distance maps.
"""

from dataclasses import dataclass
import heapq
from math import inf, isfinite


@dataclass
class ShortestPaths:
    distances: dict
    parents: dict
    trace: list


def validate_graph(graph):
    """Reject invalid endpoints or weights before Dijkstra processes them."""
    if not graph or any(not isinstance(node, str) or not node for node in graph):
        raise ValueError("Graph nodes must be nonempty string identifiers.")
    for neighbors in graph.values():
        for neighbor, weight in neighbors:
            if neighbor not in graph:
                raise ValueError("Every road endpoint must exist in the graph.")
            if (
                isinstance(weight, bool)
                or not isinstance(weight, (int, float))
                or not isfinite(weight)
                or weight < 0
            ):
                raise ValueError("Road distances must be finite and nonnegative.")


def dijkstra(graph, start, record_trace=False):
    """Return shortest distances and predecessor pointers from one start.

    Improving a distance adds a new heap entry. Outdated entries are skipped
    when popped, so no custom decrease-key operation is needed. For a simple
    graph this takes O((V + E) log V) time and O(V + E) space.
    """
    validate_graph(graph)
    if start not in graph:
        raise ValueError("The starting location is not in the road network.")

    distances = {node: inf for node in graph}
    parents = {node: None for node in graph}
    distances[start] = 0
    queue = [(0, start)]
    trace = []

    while queue:
        distance, node = heapq.heappop(queue)
        if distance != distances[node]:
            continue  # A shorter route has already replaced this heap entry.

        for neighbor, weight in graph[node]:
            candidate = distance + weight
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                parents[neighbor] = node
                heapq.heappush(queue, (candidate, neighbor))

        if record_trace:
            trace.append({"settled": node, "distances": distances.copy()})

    return ShortestPaths(distances, parents, trace)


def reconstruct_path(parents, start, destination):
    """Follow predecessor pointers backward; return [] if unreachable."""
    if start not in parents or destination not in parents:
        raise ValueError("The route endpoints must be graph nodes.")
    route = []
    current = destination
    while current is not None:
        route.append(current)
        if current == start:
            return list(reversed(route))
        current = parents[current]
    return []
