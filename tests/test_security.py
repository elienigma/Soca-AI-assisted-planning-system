import os

import pytest
import requests
from dotenv import load_dotenv


load_dotenv()

BASE_URL = os.getenv("TEST_PLANNER_URL", "http://127.0.0.1:8100")
FACTORY_URL = os.getenv("TEST_FACTORY_URL", "http://127.0.0.1:8090")

APPROVAL_KEY = os.getenv("PLANNER_APPROVAL_KEY", "")

TIMEOUT = 20


def get_json(url):
    response = requests.get(url, headers={"X-Approval-Key": APPROVAL_KEY} if url.startswith(BASE_URL + "/") else {}, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def get_factory_state():
    return get_json(f"{FACTORY_URL}/briefing")


def get_draft():
    return get_json(f"{BASE_URL}/api/replan/latest")


def decision_payload(draft):
    return {
        "draft_id": draft["id"],
        "decision": "approve",
        "state_fingerprint": draft["state_fingerprint"],
        "reason": "Automated security regression test",
    }


# ==========================================
# AUTHORIZATION TESTS
# ==========================================

def test_missing_approval_key():

    draft = get_draft()

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        json=decision_payload(draft),
        timeout=TIMEOUT,
    )

    assert response.status_code == 401


def test_invalid_approval_key():

    draft = get_draft()

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        headers={"X-Approval-Key": "invalid-key"},
        json=decision_payload(draft),
        timeout=TIMEOUT,
    )

    assert response.status_code == 401


def test_authorized_audit_access():

    assert APPROVAL_KEY, "Approval key is not configured"

    response = requests.get(
        f"{BASE_URL}/api/audit",
        headers={"X-Approval-Key": APPROVAL_KEY},
        timeout=TIMEOUT,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ==========================================
# STALE AND TAMPERED DRAFT PROTECTION
# ==========================================

def test_stale_draft_rejected():

    assert APPROVAL_KEY

    draft = get_draft()
    payload = decision_payload(draft)

    payload["draft_id"] = draft["id"] + 100000

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        headers={"X-Approval-Key": APPROVAL_KEY},
        json=payload,
        timeout=TIMEOUT,
    )

    assert response.status_code == 409


def test_tampered_fingerprint_rejected():

    assert APPROVAL_KEY

    draft = get_draft()
    payload = decision_payload(draft)

    fingerprint = draft["state_fingerprint"]

    replacement = "0" if fingerprint[0] != "0" else "1"

    payload["state_fingerprint"] = (
        replacement + fingerprint[1:]
    )

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        headers={"X-Approval-Key": APPROVAL_KEY},
        json=payload,
        timeout=TIMEOUT,
    )

    assert response.status_code == 409


# ==========================================
# INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "field,value",
    [
        ("decision", "execute"),
        ("draft_id", -1),
        ("state_fingerprint", "invalid"),
        ("reason", "A" * 1001),
    ],
)
def test_invalid_decision_payload(field, value):

    assert APPROVAL_KEY

    draft = get_draft()
    payload = decision_payload(draft)

    payload[field] = value

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        headers={"X-Approval-Key": APPROVAL_KEY},
        json=payload,
        timeout=TIMEOUT,
    )

    assert response.status_code == 422


# ==========================================
# FACTORY STATE PROTECTION
# ==========================================

def test_unauthorized_request_does_not_modify_factory():

    before = get_factory_state()

    draft = get_draft()

    response = requests.post(
        f"{BASE_URL}/api/plan/decision",
        headers={"X-Approval-Key": "invalid-key"},
        json=decision_payload(draft),
        timeout=TIMEOUT,
    )

    after = get_factory_state()

    assert response.status_code == 401
    assert before == after


def test_preview_does_not_modify_factory():

    before = get_factory_state()

    response = requests.get(
        f"{BASE_URL}/api/plan/preview",
        headers={"X-Approval-Key": APPROVAL_KEY},
        timeout=TIMEOUT,
    )

    after = get_factory_state()

    assert response.status_code == 200
    assert response.json()["committed"] is False
    assert before == after


# ==========================================
# CREDENTIAL EXPOSURE
# ==========================================

@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/ai/status",
        "/api/health",
        "/api/realtime/status",
        "/dashboard",
        "/static/app.js",
    ],
)
def test_credentials_not_exposed(endpoint):

    response = requests.get(
        f"{BASE_URL}{endpoint}",
        headers={"X-Approval-Key": APPROVAL_KEY},
        timeout=TIMEOUT,
    )

    assert response.status_code == 200

    secrets = [
        os.getenv("OPENAI_API_KEY", ""),
        APPROVAL_KEY,
    ]

    for secret in secrets:

        if secret and len(secret) >= 8:

            if secret in response.text:
                pytest.fail(
                    "Credential exposure detected",
                    pytrace=False,
                )


def test_automatic_execution_disabled():

    ai = get_json(f"{BASE_URL}/api/ai/status")

    realtime = get_json(
        f"{BASE_URL}/api/realtime/status"
    )

    inbox = get_json(
        f"{BASE_URL}/api/ai/inbox/status"
    )

    assert ai["automatic_execution"] is False
    assert realtime["automatic_commit"] is False
    assert inbox["automatic_execution"] is False