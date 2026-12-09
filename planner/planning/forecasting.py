
import csv
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "history"


@lru_cache(maxsize=1)
def load_history():
    result = {}

    for name in [
        "orders_history",
        "supplier_history",
        "maintenance_history",
    ]:
        path = HISTORY / f"{name}.csv"

        with path.open(encoding="utf-8-sig") as f:
            result[name] = list(csv.DictReader(f))

    return result


def forecast_daily_demand(master):
    rows = load_history()["orders_history"]

    if not rows:
        return {}

    days = [int(r["order_day"]) for r in rows]
    period = max(days) - min(days) + 1

    demand = defaultdict(float)

    for row in rows:
        product = master["products"].get(row["product"])

        if not product:
            continue

        qty = float(row["qty"])

        for line in product["bom"]:
            demand[line["material"]] += qty * line["qty"]

    return {
        material: round(qty / period, 2)
        for material, qty in demand.items()
    }


@lru_cache(maxsize=1)
def supplier_reliability():
    groups = defaultdict(list)

    for row in load_history()["supplier_history"]:
        promised = int(row["promised_lead_days"])
        actual = int(row["actual_lead_days"])

        groups[row["supplier"]].append(
            (promised, actual)
        )

    return {
        supplier: {
            "samples": len(records),
            "on_time_rate": round(
                sum(a <= p for p, a in records)
                / len(records), 4
            ),
            "average_delay": round(
                mean(max(0, a - p) for p, a in records),
                2
            ),
        }
        for supplier, records in groups.items()
    }
