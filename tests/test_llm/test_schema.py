import pytest
from pydantic import ValidationError

from atlas.llm.schemas import TicketSummary


def test_valid_summary():

    result = TicketSummary(
        severity="high",
        category="authentication",
        entities=["Login Portal"],
        summary="User cannot access the login portal.",
    )

    assert result.severity == "high"


def test_invalid_severity():

    with pytest.raises(ValidationError):
        TicketSummary(
            severity="urgent",
            category="authentication",
            entities=[],
            summary="User cannot access the login portal.",
        )


def test_invalid_category():

    with pytest.raises(ValidationError):
        TicketSummary(
            severity="high",
            category="unknown",
            entities=[],
            summary="User cannot access the login portal.",
        )


def test_short_summary():

    with pytest.raises(ValidationError):
        TicketSummary(
            severity="high",
            category="technical",
            entities=[],
            summary="Failed",
        )
