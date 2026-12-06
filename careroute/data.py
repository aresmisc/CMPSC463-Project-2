"""Load and validate the fictional road network and clinic price tables."""

from dataclasses import dataclass
import json
from pathlib import Path

from .routing import validate_graph


@dataclass
class Dataset:
    nodes: dict
    roads: list
    graph: dict
    clinics: list
    services: list
    plans: list


def load_dataset(path=None):
    if path is None:
        path = Path(__file__).resolve().parent.parent / "data" / "demo.json"
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in raw["nodes"]}
    if len(nodes) != len(raw["nodes"]):
        raise ValueError("Location IDs must be unique.")
    graph = {node: [] for node in nodes}
    seen_roads = set()
    for road in raw["roads"]:
        a, b, miles = road["from"], road["to"], road["miles"]
        if a not in graph or b not in graph:
            raise ValueError("A road references an unknown location.")
        key = tuple(sorted((a, b)))
        if a == b or key in seen_roads:
            raise ValueError("Use one road per pair of distinct locations.")
        seen_roads.add(key)
        graph[a].append((b, miles))
        graph[b].append((a, miles))  # The demonstration uses two-way roads.
    validate_graph(graph)

    clinic_ids = set()
    for clinic in raw["clinics"]:
        if clinic["id"] in clinic_ids or clinic["node"] not in graph:
            raise ValueError("Clinics need unique IDs and valid locations.")
        clinic_ids.add(clinic["id"])
        for service, prices in clinic["prices"].items():
            if service not in raw["services"]:
                raise ValueError("Unknown clinic service.")
            for plan, cents in prices.items():
                if plan not in raw["plans"]:
                    raise ValueError("Unknown payment option.")
                if type(cents) is not int or cents < 0:
                    raise ValueError("Appointment prices must be integer cents.")
    return Dataset(nodes, raw["roads"], graph, raw["clinics"],
                   raw["services"], raw["plans"])
