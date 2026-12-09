
import copy
import threading
import hashlib
import json

from datetime import datetime, timezone
from collections import deque

from planner.ai.event_parser import parse_event


class InboxAgent:

    def __init__(self):
        self.lock = threading.RLock()

        self.processed = set()
        self.processing = set()
        self.records = deque(maxlen=200)

    @staticmethod
    def message_key(message):
        payload = json.dumps(
            message,
            sort_keys=True,
            default=str,
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def process_inbox(self, master, briefing):
        results = []

        for message in briefing.get("inbox", []):

            key = self.message_key(message)

            with self.lock:
                if (
                    key in self.processed
                    or key in self.processing
                ):
                    continue

                self.processing.add(key)

            text = str(
                message.get("text", "")
            ).strip()

            if not text:
                with self.lock:
                    self.processing.discard(key)
                    self.processed.add(key)

                continue

            try:
                interpretation = parse_event(
                    text,
                    master,
                )

                record = {
                    "message_id": message.get("id"),
                    "day": message.get("day"),
                    "source": message.get("from_"),
                    "channel": message.get("channel"),
                    "message": text,
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "status": "interpreted",
                    "interpretation": interpretation,
                    "automatically_applied": False,
                }

            except Exception as error:
                record = {
                    "message_id": message.get("id"),
                    "day": message.get("day"),
                    "message": text,
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "status": "error",
                    "error": type(error).__name__,
                    "automatically_applied": False,
                }

            with self.lock:
                self.processing.discard(key)
                self.processed.add(key)
                self.records.append(record)

            results.append(record)

        return copy.deepcopy(results)

    def get_records(self):
        with self.lock:
            return copy.deepcopy(
                list(self.records)
            )

    def reset(self):
        with self.lock:
            self.processed.clear()
            self.records.clear()

    def status(self):
        with self.lock:
            return {
                "processed_messages": len(
                    self.processed
                ),
                "processing_messages": len(
                    self.processing
                ),
                "stored_records": len(
                    self.records
                ),
                "automatic_execution": False,
            }


inbox_agent = InboxAgent()
