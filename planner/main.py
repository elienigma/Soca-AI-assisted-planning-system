
import os

from fastapi import FastAPI, HTTPException, Request
from planner.security.auth import authorize, router as auth_router
from pydantic import BaseModel, Field
from requests.exceptions import RequestException

from planner.api_client import FactoryClient
from planner.planning.production_optimizer import generate_plan
from planner.planning.material_planner import calculate_requirements
from planner.planning.priority import rank_orders
from planner.planning.forecasting import (
    forecast_daily_demand,
    supplier_reliability,
)
from planner.ai.event_parser import parse_event
from planner.realtime.engine import engine
from planner.realtime.listener import (
    start_listener,
    stop_listener,
    listener_status,
)


app = FastAPI(
    title="Soca AI Production Planner",
    version="0.1.0",
)

app.middleware("http")(authorize)
app.include_router(auth_router)

factory = FactoryClient()


# ==========================================
# SYSTEM AND HEALTH ENDPOINTS
# ==========================================

@app.get("/")
def home():
    return {
        "system": "Soca AI Production Planner",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/api/health")
def health():
    try:
        clock = factory.get_clock()

        return {
            "planner": "online",
            "factory": "online",
            "clock": clock,
        }

    except RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        ) from exc


# ==========================================
# FACTORY DATA ENDPOINTS
# ==========================================

@app.get("/api/master")
def master():
    return factory.get_master()


@app.get("/api/briefing")
def briefing():
    return factory.get_briefing()


@app.get("/api/report")
def report():
    return factory.get_report()


# ==========================================
# MATERIAL AND PRODUCTION PLANNING
# ==========================================

@app.get("/api/materials")
def materials():
    return calculate_requirements(
        factory.get_master(),
        factory.get_briefing(),
    )


@app.get("/api/orders")
def orders():
    briefing = factory.get_briefing()

    return rank_orders(
        briefing["orders"],
        factory.get_master(),
        briefing["day"],
    )


@app.get("/api/plan/preview")
def preview_plan():
    master_data = factory.get_master()
    briefing_data = factory.get_briefing()

    if briefing_data["finished"]:
        raise HTTPException(
            status_code=409,
            detail="Scenario has finished",
        )

    plan = generate_plan(
        master_data,
        briefing_data,
    )

    validation = factory.validate_plan(plan)

    return {
        "plan": plan,
        "validation": validation,
        "committed": False,
    }


# ==========================================
# HISTORICAL FORECASTING
# ==========================================

@app.get("/api/forecast")
def get_forecast():
    return {
        "daily_material_demand": forecast_daily_demand(
            factory.get_master()
        ),
        "supplier_reliability": supplier_reliability(),
        "method": "historical_daily_average",
    }


# ==========================================
# AI AGENT AND EVENT INTERPRETATION
# ==========================================

class EventRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
    )


@app.post("/api/ai/interpret")
def interpret_event(request: EventRequest):
    try:
        return parse_event(
            request.message,
            factory.get_master(),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        ) from exc


@app.get("/api/ai/status")
def ai_status():
    return {
        "provider": os.getenv(
            "LLM_PROVIDER", "fake"
        ),
        "model": os.getenv(
            "OPENAI_MODEL", "gpt-4.1-mini"
        ),
        "api_key_configured": bool(
            os.getenv("OPENAI_API_KEY")
        ),
        "prompt_version": "event_parser_v1",
        "automatic_execution": False,
    }


# ==========================================
# REAL-TIME EVENT-DRIVEN REPLANNING
# ==========================================

@app.on_event("startup")
def startup_realtime():
    start_listener()


@app.on_event("shutdown")
def shutdown_realtime():
    stop_listener()


@app.get("/api/realtime/status")
def realtime_status():
    return {
        **listener_status(),
        **engine.status(),
    }


@app.post("/api/replan")
def manual_replan():
    try:
        return engine.replan(
            trigger="manual"
        )

    except RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        ) from exc


@app.get("/api/replan/latest")
def latest_replan():
    result = engine.get_latest()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No revised plan available",
        )

    return result


@app.get("/api/replan/history")
def replan_history():
    return engine.get_history()

# ==========================================
# INTERACTIVE PRODUCTION DASHBOARD
# ==========================================

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse


STATIC_DIR = Path(__file__).resolve().parent / "static"


app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)


@app.get("/dashboard")
def dashboard(request: Request):
    role = request.state.role
    if not role:
        return RedirectResponse("/login", status_code=303)
    template = (STATIC_DIR.parent / "dashboard.html").read_text(encoding="utf-8")
    return HTMLResponse(template.replace("{{role}}", role))

# ==========================================
# HUMAN APPROVAL AND SECURITY
# ==========================================

from typing import Literal

from planner.security.audit import read_audit
from planner.security.approval import decide_plan


class ApprovalRequest(BaseModel):
    draft_id: int = Field(ge=1)

    decision: Literal[
        "approve",
        "reject",
    ]

    state_fingerprint: str = Field(
        min_length=64,
        max_length=64,
    )

    reason: str = Field(
        default="",
        max_length=1000,
    )


@app.post("/api/plan/decision")
def plan_decision(
    request: ApprovalRequest,
):
    try:
        return decide_plan(
            draft_id=request.draft_id,
            decision=request.decision,
            state_fingerprint=request.state_fingerprint,
            reason=request.reason,
        )

    except RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        ) from exc


@app.get("/api/audit")
def audit_history():
    return read_audit()

# ==========================================
# AUTOMATIC AI INBOX INTERPRETATION
# ==========================================

from planner.ai.inbox_agent import inbox_agent

from planner.ai.inbox_worker import (
    start_inbox_worker,
    stop_inbox_worker,
    inbox_worker_status,
)


@app.on_event("startup")
def start_automatic_ai_inbox():
    start_inbox_worker()


@app.on_event("shutdown")
def stop_automatic_ai_inbox():
    stop_inbox_worker()


@app.get("/api/ai/inbox")
def get_ai_inbox():
    return inbox_agent.get_records()


@app.get("/api/ai/inbox/status")
def get_ai_inbox_status():
    return inbox_worker_status()

# ==========================================
# PRODUCTION DECISION EXPLANATIONS
# ==========================================

from planner.planning.explanations import explain_plan


@app.get("/api/replan/explanation")
def get_replan_explanation():

    draft = engine.get_latest()

    if draft is None:
        raise HTTPException(
            status_code=404,
            detail="No production draft available",
        )

    try:
        briefing = factory.get_briefing()

    except RequestException:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        )

    if (
        briefing.get("finished")
        or draft["day"] != briefing["day"]
        or draft.get("state_fingerprint")
        != engine.fingerprint(briefing)
    ):
        raise HTTPException(
            status_code=409,
            detail="Draft is outdated. Generate a revised plan.",
        )

    return explain_plan(draft, briefing)
# ==========================================
# FUTURE MACHINE CAPACITY PROJECTIONS
# ==========================================

from planner.planning.capacity import project_capacity


@app.get("/api/capacity")
def get_capacity_projection():

    try:
        master = factory.get_master(refresh=True)

        briefing = factory.get_briefing()

        records = inbox_agent.get_records()

        return project_capacity(
            master,
            briefing,
            records,
            horizon=7,
        )

    except RequestException:
        raise HTTPException(
            status_code=503,
            detail="Factory simulator unavailable",
        )