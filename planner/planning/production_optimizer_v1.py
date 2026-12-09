
import math

from planner.planning.priority import rank_orders
from planner.planning.material_planner import create_purchases


def generate_plan(master, briefing):
    stations = master["stations"]
    products = master["products"]

    factors = {
        "UP": 1.0,
        "DEGRADED": 0.5,
        "DOWN": 0.0,
    }

    capacity = {
        s: stations[s]["capacity_min_per_day"]
        * factors.get(briefing["station_status"][s], 0)
        for s in stations
    }

    stock = dict(briefing["stock"])
    last_product = dict(briefing["last_product_on_station"])

    progress = {
        order["id"]: dict(order["wip"])
        for order in briefing["orders"]
    }

    orders = rank_orders(
        briefing["orders"],
        master,
        briefing["day"]
    )

    runs = []

    for station in sorted(stations):
        for order in orders:
            oid = order["id"]
            pid = order["product"]
            product = products[pid]

            routing = product["routing_min_per_unit"]

            if station not in routing:
                continue

            route = list(routing)
            index = route.index(station)
            ct = routing[station]

            target = math.ceil(order["qty"] * 1.03)

            if index == 0:
                available = target - progress[oid][station]
            else:
                previous = route[index - 1]
                available = (
                    progress[oid][previous]
                    - progress[oid][station]
                )

            setup = (
                0 if last_product[station] == pid
                else stations[station]["setup_min"]
            )

            capacity_qty = max(
                0,
                int((capacity[station] - setup) // ct)
            )

            bom = [
                line for line in product["bom"]
                if line["station"] == station
            ]

            material_qty = min(
                [
                    int(
                        stock.get(line["material"], 0)
                        // line["qty"]
                    )
                    for line in bom
                ] or [10**9]
            )

            qty = min(
                available,
                capacity_qty,
                material_qty
            )

            if qty <= 0:
                continue

            runs.append({
                "order": oid,
                "station": station,
                "qty": int(qty),
            })

            capacity[station] -= setup + qty * ct
            last_product[station] = pid

            scrap_rate = (
                0.01 if station == "S5" else 0.005
            )

            good_units = qty - math.ceil(qty * scrap_rate)

            progress[oid][station] += max(0, good_units)

            for line in bom:
                material = line["material"]

                stock[material] -= qty * line["qty"]

    return {
        "day": briefing["day"],
        "runs": runs,
        "overtime": {},
        "purchases": create_purchases(master, briefing),
    }
