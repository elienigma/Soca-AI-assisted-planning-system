"""Dashboard sessions for the single-worker planner service."""
import os
import secrets
import time
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

router = APIRouter()
COOKIE = "soca_session"
LIFETIME = 8 * 60 * 60
sessions = {}
STATIC = Path(__file__).resolve().parents[1] / "static"


def matches(value, expected):
    return bool(expected) and secrets.compare_digest(value.encode(), expected.encode())


def session_role(request):
    token = request.cookies.get(COOKIE)
    session = sessions.get(token)
    if session and session[1] > time.monotonic():
        return session[0]
    sessions.pop(token, None)
    return None


async def authorize(request, call_next):
    path = request.url.path.rstrip("/")
    role = session_role(request)
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse({"detail": "Invalid request origin"}, status_code=403)
    if path.startswith("/api/") and path != "/api/health":
        if not role and matches(request.headers.get("X-Approval-Key", ""), os.getenv("PLANNER_APPROVAL_KEY", "")):
            role = "lead"
        if not role:
            return JSONResponse({"detail": "Sign in required"}, status_code=401)
        if request.method not in {"GET", "HEAD"} and role != "lead":
            return JSONResponse({"detail": "Lead access required"}, status_code=403)
    request.state.role = role
    response = await call_next(request)
    if path.startswith("/api/") or path in {"/dashboard", "/login", "/logout"}:
        response.headers["Cache-Control"] = "no-store"
    return response


class Login(BaseModel):
    role: Literal["lead", "planner"]
    password: str = Field(min_length=1, max_length=1024)


@router.get("/login")
def login_page():
    return FileResponse(STATIC / "login.html")


@router.post("/login")
async def login(data: Login, request: Request):
    lead = os.getenv("PLANNER_APPROVAL_KEY", "")
    viewer = os.getenv("PLANNER_VIEWER_PASSWORD", "")
    if matches(viewer, lead):
        raise HTTPException(503, "Configure distinct lead and planner passwords.")
    if not matches(data.password, lead if data.role == "lead" else viewer):
        raise HTTPException(401, "Incorrect role or password.")
    now = time.monotonic()
    for token, (_, expiry) in list(sessions.items()):
        if expiry <= now:
            del sessions[token]
    sessions.pop(request.cookies.get(COOKIE), None)
    token = secrets.token_urlsafe(32)
    sessions[token] = (data.role, now + LIFETIME)
    response = JSONResponse({"role": data.role})
    response.set_cookie(COOKIE, token, max_age=LIFETIME, httponly=True,
                        samesite="strict", secure=request.url.scheme == "https")
    return response


@router.post("/logout")
async def logout(request: Request):
    sessions.pop(request.cookies.get(COOKIE), None)
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(COOKIE)
    return response
