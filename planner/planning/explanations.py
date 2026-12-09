
def explain_plan(draft, briefing):
    plan = draft.get("plan", {})
    after = draft.get("after", {})
    before = draft.get("before")
    changes = draft.get("changes", {})

    statuses = briefing.get("station_status", {})

    down_stations = [
        station
        for station, status in statuses.items()
        if str(status).upper() == "DOWN"
    ]

    degraded_stations = [
        station
        for station, status in statuses.items()
        if str(status).upper() == "DEGRADED"
    ]

    explanations = []
    risks = []
    recommendations = []

    # ======================================
    # MACHINE AVAILABILITY
    # ======================================

    if down_stations:
        explanations.append(
            "Unavailable stations: "
            + ", ".join(down_stations)
            + "."
        )

        risks.append(
            "Machine downtime may delay downstream "
            "production and customer deliveries."
        )

        recommendations.append(
            "Confirm maintenance recovery estimates "
            "for "
            + ", ".join(down_stations)
            + "."
        )

    if degraded_stations:
        explanations.append(
            "Reduced machine capacity at "
            + ", ".join(degraded_stations)
            + "."
        )

        recommendations.append(
            "Monitor degraded stations and review "
            "available production capacity."
        )

    # ======================================
    # PRODUCTION SCHEDULE
    # ======================================

    explanations.append(
        f"The proposed schedule contains "
        f"{after.get('runs', 0)} production runs "
        f"and {after.get('scheduled_units', 0)} "
        f"scheduled operation units."
    )

    if before:
        run_change = changes.get("runs", 0)
        unit_change = changes.get(
            "scheduled_units", 0
        )

        explanations.append(
            f"Compared with the previous draft, "
            f"production runs changed by "
            f"{run_change:+d} and scheduled "
            f"operation units changed by "
            f"{unit_change:+d}."
        )

        if unit_change < 0:
            risks.append(
                "Reduced scheduled production may "
                "increase delivery delay exposure."
            )

    # ======================================
    # PURCHASE REQUESTS
    # ======================================

    purchases = plan.get("purchases", [])

    expedited = [
        purchase
        for purchase in purchases
        if purchase.get("expedite")
    ]

    if purchases:
        explanations.append(
            f"{len(purchases)} material purchase "
            f"requests are included in the draft."
        )

        recommendations.append(
            "Review purchase quantities, supplier "
            "availability and expected arrival dates."
        )

    if expedited:
        risks.append(
            f"{len(expedited)} expedited purchase "
            f"requests may increase procurement costs."
        )

        recommendations.append(
            "Review expedited procurement costs "
            "before authorising the plan."
        )

    # ======================================
    # OVERTIME
    # ======================================

    overtime = plan.get("overtime", {})
    total_overtime = sum(overtime.values())

    if total_overtime > 0:
        explanations.append(
            f"The plan requests {total_overtime} "
            f"minutes of overtime."
        )

        recommendations.append(
            "Confirm labour availability and "
            "approve overtime expenditure."
        )

    else:
        explanations.append(
            "No overtime is requested."
        )

    # ======================================
    # CUSTOMER DELIVERY RISKS
    # ======================================

    day = briefing.get("day", 0)

    orders = briefing.get("orders", [])

    overdue = [
        order
        for order in orders
        if order.get("due", day) < day
    ]

    urgent = [
        order
        for order in orders
        if day <= order.get("due", day) <= day + 2
    ]

    if overdue:
        risks.append(
            f"{len(overdue)} open orders are "
            f"already overdue."
        )

    if urgent:
        risks.append(
            f"{len(urgent)} open orders are due "
            f"within the next two simulation days."
        )

        recommendations.append(
            "Review urgent customer orders and "
            "confirm achievable delivery dates."
        )

    # ======================================
    # VALIDATION AND HUMAN APPROVAL
    # ======================================

    warnings = draft.get("warnings", [])

    if warnings:
        risks.append(
            f"The simulator returned "
            f"{len(warnings)} validation warnings."
        )

        recommendations.append(
            "Resolve validation warnings before "
            "approving the production plan."
        )

    else:
        explanations.append(
            "The simulator returned no validation "
            "warnings for this draft."
        )

    if draft.get("status") == "draft":
        recommendations.append(
            "Review the revised production schedule "
            "and purchase requests before approval."
        )

    return {
        "draft_id": draft.get("id"),
        "day": day,
        "method": "deterministic_rule_based",
        "trigger": draft.get("trigger"),
        "draft_status": draft.get("status"),
        "down_stations": down_stations,
        "degraded_stations": degraded_stations,
        "overdue_orders": len(overdue),
        "urgent_orders": len(urgent),
        "explanations": explanations,
        "risks": risks,
        "recommendations": recommendations,
        "requires_approval": draft.get(
            "status"
        ) == "draft",
        "committed": draft.get("committed", False),
    }
