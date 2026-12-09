
import math
from collections import defaultdict


def calculate_requirements(master, briefing):
    demand = defaultdict(float)
    incoming = defaultdict(float)

    for order in briefing["orders"]:
        product = master["products"][order["product"]]

        for line in product["bom"]:
            station = line["station"]
            material = line["material"]

            target = math.ceil(order["qty"] * 1.03)

            remaining = max(
                0,
                target - order["wip"].get(station, 0)
            )

            demand[material] += remaining * line["qty"]

    for po in briefing["purchase_orders"]:
        incoming[po["material"]] += po["qty"]

    requirements = []

    for material, needed in sorted(demand.items()):
        stock = briefing["stock"].get(material, 0)
        on_order = incoming[material]

        shortage = max(0, needed - stock - on_order)

        requirements.append({
            "material": material,
            "required": math.ceil(needed),
            "stock": stock,
            "on_order": on_order,
            "shortage": math.ceil(shortage),
        })

    return requirements


def create_purchases(master, briefing):
    purchases = []

    for row in calculate_requirements(master, briefing):
        if row["shortage"] <= 0:
            continue

        material = row["material"]

        options = master["materials"][material][
            "supplier_options"
        ]

        if not options:
            continue

        supplier = min(
            options,
            key=lambda option: option["lead_days"]
        )

        purchases.append({
            "material": material,
            "supplier": supplier["supplier"],
            "qty": row["shortage"],
            "expedite": False,
        })

    return purchases
