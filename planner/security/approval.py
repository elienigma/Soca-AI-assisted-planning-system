
from fastapi import HTTPException
from requests.exceptions import RequestException

from planner.realtime.engine import engine
from planner.security.audit import write_audit


def decide_plan(
    draft_id,
    decision,
    state_fingerprint,
    reason="",
):
    with engine.lock:

        draft = engine.latest

        if draft is None:
            raise HTTPException(
                404,
                "No production draft available",
            )

        if (
            draft["id"] != draft_id
            or draft.get("state_fingerprint")
            != state_fingerprint
        ):
            raise HTTPException(
                409,
                "Draft changed. Refresh and review again.",
            )

        if draft["status"] != "draft":
            raise HTTPException(
                409,
                "Draft already processed",
            )

        if decision not in ("approve", "reject"):
            raise HTTPException(
                400,
                "Invalid decision",
            )

        if decision == "reject":
            write_audit(
                "plan_rejected",
                {
                    "draft_id": draft_id,
                    "day": draft["day"],
                    "reason": reason,
                },
            )

            draft["status"] = "rejected"

            return {
                "status": "rejected",
                "draft_id": draft_id,
                "committed": False,
            }

        briefing = engine.factory.get_briefing()
        clock = engine.factory.get_clock()

        if (
            briefing["finished"]
            or clock["plan_submitted_today"]
            or briefing["day"] != draft["day"]
        ):
            raise HTTPException(
                409,
                "Factory day changed or plan already submitted",
            )

        if (
            engine.fingerprint(briefing)
            != draft["state_fingerprint"]
        ):
            raise HTTPException(
                409,
                "Factory conditions changed. Replanning required.",
            )

        validation = engine.factory.validate_plan(
            draft["plan"]
        )

        if validation.get("warnings"):
            raise HTTPException(
                409,
                "Validation warnings require a revised plan",
            )

        latest_briefing = (
            engine.factory.get_briefing()
        )

        if (
            engine.fingerprint(latest_briefing)
            != draft["state_fingerprint"]
        ):
            raise HTTPException(
                409,
                "Factory changed during validation",
            )

        write_audit(
            "plan_approval_requested",
            {
                "draft_id": draft_id,
                "day": draft["day"],
                "reason": reason,
                "summary": draft["after"],
                "state_fingerprint": state_fingerprint,
            },
        )

        draft["status"] = "submitting"

        try:
            result = engine.factory.submit_plan(
                draft["plan"]
            )

        except RequestException:
            draft["status"] = "submission_unknown"

            write_audit(
                "plan_submission_unknown",
                {
                    "draft_id": draft_id,
                    "day": draft["day"],
                },
            )

            raise HTTPException(
                502,
                "Submission outcome uncertain. Check factory state before retrying.",
            )

        draft["status"] = "committed"
        draft["committed"] = True

        write_audit(
            "plan_committed",
            {
                "draft_id": draft_id,
                "day": draft["day"],
                "reason": reason,
                "summary": draft["after"],
            },
        )

        return {
            "status": "committed",
            "draft_id": draft_id,
            "committed": True,
            "result": result,
        }
