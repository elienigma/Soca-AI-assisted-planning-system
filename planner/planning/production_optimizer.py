
import math
from collections import defaultdict

from planner.planning.priority_v2 import rank_orders
from planner.planning.material_planner_v2 import create_purchases


def generate_plan(master, briefing):
    stations = master["stations"]
    products = master["products"]
    day = briefing["day"]

    factors = {
        "UP": 1.0,
        "DEGRADED": 0.5,
        "DOWN": 0.0,
    }

    regular_capacity = {
        s: stations[s]["capacity_min_per_day"]
        * factors.get(briefing["station_status"][s], 0)
        for s in stations
    }

    used = defaultdict(float)
    overtime = {}
    stock = dict(briefing["stock"])
    last_product = dict(briefing["last_product_on_station"])

    progress = {
        o["id"]: dict(o["wip"])
        for o in briefing["orders"]
    }

    orders = rank_orders(
        briefing["orders"], master, day
    )

    runs = []

    for order in orders:
        oid = order["id"]
        pid = order["product"]
        product = products[pid]

        routing = product["routing_min_per_unit"]
        route = list(routing)

        urgent = order["due"] <= day + 2

        for index, station in enumerate(route):
            status = briefing["station_status"][station]

            if status == "DOWN":
                continue

            ct = routing[station]

            remaining_stages = len(route) - index

            target = math.ceil(
                order["qty"] /
                (0.99 ** remaining_stages)
            )

            target = min(
                target,
                int(order["qty"] * 1.15)
            )

            if index == 0:
                available = target - progress[oid][station]
            else:
                previous = route[index - 1]

                available = (
                    progress[oid][previous]
                    - progress[oid][station]
                )

            if available <= 0:
                continue

            setup = (
                0 if last_product[station] == pid
                else stations[station]["setup_min"]
            )

            bom = [
                line for line in product["bom"]
                if line["station"] == station
            ]

            material_qty = min([
                int(
                    stock.get(line["material"], 0)
                    // line["qty"]
                )
                for line in bom
            ] or [10**9])

            regular_remaining = max(
                0,
                regular_capacity[station] - used[station]
            )

            extra = overtime.get(station, 0)

            if urgent and status == "UP":
                extra = max(
                    extra,
                    min(
                        120,
                        int(order["penalty_per_day"] / 6)
                    )
                )

            capacity_remaining = max(
                0,
                regular_remaining + extra
                - max(
                    0,
                    used[station]
                    - regular_capacity[station]
                )
            )

            capacity_qty = max(
                0,
                int((capacity_remaining - setup) // ct)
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

            used[station] += setup + qty * ct

            required_ot = max(
                0,
                math.ceil(
                    used[station]
                    - regular_capacity[station]
                )
            )

            if required_ot > 0:
                overtime[station] = min(120, required_ot)

            last_product[station] = pid

            scrap_rate = (
                0.01 if station == "S5" else 0.005
            )

            good_units = int(
                round(qty * (1 - scrap_rate))
            )

            progress[oid][station] += good_units

            for line in bom:
                stock[line["material"]] -= (
                    qty * line["qty"]
                )

    return {
        "day": day,
        "runs": runs,
        "overtime": overtime,
        "purchases": create_purchases(master, briefing),
    }
