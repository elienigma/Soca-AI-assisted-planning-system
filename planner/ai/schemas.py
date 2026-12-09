
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class FactoryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: Literal[
        "machine_breakdown",
        "machine_repair",
        "supplier_delay",
        "engineering_change",
        "quality_hold",
        "quality_release",
        "customer_change",
        "rush_order",
        "unknown",
    ]

    station: str | None = None
    material: str | None = None
    supplier: str | None = None
    order_id: str | None = None
    product: str | None = None

    duration_days: int | None = Field(
        default=None, ge=0
    )

    quantity: int | None = Field(
        default=None, ge=0
    )

    new_due_day: int | None = Field(
        default=None, ge=1
    )

    confidence: float = Field(
        ge=0, le=1
    )

    requires_clarification: bool
    requires_approval: bool

    missing_fields: list[str] = Field(
        default_factory=list
    )

    summary: str
    clarification_question: str | None = None
