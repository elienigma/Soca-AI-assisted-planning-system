
import math


def remaining_workload(order, product):
    return sum(
        max(0, order["qty"] - order["wip"].get(s, 0)) * ct
        for s, ct in product["routing_min_per_unit"].items()
    )


def priority_score(order, master, day):
    product = master["products"][order["product"]]
    route = product["routing_min_per_unit"]
    workload = remaining_workload(order, product)

    remaining_days = max(
        max(0, order["qty"] - order["wip"].get(s, 0))
        * ct / master["stations"][s]["capacity_min_per_day"]
        for s, ct in route.items()
    )

    slack = order["due"] - day - math.ceil(remaining_days)

    urgency = 1 + max(0, 5 - slack)

    completion = sum(
        min(order["qty"], order["wip"].get(s, 0))
        for s in route
    ) / max(1, order["qty"] * len(route))

    rush = 1.5 if order.get("rush") else 1.0

    return (
        order["penalty_per_day"]
        * urgency
        * rush
        * (1 + 3 * completion)
        / max(1, workload ** 0.5)
    )


def rank_orders(orders, master, day):
    return sorted(
        orders,
        key=lambda order: (
            -priority_score(order, master, day),
            order["due"],
            order["id"],
        ),
    )
