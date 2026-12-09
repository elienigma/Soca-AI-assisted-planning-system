import json
from pathlib import Path


RESULTS = Path("results")

SCENARIOS = [
    "practice1",
    "practice2",
]


def load_report(filename):
    path = RESULTS / filename

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def percentage_reduction(before, after):
    if before == 0:
        return None

    return round(
        (before - after) / before * 100,
        2,
    )


def compare_scenario(scenario):
    baseline = load_report(
        f"baseline_{scenario}.json"
    )

    final = load_report(
        f"planner_final_{scenario}.json"
    )

    baseline_cost = baseline["total_cost"]
    final_cost = final["total_cost"]

    baseline_kpi = baseline["kpi"]
    final_kpi = final["kpi"]

    metrics = {}

    for key in [
        "on_time",
        "on_time_pct",
        "orders_done",
        "orders_total",
        "open_orders",
        "late_days",
        "shortage_events",
        "shortage_units",
    ]:
        before = baseline_kpi[key]
        after = final_kpi[key]

        metrics[key] = {
            "baseline": before,
            "final": after,
            "change": round(after - before, 2),
        }

    return {
        "scenario": scenario,
        "baseline_cost": baseline_cost,
        "final_cost": final_cost,
        "cost_savings": round(
            baseline_cost - final_cost, 2
        ),
        "cost_reduction_pct": percentage_reduction(
            baseline_cost,
            final_cost,
        ),
        "baseline_cost_breakdown": baseline["cost"],
        "final_cost_breakdown": final["cost"],
        "metrics": metrics,
        "average_planning_seconds": final[
            "evaluation"
        ]["average_planning_seconds"],
        "maximum_planning_seconds": final[
            "evaluation"
        ]["maximum_planning_seconds"],
    }


def main():
    comparisons = [
        compare_scenario(scenario)
        for scenario in SCENARIOS
    ]

    baseline_total = sum(
        item["baseline_cost"]
        for item in comparisons
    )

    final_total = sum(
        item["final_cost"]
        for item in comparisons
    )

    combined_metrics = {}

    for key in [
        "on_time",
        "orders_done",
        "orders_total",
        "open_orders",
        "late_days",
        "shortage_events",
        "shortage_units",
    ]:
        before = sum(
            item["metrics"][key]["baseline"]
            for item in comparisons
        )

        after = sum(
            item["metrics"][key]["final"]
            for item in comparisons
        )

        combined_metrics[key] = {
            "baseline": before,
            "final": after,
            "change": after - before,
        }

    baseline_on_time = round(
        combined_metrics["on_time"]["baseline"]
        / combined_metrics["orders_total"]["baseline"]
        * 100,
        2,
    )

    final_on_time = round(
        combined_metrics["on_time"]["final"]
        / combined_metrics["orders_total"]["final"]
        * 100,
        2,
    )

    combined_metrics["on_time_pct"] = {
        "baseline": baseline_on_time,
        "final": final_on_time,
        "change_percentage_points": round(
            final_on_time - baseline_on_time,
            2,
        ),
    }

    report = {
        "evaluation": "final_baseline_comparison",
        "scenarios": comparisons,
        "combined": {
            "baseline_cost": round(
                baseline_total, 2
            ),
            "final_cost": round(
                final_total, 2
            ),
            "cost_savings": round(
                baseline_total - final_total, 2
            ),
            "cost_reduction_pct": percentage_reduction(
                baseline_total,
                final_total,
            ),
            "metrics": combined_metrics,
        },
    }

    destination = (
        RESULTS / "final_benchmark_comparison.json"
    )

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nFINAL BENCHMARK COMPARISON\n")

    for item in comparisons:
        print(item["scenario"].upper())

        print(
            f"Baseline: RM "
            f"{item['baseline_cost']:,.2f}"
        )

        print(
            f"Soca AI: RM "
            f"{item['final_cost']:,.2f}"
        )

        print(
            f"Savings: RM "
            f"{item['cost_savings']:,.2f}"
        )

        print(
            f"Cost reduction: "
            f"{item['cost_reduction_pct']}%"
        )

        print(
            f"Average planning latency: "
            f"{item['average_planning_seconds']}s"
        )

        print(
            f"Maximum planning latency: "
            f"{item['maximum_planning_seconds']}s"
        )

        print()

    print("COMBINED RESULTS")

    print(
        json.dumps(
            report["combined"],
            indent=2,
        )
    )

    print(f"\nSaved to: {destination}")


if __name__ == "__main__":
    main()