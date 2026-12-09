import os
import pytest
import requests
from dotenv import load_dotenv

load_dotenv()


PLANNER_URL = os.getenv(
    "TEST_PLANNER_URL",
    "http://127.0.0.1:8100"
)

FACTORY_URL = os.getenv(
    "TEST_FACTORY_URL",
    "http://127.0.0.1:8090"
)

TIMEOUT = 20


def get_json(path, base_url=PLANNER_URL):
    response = requests.get(
        f"{base_url}{path}",
        headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")} if base_url == PLANNER_URL else {},
        timeout=TIMEOUT
    )

    assert response.status_code == 200, response.text

    return response.json()


# ==========================================
# FACTORY CONNECTIVITY
# ==========================================

def test_factory_clock():
    data = get_json("/clock", FACTORY_URL)

    assert "day" in data
    assert data["day"] >= 1


def test_planner_health():
    get_json("/api/health")


def test_master_data():
    data = get_json("/api/master")

    assert "stations" in data
    assert "products" in data
    assert "materials" in data
    assert len(data["stations"]) == 6


def test_factory_briefing():
    data = get_json("/api/briefing")

    assert "day" in data
    assert "orders" in data
    assert "stock" in data
    assert "station_status" in data


def test_factory_report():
    data = get_json("/api/report")

    assert "total_cost" in data
    assert "kpi" in data
    assert data["total_cost"] >= 0


# ==========================================
# PRODUCTION AND FORECASTING
# ==========================================

def test_material_requirements():
    data = get_json("/api/materials")

    assert isinstance(data, (list, dict))
    assert len(data) > 0


def test_order_queue():
    data = get_json("/api/orders")

    assert isinstance(data, (list, dict))


def test_historical_forecast():
    data = get_json("/api/forecast")

    assert "daily_material_demand" in data
    assert "supplier_reliability" in data

    assert len(data["daily_material_demand"]) > 0
    assert len(data["supplier_reliability"]) > 0


def test_plan_preview():
    data = get_json("/api/plan/preview")

    assert "plan" in data
    assert "validation" in data
    assert data["committed"] is False

    assert "runs" in data["plan"]
    assert "purchases" in data["plan"]
    assert "overtime" in data["plan"]


# ==========================================
# REAL-TIME REPLANNING
# ==========================================

def test_realtime_connection():
    data = get_json("/api/realtime/status")

    assert data["connected"] is True
    assert data["listener_running"] is True
    assert data["worker_running"] is True
    assert data["automatic_commit"] is False
    assert data["last_error"] is None


def test_latest_production_draft():
    data = get_json("/api/replan/latest")

    assert "plan" in data
    assert "validation" in data
    assert "latency_seconds" in data

    assert data["requires_approval"] is True
    assert data["committed"] is False


def test_replanning_latency():
    data = get_json("/api/replan/latest")

    assert data["latency_seconds"] < 5


def test_draft_fingerprint():
    data = get_json("/api/replan/latest")

    fingerprint = data["state_fingerprint"]

    assert len(fingerprint) == 64

    assert all(
        character in "0123456789abcdef"
        for character in fingerprint
    )


def test_replanning_history():
    data = get_json("/api/replan/history")

    assert isinstance(data, list)
    assert len(data) >= 1


# ==========================================
# AI CONFIGURATION AND BACKGROUND WORKER
# ==========================================

def test_ai_configuration():
    data = get_json("/api/ai/status")

    assert data["provider"] in ["fake", "openai"]
    assert data["automatic_execution"] is False
    assert data["prompt_version"]

    if data["provider"] == "openai":
        assert data["api_key_configured"] is True


def test_ai_inbox_worker():
    data = get_json("/api/ai/inbox/status")

    assert data["running"] is True
    assert data["last_error"] is None
    assert data["automatic_execution"] is False
    assert data["independent_of_replanning"] is True


def test_ai_inbox_records():
    data = get_json("/api/ai/inbox")

    assert isinstance(data, list)

    for record in data:
        assert record["automatically_applied"] is False


# ==========================================
# DECISION EXPLANATIONS AND CAPACITY
# ==========================================

def test_decision_explanation():
    data = get_json("/api/replan/explanation")

    assert data["method"] == "deterministic_rule_based"

    assert isinstance(data["explanations"], list)
    assert isinstance(data["risks"], list)
    assert isinstance(data["recommendations"], list)

    assert data["requires_approval"] is True
    assert data["committed"] is False


def test_machine_capacity_endpoint():
    data = get_json("/api/capacity")

    assert isinstance(data, dict)
    assert len(data) > 0


# ==========================================
# SECURITY
# ==========================================

def test_audit_requires_authentication():
    response = requests.get(
        f"{PLANNER_URL}/api/audit",
        timeout=TIMEOUT
    )

    assert response.status_code == 401


def test_audit_rejects_invalid_key():
    response = requests.get(
        f"{PLANNER_URL}/api/audit",
        headers={
            "X-Approval-Key": "invalid-test-key"
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 401


def test_approval_rejects_unauthorised_request():
    draft = get_json("/api/replan/latest")

    response = requests.post(
        f"{PLANNER_URL}/api/plan/decision",
        headers={
            "X-Approval-Key": "invalid-test-key"
        },
        json={
            "draft_id": draft["id"],
            "decision": "approve",
            "state_fingerprint": draft["state_fingerprint"],
            "reason": "Automated security test"
        },
        timeout=TIMEOUT
    )

    assert response.status_code == 401


def test_empty_ai_message_rejected():
    response = requests.post(
        f"{PLANNER_URL}/api/ai/interpret",
        headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")},
        json={"message": ""},
        timeout=TIMEOUT
    )

    assert response.status_code == 422


def test_oversized_ai_message_rejected():
    response = requests.post(
        f"{PLANNER_URL}/api/ai/interpret",
        headers={"X-Approval-Key": os.getenv("PLANNER_APPROVAL_KEY", "")},
        json={"message": "A" * 4001},
        timeout=TIMEOUT
    )

    assert response.status_code == 422


# ==========================================
# DASHBOARD
# ==========================================

def test_dashboard_available():
    response = requests.get(
        f"{PLANNER_URL}/dashboard",
        timeout=TIMEOUT
    )

    assert response.status_code == 200
    assert response.url.endswith("/login")
    assert "Sign in" in response.text


@pytest.mark.parametrize(
    "filename",
    ["style.css", "app.js"]
)
def test_dashboard_static_files(filename):
    response = requests.get(
        f"{PLANNER_URL}/static/{filename}",
        timeout=TIMEOUT
    )

    assert response.status_code == 200
    assert len(response.content) > 0