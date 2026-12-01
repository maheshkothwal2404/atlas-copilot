import pytest

from atlas.exceptions import ValidationError
from atlas.models import AgentRun, AgentStatus


def test_create_agent_run():
    agent = AgentRun(
        run_id="RUN001",
        agent_name="KnowledgeAgent",
        status=AgentStatus.COMPLETED,
        input_data="Find login guide",
        output_data="Login guide found",
    )

    assert agent.run_id == "RUN001"
    assert agent.agent_name == "KnowledgeAgent"
    assert agent.status == AgentStatus.COMPLETED


def test_agent_run_empty_id():
    with pytest.raises(ValidationError):
        AgentRun(
            run_id="",
            agent_name="KnowledgeAgent",
        )


def test_agent_run_empty_name():
    with pytest.raises(ValidationError):
        AgentRun(
            run_id="RUN001",
            agent_name="",
        )


def test_agent_run_default_status():
    agent = AgentRun(
        run_id="RUN002",
        agent_name="SupportAgent",
    )

    assert agent.status == AgentStatus.PENDING
