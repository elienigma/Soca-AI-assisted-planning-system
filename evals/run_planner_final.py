
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from planner.api_client import FactoryClient
from planner.planning.production_optimizer import generate_plan


def run_scenario(scenario):
    factory = FactoryClient()

    factory.reset(f"{scenario}.json")

    latencies = []
    daily_results = []

    while True:
        briefing = factory.get_briefing()

        if briefing["finished"]:
            break

        master = factory.get_master(refresh=True)

        started = time.perf_counter()

        plan = generate_plan(master, briefing)

        validation = factory.validate_plan(plan)

        elapsed = time.perf_counter() - started
        latencies.append(elapsed)

        warnings = validation.get("warnings", [])

        result = factory.submit_plan(plan)

        report = factory.get_report()

        daily_results.append({
            "day": briefing["day"],
            "runs": len(plan["runs"]),
            "purchases": len(plan["purchases"]),
            "warnings": warnings,
            "planning_seconds": round(elapsed, 4),
            "total_cost": report["total_cost"],
        })

        print(
            f"Day {briefing['day']:02d} | "
            f"Runs: {len(plan['runs']):02d} | "
            f"Purchases: {len(plan['purchases']):02d} | "
            f"Cost: RM {report['total_cost']:,.2f} | "
            f"Latency: {elapsed:.3f}s",
            flush=True,
        )

        if factory.get_clock()["day"] <= briefing["day"]:
            raise RuntimeError(
                "Simulation did not advance after submission"
            )

    final_report = factory.get_report()

    final_report["evaluation"] = {
        "planner_version": "final",
        "average_planning_seconds": round(
            sum(latencies) / max(1, len(latencies)), 4
        ),
        "maximum_planning_seconds": round(
            max(latencies, default=0), 4
        ),
        "daily_results": daily_results,
    }

    output = Path("results")
    output.mkdir(exist_ok=True)

    destination = output / f"planner_final_{scenario}.json"

    destination.write_text(
        json.dumps(final_report, indent=2),
        encoding="utf-8",
    )

    print("\nFINAL REPORT")

    print(json.dumps({
        key: value
        for key, value in final_report.items()
        if key != "evaluation"
    }, indent=2))

    print(f"\nSaved to: {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=["practice1", "practice2"],
        required=True,
    )

    args = parser.parse_args()

    run_scenario(args.scenario)
