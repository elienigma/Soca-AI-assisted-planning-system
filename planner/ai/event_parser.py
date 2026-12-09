
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from planner.ai.schemas import FactoryEvent

load_dotenv()

PROMPT_VERSION = "event_parser_v1"

PROMPT_PATH = (
    Path(__file__).parent
    / "prompts"
    / f"{PROMPT_VERSION}.txt"
)


def fake_parse(message, master):
    text = message.lower()

    patterns = {
        "machine_repair": [
            "repaired", "repair complete",
            "fixed", "sudah dibaiki", "pulih",
        ],
        "machine_breakdown": [
            "breakdown", "broken", "machine down",
            "rosak", "tergendala", "machine failure",
        ],
        "supplier_delay": [
            "delay", "delayed", "lewat", "tertunda",
        ],
        "engineering_change": [
            "ecn", "bom change", "engineering change",
            "tukar komponen",
        ],
        "quality_release": [
            "quality release", "hold released",
            "lulus pemeriksaan",
        ],
        "quality_hold": [
            "quality hold", "quarantine",
            "reject", "kuarantin",
        ],
        "customer_change": [
            "customer change", "reschedule",
            "cancel", "change quantity",
            "ubah kuantiti", "batal",
        ],
        "rush_order": [
            "rush", "urgent order", "pesanan segera",
        ],
    }

    event_type = "unknown"

    for event, keywords in patterns.items():
        if any(word in text for word in keywords):
            event_type = event
            break

    def find_entity(values):
        for value in sorted(values, key=len, reverse=True):
            if re.search(
                r"(?<![\w-])"
                + re.escape(value)
                + r"(?![\w-])",
                message,
                re.IGNORECASE,
            ):
                return value

        return None

    station = find_entity(master["stations"])
    material = find_entity(master["materials"])
    supplier = find_entity(master["suppliers"])
    product = find_entity(master["products"])

    order_match = re.search(
        r"\bO\d{4,}\b", message, re.IGNORECASE
    )

    duration_match = re.search(
        r"(\d+)\s*(?:days?|hari)\b", text
    )

    quantity_match = re.search(
        r"(\d+)\s*(?:units?|pcs|pieces|biji)\b",
        text,
    )

    due_match = re.search(
        r"(?:due|deadline|tarikh siap)"
        r"\s*(?:day|hari)?\s*(\d+)",
        text,
    )

    return FactoryEvent(
        event_type=event_type,
        station=station,
        material=material,
        supplier=supplier,
        product=product,
        order_id=(
            order_match.group().upper()
            if order_match else None
        ),
        duration_days=(
            int(duration_match.group(1))
            if duration_match else None
        ),
        quantity=(
            int(quantity_match.group(1))
            if quantity_match else None
        ),
        new_due_day=(
            int(due_match.group(1))
            if due_match else None
        ),
        confidence=(
            0.85 if event_type != "unknown" else 0.0
        ),
        requires_clarification=False,
        requires_approval=True,
        summary=f"Detected event: {event_type}",
    )


def live_parse(message, master):
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing")

    client = OpenAI(
        api_key=api_key,
        timeout=float(
            os.getenv("AI_TIMEOUT_SECONDS", "15")
        ),
        max_retries=int(
            os.getenv("AI_MAX_RETRIES", "1")
        ),
    )

    context = {
        "stations": list(master["stations"]),
        "materials": list(master["materials"]),
        "suppliers": list(master["suppliers"]),
        "products": list(master["products"]),
    }

    response = client.beta.chat.completions.parse(
        model=os.getenv(
            "OPENAI_MODEL", "gpt-4.1-mini"
        ),
        messages=[
            {
                "role": "system",
                "content": PROMPT_PATH.read_text(
                    encoding="utf-8"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Valid factory entities: {context}\n"
                    f"Operational message: {message}"
                ),
            },
        ],
        response_format=FactoryEvent,
    )

    event = response.choices[0].message.parsed

    if event is None:
        raise RuntimeError("No valid structured output")

    usage = response.usage

    return event, {
        "input_tokens": usage.prompt_tokens if usage else 0,
        "output_tokens": usage.completion_tokens if usage else 0,
        "total_tokens": usage.total_tokens if usage else 0,
    }


def validate_event(event, master):
    missing = []

    entity_fields = {
        "station": "stations",
        "material": "materials",
        "supplier": "suppliers",
        "product": "products",
    }

    for field, category in entity_fields.items():
        value = getattr(event, field)

        if value and value not in master[category]:
            setattr(event, field, None)
            missing.append(field)

    required = {
        "machine_breakdown": [
            "station", "duration_days",
        ],
        "machine_repair": ["station"],
        "supplier_delay": [
            "supplier", "duration_days",
        ],
        "engineering_change": [
            "product", "material",
        ],
        "quality_hold": ["material"],
        "quality_release": ["material"],
        "customer_change": ["order_id"],
        "rush_order": [
            "product", "quantity", "new_due_day",
        ],
    }

    for field in required.get(event.event_type, []):
        if getattr(event, field) is None:
            missing.append(field)

    if event.event_type == "unknown":
        missing.append("event_type")

    if event.event_type == "engineering_change":
        missing.append("complete_bom_change_details")

    if event.event_type == "supplier_delay":
        missing.append("affected_arrival_range")

    if event.event_type == "customer_change":
        if event.quantity is None and event.new_due_day is None:
            missing.append("requested_order_change")

    if event.confidence < 0.7:
        missing.append("event_confirmation")

    event.missing_fields = sorted(
        set(missing + event.missing_fields)
    )

    event.requires_clarification = (
        bool(event.missing_fields)
        or event.requires_clarification
    )

    # All interpreted events require review.
    event.requires_approval = True

    if event.requires_clarification:
        event.clarification_question = (
            "Please confirm: "
            + ", ".join(event.missing_fields)
        )

    return event


def parse_event(message, master):
    started = time.perf_counter()

    if not message.strip():
        raise ValueError("Message cannot be empty")

    if len(message) > 4000:
        raise ValueError("Message exceeds 4000 characters")

    provider = os.getenv(
        "LLM_PROVIDER", "fake"
    ).lower()

    usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
    }

    fallback = False

    if provider == "openai":
        try:
            event, usage = live_parse(message, master)

        except Exception:
            event = fake_parse(message, master)
            fallback = True

    elif provider == "fake":
        event = fake_parse(message, master)

    else:
        raise ValueError("Unsupported LLM provider")

    event = validate_event(event, master)

    if fallback:
        event.requires_clarification = True
        event.clarification_question = (
            "Live AI unavailable. Please review "
            "and confirm the fallback interpretation."
        )

    return {
        "event": event.model_dump(),
        "provider": "fake" if fallback else provider,
        "fallback": fallback,
        "prompt_version": PROMPT_VERSION,
        "latency_seconds": round(
            time.perf_counter() - started, 4
        ),
        "usage": usage,
        "applied": False,
    }
