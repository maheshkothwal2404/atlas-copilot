import pytest

from atlas.exceptions import ValidationError
from atlas.models import Ticket, TicketStatus


def test_create_ticket():

    ticket = Ticket(
        ticket_id="TICKET001",
        title="Login Issue",
        description="Unable to log in",
    )

    assert ticket.ticket_id == "TICKET001"
    assert ticket.status == TicketStatus.OPEN


def test_ticket_empty_id():

    with pytest.raises(ValidationError):
        Ticket(
            ticket_id="",
            title="Login Issue",
            description="Unable to log in",
        )


def test_ticket_empty_title():

    with pytest.raises(ValidationError):
        Ticket(
            ticket_id="TICKET001",
            title="",
            description="Unable to log in",
        )


def test_ticket_empty_description():

    with pytest.raises(ValidationError):
        Ticket(
            ticket_id="TICKET001",
            title="Login Issue",
            description="",
        )
