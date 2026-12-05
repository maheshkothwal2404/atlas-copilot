from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketSummary(BaseModel):
    """Validated structured summary of a support ticket."""

    model_config = ConfigDict(str_strip_whitespace=True)

    severity: Literal["low", "medium", "high", "critical"]

    category: Literal[
        "authentication",
        "technical",
        "billing",
        "account",
        "other",
    ]

    entities: list[str] = Field(default_factory=list)

    summary: str = Field(min_length=10, max_length=500)
