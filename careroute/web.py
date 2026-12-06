"""Flask form handling. Algorithm code stays independent of the interface."""

from pathlib import Path

from flask import Flask, render_template, request

from .data import load_dataset
from .selection import parse_budget, recommend


def create_app(dataset=None):
    root = Path(__file__).resolve().parent.parent
    app = Flask(__name__, template_folder=str(root / "templates"),
                static_folder=str(root / "static"))
    dataset = dataset or load_dataset()
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    @app.template_filter("money")
    def money(cents):
        return "—" if cents is None else f"${cents / 100:,.2f}"

    @app.template_filter("distance")
    def distance(miles):
        return "Unreachable" if miles is None else f"{miles:g} mi"

    @app.route("/", methods=["GET", "POST"])
    def index():
        values = {"origin": "H", "service": "Primary care",
                  "plan": "Community Plan", "budget": "50"}
        result, error = None, None
        if request.method == "POST":
            values = {key: request.form.get(key, "") for key in values}
        try:
            result = recommend(dataset, values["origin"], values["service"],
                               values["plan"], parse_budget(values["budget"]))
        except ValueError as exc:
            error = str(exc)

        path = result["path"] if result else []
        route_edges = {frozenset((a, b)) for a, b in zip(path, path[1:])}
        roads = []
        for road in dataset.roads:
            a, b = dataset.nodes[road["from"]], dataset.nodes[road["to"]]
            roads.append({**road, "a": a, "b": b,
                          "active": frozenset((a["id"], b["id"])) in route_edges})
        clinic_nodes = {clinic["node"] for clinic in dataset.clinics}
        return render_template("index.html", dataset=dataset, values=values,
                               result=result, error=error, roads=roads, path=path,
                               clinic_nodes=clinic_nodes), 400 if error else 200

    return app
