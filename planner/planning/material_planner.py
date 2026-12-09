
import math
from collections import defaultdict

from planner.planning.forecasting import (
    forecast_daily_demand,
    supplier_reliability,
)


def calculate_requirements(master, briefing):
    day = briefing["day"]
    demand = defaultdict(float)
    urgent_demand = defaultdict(float)
    penalty_risk = defaultdict(float)
    incoming = defaultdict(list)

    forecast = forecast_daily_demand(master)
    reliability = supplier_reliability()

    for po in briefing["purchase_orders"]:
        delay = reliability.get(
            po["supplier"], {}
        ).get("average_delay", 0)

        arrival = (
            po["promised_arrival"]
            + math.ceil(delay)
        )

        incoming[po["material"]].append({
            "qty": po["qty"],
            "arrival": arrival,
        })

    for order in briefing["orders"]:
        product = master["products"][order["product"]]

        route = list(product["routing_min_per_unit"])

        for line in product["bom"]:
            material = line["material"]
            station = line["station"]

            stages = len(route) - route.index(station)

            target = math.ceil(
                order["qty"] / (0.99 ** stages)
            )

            remaining = max(
                0,
                target - order["wip"].get(station, 0)
            )

            required = remaining * line["qty"]

            demand[material] += required

            if order["due"] <= day + 7:
                urgent_demand[material] += required

                if required > 0:
                    penalty_risk[material] += (
                        order["penalty_per_day"]
                    )

    results = []

    for material, required in sorted(demand.items()):
        stock = briefing["stock"].get(material, 0)

        orders = incoming[material]

        on_order = sum(p["qty"] for p in orders)

        incoming_7d = sum(
            p["qty"] for p in orders
            if p["arrival"] <= day + 7
        )

        options = master["materials"][material][
            "supplier_options"
        ]

        lead = min(
            o["lead_days"] for o in options
        )

        remaining_days = max(
            0, briefing["last_day"] - day
        )

        forecast_buffer = (
            forecast.get(material, 0)
            * min(lead, remaining_days)
            * 0.35
        )

        if remaining_days <= 3:
            forecast_buffer = 0

        shortage = math.ceil(max(
            0,
            required + forecast_buffer
            - stock - on_order
        ))

        urgent_shortage = math.ceil(max(
            0,
            urgent_demand[material]
            - stock - incoming_7d
        ))

        results.append({
            "material": material,
            "required": round(required, 2),
            "stock": stock,
            "on_order": on_order,
            "incoming_7d": incoming_7d,
            "forecast_daily": forecast.get(material, 0),
            "forecast_buffer": round(forecast_buffer, 2),
            "shortage": shortage,
            "urgent_shortage": urgent_shortage,
            "penalty_risk": penalty_risk[material],
            "normal_lead_days": lead,
        })

    return results


def rounded_quantity(qty, supplier):
    multiple = supplier["order_multiple"]

    return int(
        math.ceil(
            max(qty, supplier["moq"]) / multiple
        ) * multiple
    )


def create_purchases(master, briefing):
    purchases = []
    reliability = supplier_reliability()

    day = briefing["day"]
    last_day = briefing["last_day"]

    for row in calculate_requirements(master, briefing):
        material = row["material"]

        definition = master["materials"][material]
        options = definition["supplier_options"]

        supplier = min(
            options,
            key=lambda o: (
                o["lead_days"]
                + reliability.get(
                    o["supplier"], {}
                ).get("average_delay", 0),
                o["price_factor"],
            ),
        )

        lead = supplier["lead_days"]
        shortage = row["shortage"]

        expedited_qty = 0

        if (
            lead >= 7
            and row["urgent_shortage"] > 0
            and shortage > 0
            and day + 2 <= last_day
        ):
            qty = rounded_quantity(
                min(shortage, row["urgent_shortage"]),
                supplier
            )

            premium = (
                qty
                * definition["unit_cost"]
                * supplier["price_factor"]
                * 0.5
            )

            days_saved = max(
                0, min(lead - 2, last_day - day - 2)
            )

            estimated_penalty_avoided = (
                row["penalty_risk"]
                * days_saved
                * 0.5
            )

            if estimated_penalty_avoided > premium:
                purchases.append({
                    "material": material,
                    "supplier": supplier["supplier"],
                    "qty": qty,
                    "expedite": True,
                })

                expedited_qty = qty

        normal_qty = max(
            0, shortage - expedited_qty
        )

        if normal_qty > 0 and day + lead <= last_day:
            purchases.append({
                "material": material,
                "supplier": supplier["supplier"],
                "qty": rounded_quantity(
                    normal_qty, supplier
                ),
                "expedite": False,
            })

    return purchases
