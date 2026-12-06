"""Clinic eligibility checks and minimum-distance recommendation."""

from decimal import Decimal, InvalidOperation
from math import isfinite

from .routing import dijkstra, reconstruct_path


def parse_budget(value):
    """Parse dollars exactly; do not round a patient's budget upward."""
    try:
        amount = Decimal(str(value).strip())
        if not amount.is_finite() or amount < 0 or amount > 1_000_000:
            raise ValueError
        cents = amount * 100
        if cents != cents.to_integral_value():
            raise ValueError
        return int(cents)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Enter a budget from $0 to $1,000,000 with at most two decimal places.") from None


def recommend(dataset, origin, service, plan, budget_cents):
    """Minimize (road distance, appointment cost, clinic ID) over eligible clinics.

    Scan every clinic, retaining display order from the data file. The system
    does not sort the result table. The final ID tie-break makes results stable.
    """
    if service not in dataset.services or plan not in dataset.plans:
        raise ValueError("Choose a listed service and insurance or self-pay option.")
    if type(budget_cents) is not int or budget_cents < 0:
        raise ValueError("The budget must be a nonnegative number of cents.")
    shortest = dijkstra(dataset.graph, origin)
    rows = []
    best = None
    best_key = None

    for clinic in dataset.clinics:
        prices = clinic["prices"].get(service)
        price = prices.get(plan) if prices is not None else None
        distance = shortest.distances[clinic["node"]]
        reasons = []
        if prices is None:
            reasons.append("Service not offered")
        elif price is None:
            reasons.append("Payment option not accepted for this service")
        elif price > budget_cents:
            reasons.append("Over appointment budget")
        if not isfinite(distance):
            reasons.append("No road connection from your starting location")

        row = {**clinic, "distance": distance if isfinite(distance) else None,
               "price_cents": price, "eligible": not reasons, "reasons": reasons}
        rows.append(row)
        if row["eligible"]:
            key = (distance, price, clinic["id"])
            if best_key is None or key < best_key:
                best, best_key = row, key

    path = reconstruct_path(shortest.parents, origin, best["node"]) if best else []
    return {"best": best, "rows": rows, "path": path,
            "eligible_count": sum(row["eligible"] for row in rows)}
