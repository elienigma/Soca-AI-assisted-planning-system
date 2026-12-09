
import math


def remaining_workload(order, product):
    route = product["routing_min_per_unit"]
    wip = order["wip"]

    return sum(
        max(0, order["qty"] - wip.get(station, 0))
        * minutes
        for station, minutes in route.items()
    )


def priority_score(order, master, day):
    product = master["products"][order["product"]]
    route = product["routing_min_per_unit"]

    days_left = order["due"] - day

    remaining_days = max(
        (
            max(0, order["qty"] - order["wip"].get(s, 0))
            * ct
            / master["stations"][s]["capacity_min_per_day"]
        )
        for s, ct in route.items()
    )

    slack = days_left - math.ceil(remaining_days)

    penalty = order["penalty_per_day"]
    urgency = 1 + max(0, 3 - slack)
    rush_multiplier = 1.5 if order.get("rush") else 1.0

    final_station = list(route)[-1]
    progress = min(
        1.0,
        order["wip"].get(final_station, 0)
        / max(1, order["qty"])
    )

    completion_bonus = 1 + progress

    return (
        penalty
        * urgency
        * rush_multiplier
        * completion_bonus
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
