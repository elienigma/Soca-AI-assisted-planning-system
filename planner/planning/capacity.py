
def project_capacity(master, briefing, records, horizon=7):

    day = briefing["day"]
    last_day = briefing["last_day"]

    statuses = briefing.get("station_status", {})
    stations = master.get("stations", {})

    overtime_limit = master.get(
        "overtime", {}
    ).get("max_min_per_station_per_day", 120)

    overtime_cost = master.get(
        "overtime", {}
    ).get("cost_per_min", 3)

    recovery_estimates = {}

    # ======================================
    # EXTRACT MAINTENANCE RECOVERY ESTIMATES
    # ======================================

    for record in records:

        if record.get("status") != "interpreted":
            continue

        interpretation = record.get(
            "interpretation", {}
        )

        event = interpretation.get("event", {})

        if (
            event.get("requires_clarification")
            or interpretation.get("fallback")
        ):
            continue

        station = event.get("station")

        if station not in stations:
            continue

        event_type = event.get("event_type")

        if event_type == "machine_repair":
            recovery_estimates.pop(station, None)
            continue

        if event_type != "machine_breakdown":
            continue

        duration = event.get("duration_days")
        reported_day = record.get("day")

        if (
            duration is None
            or duration <= 0
            or reported_day is None
            or reported_day > day
        ):
            continue

        recovery_estimates[station] = {
            "reported_day": reported_day,
            "duration_days": duration,
            "estimated_return_day":
                reported_day + duration,
            "message_id": record.get("message_id"),
        }

    # ======================================
    # GENERATE CAPACITY PROJECTIONS
    # ======================================

    projections = []

    for station, details in sorted(stations.items()):

        status = str(
            statuses.get(station, "UNKNOWN")
        ).upper()

        normal_capacity = details[
            "capacity_min_per_day"
        ]

        recovery = recovery_estimates.get(station)

        estimated_return = None

        if status == "DOWN" and recovery:

            candidate = recovery[
                "estimated_return_day"
            ]

            if candidate > day:
                estimated_return = candidate

        daily_capacity = []

        for future_day in range(
            day,
            min(day + horizon, last_day + 1)
        ):

            if status == "UP":

                capacity = normal_capacity

                projected_status = (
                    "UP" if future_day == day
                    else "ASSUMED_UP"
                )

            elif status == "DOWN":

                if (
                    estimated_return is not None
                    and future_day >= estimated_return
                ):
                    capacity = normal_capacity
                    projected_status = "ESTIMATED_UP"

                elif future_day == day:
                    capacity = 0
                    projected_status = "DOWN"

                elif estimated_return is not None:
                    capacity = 0
                    projected_status = "ESTIMATED_DOWN"

                else:
                    capacity = None
                    projected_status = "UNKNOWN"

            elif status == "DEGRADED":

                if future_day == day:
                    capacity = int(
                        normal_capacity * 0.5
                    )
                    projected_status = "DEGRADED"

                else:
                    capacity = None
                    projected_status = "UNKNOWN"

            else:

                capacity = None
                projected_status = "UNKNOWN"

            # Overtime is advisory, not authorised.

            possible_overtime = (
                overtime_limit
                if projected_status in (
                    "UP",
                    "ASSUMED_UP",
                    "ESTIMATED_UP",
                )
                else 0
            )

            daily_capacity.append({
                "day": future_day,
                "status": projected_status,
                "regular_capacity_minutes": capacity,
                "potential_overtime_minutes":
                    possible_overtime,
                "maximum_overtime_cost_rm":
                    possible_overtime * overtime_cost,
                "estimated": (
                    future_day != day
                    or status == "DEGRADED"
                ),
            })

        projections.append({
            "station": station,
            "name": details.get("name", station),
            "current_status": status,
            "normal_capacity_minutes": normal_capacity,
            "estimated_return_day": estimated_return,
            "recovery_message_id": (
                recovery.get("message_id")
                if estimated_return is not None
                else None
            ),
            "daily_capacity": daily_capacity,
        })

    return {
        "current_day": day,
        "horizon_days": min(
            horizon,
            max(0, last_day - day + 1)
        ),
        "method": "maintenance_based_projection",
        "advisory_only": True,
        "stations": projections,
        "assumptions": [
            "Current machine status comes from the simulator.",
            "Recovery dates are estimates from maintenance messages.",
            "Recovery is not guaranteed until confirmed.",
            "Operational machines are assumed to remain available.",
            "Degraded capacity is estimated at 50 percent.",
            "Unknown recovery dates produce unknown future capacity.",
            "Overtime requires human approval.",
            "Future disruptions are not predicted.",
        ],
    }
