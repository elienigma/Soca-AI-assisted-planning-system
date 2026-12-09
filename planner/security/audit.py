
import json
import os
import threading

from pathlib import Path
from datetime import datetime, timezone


audit_lock = threading.Lock()


def audit_path():
    return Path(
        os.getenv(
            "PLANNER_AUDIT_PATH",
            "results/audit.jsonl",
        )
    )


def write_audit(action, details=None):
    entry = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "action": action,
        "details": details or {},
    }

    path = audit_path()

    with audit_lock:
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with path.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(
                    entry,
                    ensure_ascii=False,
                ) + "\n"
            )

    return entry


def read_audit(limit=100):
    path = audit_path()

    if not path.exists():
        return []

    with audit_lock:
        with path.open(
            encoding="utf-8"
        ) as file:
            lines = file.readlines()[-limit:]

    entries = []

    for line in lines:
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return entries
