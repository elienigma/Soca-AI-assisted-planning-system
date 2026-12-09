
import copy
import threading
import time
import hashlib
import json

from datetime import datetime, timezone

from planner.api_client import FactoryClient
from planner.planning.production_optimizer import generate_plan


class ReplanningEngine:

    def __init__(self):
        self.factory = FactoryClient()
        self.lock = threading.RLock()

        self.latest = None
        self.history = []
        self.last_error = None
        self.replan_count = 0

    # ==========================================
    # FACTORY STATE FINGERPRINT
    # ==========================================

    @staticmethod
    def fingerprint(briefing):
        encoded = json.dumps(
            briefing,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        return hashlib.sha256(
            encoded
        ).hexdigest()

    # ==========================================
    # PRODUCTION PLAN SUMMARY
    # ==========================================

    @staticmethod
    def summarise(plan):
        return {
            "runs": len(plan["runs"]),
            "scheduled_units": sum(
                r["qty"] for r in plan["runs"]
            ),
            "purchases": len(plan["purchases"]),
            "overtime_minutes": sum(
                plan["overtime"].values()
            ),
            "expedited_purchases": sum(
                bool(p.get("expedite"))
                for p in plan["purchases"]
            ),
        }

    # ==========================================
    # REAL-TIME REPLANNING
    # ==========================================

    def replan(self, trigger="manual", event=None):
        with self.lock:
            started = time.perf_counter()

            master = self.factory.get_master(
                refresh=True
            )

            briefing = self.factory.get_briefing()

            if briefing["finished"]:
                return {
                    "status": "skipped",
                    "reason": "Scenario finished",
                }

            clock = self.factory.get_clock()

            if clock.get("plan_submitted_today"):
                return {
                    "status": "skipped",
                    "reason": "Daily plan already committed",
                }

            plan = generate_plan(master, briefing)

            validation = self.factory.validate_plan(
                plan
            )

            current_clock = self.factory.get_clock()

            if (
                current_clock["day"] != briefing["day"]
                or current_clock["finished"]
                or current_clock["plan_submitted_today"]
            ):
                return {
                    "status": "skipped",
                    "reason": "Factory clock changed during planning",
                }

            # Detect same-day factory state changes.
            current_briefing = self.factory.get_briefing()

            state_fingerprint = self.fingerprint(
                briefing
            )

            if (
                self.fingerprint(current_briefing)
                != state_fingerprint
            ):
                return {
                    "status": "skipped",
                    "reason": "Factory conditions changed during planning",
                }

            after = self.summarise(plan)

            before = None

            if (
                self.latest
                and self.latest["day"] == briefing["day"]
                and trigger != "reset"
            ):
                before = self.latest["after"]

            changes = {}

            if before:
                changes = {
                    key: after[key] - before[key]
                    for key in after
                }

            self.replan_count += 1

            result = {
                "id": self.replan_count,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "status": "draft",
                "trigger": trigger,
                "event": event,
                "day": briefing["day"],
                "state_fingerprint": state_fingerprint,
                "before": before,
                "after": after,
                "changes": changes,
                "plan": plan,
                "validation": validation,
                "warnings": validation.get(
                    "warnings", []
                ),
                "latency_seconds": round(
                    time.perf_counter() - started,
                    4
                ),
                "requires_approval": True,
                "committed": False,
            }

            self.latest = result
            self.last_error = None

            self.history.append({
                key: value
                for key, value in result.items()
                if key not in ("plan", "validation")
            })

            # Bound memory consumption.
            self.history = self.history[-100:]

            return copy.deepcopy(result)

    # ==========================================
    # REPLANNING STATE AND HISTORY
    # ==========================================

    def get_latest(self):
        with self.lock:
            return copy.deepcopy(self.latest)

    def get_history(self):
        with self.lock:
            return copy.deepcopy(self.history)

    def status(self):
        with self.lock:
            return {
                "replan_count": self.replan_count,
                "last_error": self.last_error,
                "latest_available": self.latest is not None,
                "automatic_commit": False,
            }

    def record_error(self, error):
        with self.lock:
            self.last_error = str(error)[:500]


engine = ReplanningEngine()
