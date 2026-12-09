
import os
import secrets

from fastapi import Header, HTTPException


def require_approval_key(
    x_approval_key: str = Header(default="")
):
    expected = os.getenv(
        "PLANNER_APPROVAL_KEY", ""
    )

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Approval security not configured",
        )

    if not secrets.compare_digest(
        x_approval_key.encode("utf-8"),
        expected.encode("utf-8"),
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid approval credentials",
        )

    return True
