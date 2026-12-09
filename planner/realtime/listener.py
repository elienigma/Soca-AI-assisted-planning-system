
import json
import logging
import os
import threading
import queue

import requests
import sseclient

from planner.realtime.engine import engine


logger = logging.getLogger("kenari.realtime")

stop_event = threading.Event()

event_queue = queue.Queue(maxsize=1)

listener_thread = None
worker_thread = None

connected = False


def enqueue_event(event_type, data):
    item = (event_type, data)

    try:
        event_queue.put_nowait(item)

    except queue.Full:
        # Coalesce queued notifications.
        # Replanning always refreshes factory state.
        try:
            event_queue.get_nowait()
        except queue.Empty:
            pass

        try:
            event_queue.put_nowait(item)
        except queue.Full:
            pass


def planning_worker():
    while not stop_event.is_set():
        try:
            event_type, data = event_queue.get(
                timeout=1
            )

        except queue.Empty:
            continue

        try:
            engine.replan(
                trigger=event_type,
                event=data,
            )

        except Exception as exc:
            engine.record_error(exc)

            logger.warning(
                "Replanning failed: %s",
                type(exc).__name__,
            )


def listen():
    global connected

    base_url = os.getenv(
        "FACTORY_URL",
        "http://127.0.0.1:8090"
    ).rstrip("/")

    while not stop_event.is_set():
        try:
            with requests.get(
                f"{base_url}/events/stream",
                stream=True,
                timeout=(5, 25),
                headers={
                    "Accept": "text/event-stream"
                },
            ) as response:

                response.raise_for_status()

                connected = True

                client = sseclient.SSEClient(
                    response
                )

                for event in client.events():

                    if stop_event.is_set():
                        break

                    if event.event not in {
                        "hello",
                        "event_injected",
                        "day_started",
                        "reset",
                    }:
                        continue

                    try:
                        data = json.loads(
                            event.data or "{}"
                        )

                    except json.JSONDecodeError:
                        continue

                    enqueue_event(
                        event.event,
                        data,
                    )

        except Exception as exc:
            engine.record_error(exc)

            logger.warning(
                "SSE connection interrupted: %s",
                type(exc).__name__,
            )

        finally:
            connected = False

        stop_event.wait(3)


def start_listener():
    global listener_thread, worker_thread

    if listener_thread and listener_thread.is_alive():
        return

    stop_event.clear()

    worker_thread = threading.Thread(
        target=planning_worker,
        daemon=True,
        name="kenari-planning-worker",
    )

    listener_thread = threading.Thread(
        target=listen,
        daemon=True,
        name="kenari-sse-listener",
    )

    worker_thread.start()
    listener_thread.start()


def stop_listener():
    stop_event.set()


def listener_status():
    return {
        "connected": connected,
        "queued_events": event_queue.qsize(),
        "queue_capacity": 1,
        "listener_running": bool(
            listener_thread
            and listener_thread.is_alive()
        ),
        "worker_running": bool(
            worker_thread
            and worker_thread.is_alive()
        ),
    }
