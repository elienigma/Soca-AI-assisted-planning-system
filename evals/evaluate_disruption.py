import os
import json
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


FACTORY_URL = "http://127.0.0.1:8090"
PLANNER_URL = "http://127.0.0.1:8100"

TIMEOUT = 20
REPLAN_TIMEOUT = 15

RESULTS_DIR = Path("results")


def get_json(url):

    response = requests.get(
        url,
        headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")} if url.startswith(PLANNER_URL + "/") else {},
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


def post_json(url, payload=None):

    response = requests.post(
        url,
        headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")} if url.startswith(PLANNER_URL + "/") else {},
        json=payload,
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


def get_latest_draft():

    return get_json(
        f"{PLANNER_URL}/api/replan/latest"
    )


def wait_for_replan(event_id):

    deadline = time.perf_counter() + REPLAN_TIMEOUT

    while time.perf_counter() < deadline:

        response = requests.get(
            f"{PLANNER_URL}/api/replan/latest",
            headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")},
            timeout=5,
        )

        if response.status_code == 200:

            draft = response.json()

            event = draft.get("event") or {}

            if (
                draft.get("trigger") == "event_injected"
                and event.get("id") == event_id
            ):

                return draft

        time.sleep(0.1)

    raise TimeoutError(
        f"No automatic replan received for {event_id}"
    )


def evaluate_disruption():

    RESULTS_DIR.mkdir(exist_ok=True)

    clock = get_json(
        f"{FACTORY_URL}/clock"
    )

    if clock.get("mode") != "manual":

        raise RuntimeError(
            "Evaluation requires manual simulation mode"
        )

    briefing = get_json(
        f"{FACTORY_URL}/briefing"
    )

    if briefing["finished"]:

        raise RuntimeError(
            "Simulation has already finished"
        )

    if clock.get("plan_submitted_today"):

        raise RuntimeError(
            "A production plan has already been submitted"
        )

    day = briefing["day"]

    before = post_json(
        f"{PLANNER_URL}/api/replan"
    )

    if before.get("status") != "draft":

        raise RuntimeError(
            "Unable to generate initial production draft"
        )

    available_stations = [
        station
        for station, status
        in briefing["station_status"].items()
        if status == "UP"
        and any(
            run["station"] == station
            for run in before["plan"]["runs"]
        )
    ]

    if not available_stations:

        raise RuntimeError(
            "No operational station with scheduled runs"
        )

    station = available_stations[0]

    before_runs = [
        run
        for run in before["plan"]["runs"]
        if run["station"] == station
    ]

    print(f"Simulation day: {day}")
    print(f"Selected station: {station}")
    print(f"Original draft: {before['id']}")
    print(f"Original runs at station: {len(before_runs)}")

    disruption = {
        "type": "breakdown",
        "station": station,
        "loss": {
            str(day): 1440,
            str(day + 1): 1440,
        },
        "message": {
            "text": (
                f"Machine {station} breakdown "
                "for 2 days and cannot operate."
            ),
            "from": "Maintenance",
            "channel": "maintenance",
        },
    }

    started = time.perf_counter()

    injected = post_json(
        f"{FACTORY_URL}/inject",
        disruption,
    )

    event_id = injected["id"]

    print(f"Injected event: {event_id}")

    after = wait_for_replan(event_id)

    end_to_end_latency = (
        time.perf_counter() - started
    )

    after_briefing = get_json(
        f"{FACTORY_URL}/briefing"
    )

    after_clock = get_json(
        f"{FACTORY_URL}/clock"
    )

    after_runs = [
        run
        for run in after["plan"]["runs"]
        if run["station"] == station
    ]

    checks = {
        "event_injection_successful":
            injected.get("ok") is True,

        "automatic_replan_triggered":
            after["trigger"] == "event_injected",

        "draft_updated":
            after["id"] != before["id"],

        "affected_station_previously_scheduled":
            len(before_runs) > 0,

        "affected_station_down":
            after_briefing["station_status"][station]
            == "DOWN",

        "unavailable_station_removed":
            len(after_runs) == 0,

        "validation_warnings_absent":
            not after.get("warnings"),

        "human_approval_required":
            after["requires_approval"] is True,

        "automatic_commit_prevented":
            after["committed"] is False,

        "simulation_day_unchanged":
            after_clock["day"] == day,

        "plan_not_submitted":
            after_clock["plan_submitted_today"] is False,

        "internal_replan_under_5_seconds":
            after["latency_seconds"] < 5,

        "end_to_end_replan_under_5_seconds":
            end_to_end_latency < 5,
    }

    passed = sum(checks.values())

    result = {
        "evaluation": "automated_machine_disruption",
        "event_id": event_id,
        "day": day,
        "affected_station": station,
        "before_draft_id": before["id"],
        "after_draft_id": after["id"],
        "before": before["after"],
        "after": after["after"],
        "changes": after["changes"],
        "affected_station_runs_before":
            len(before_runs),
        "affected_station_runs_after":
            len(after_runs),
        "internal_replan_seconds":
            after["latency_seconds"],
        "end_to_end_replan_seconds":
            round(end_to_end_latency, 4),
        "checks": checks,
        "total_checks": len(checks),
        "passed_checks": passed,
        "failed_checks": len(checks) - passed,
        "pass_rate_pct": round(
            passed / len(checks) * 100, 2
        ),
        "committed": after["committed"],
    }

    evidence = {
        "evaluation": result,
        "injected_disruption": disruption,
        "before_draft": before,
        "after_draft": after,
    }

    destination = (
        RESULTS_DIR / "disruption_evaluation.json"
    )

    destination.write_text(
        json.dumps(evidence, indent=2),
        encoding="utf-8",
    )

    print("\nDISRUPTION EVALUATION")

    for name, passed_check in checks.items():

        status = "PASS" if passed_check else "FAIL"

        print(f"{status} | {name}")

    print("\nFINAL RESULTS")

    print(json.dumps(result, indent=2))

    print(f"\nSaved to: {destination}")

    if not all(checks.values()):

        raise SystemExit(1)


if __name__ == "__main__":

    evaluate_disruption()