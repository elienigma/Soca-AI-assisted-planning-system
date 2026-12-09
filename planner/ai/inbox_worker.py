
import threading
import time

from planner.api_client import FactoryClient
from planner.ai.inbox_agent import inbox_agent


stop_event = threading.Event()

worker_thread = None

worker_state = {
    "running": False,
    "last_error": None,
    "last_scan_seconds": None,
    "last_day": None,
}


def inbox_worker():
    factory = FactoryClient()

    worker_state["running"] = True

    try:
        while not stop_event.is_set():

            started = time.perf_counter()

            try:
                briefing = factory.get_briefing()

                day = briefing["day"]

                previous_day = worker_state["last_day"]

                if (
                    previous_day is not None
                    and day < previous_day
                ):
                    inbox_agent.reset()

                worker_state["last_day"] = day

                if not briefing.get("finished"):

                    master = factory.get_master(
                        refresh=True
                    )

                    inbox_agent.process_inbox(
                        master,
                        briefing,
                    )

                worker_state["last_error"] = None

            except Exception as error:

                worker_state["last_error"] = (
                    type(error).__name__
                )

            finally:

                worker_state["last_scan_seconds"] = round(
                    time.perf_counter() - started,
                    4,
                )

            stop_event.wait(5)

    finally:
        worker_state["running"] = False


def start_inbox_worker():
    global worker_thread

    if (
        worker_thread is not None
        and worker_thread.is_alive()
    ):
        return

    stop_event.clear()

    worker_thread = threading.Thread(
        target=inbox_worker,
        name="kenari-ai-inbox",
        daemon=True,
    )

    worker_thread.start()


def stop_inbox_worker():
    stop_event.set()


def inbox_worker_status():
    return {
        **worker_state,
        **inbox_agent.status(),
        "scan_interval_seconds": 5,
        "independent_of_replanning": True,
    }
