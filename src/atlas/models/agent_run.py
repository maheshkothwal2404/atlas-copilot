from dataclasses import dataclass
from enum import Enum

from atlas.exceptions import ValidationError


class AgentStatus(str, Enum):
    """Lifecycle states available to an agent run."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class AgentRun:
    """Immutable record of an agent execution and its input and output."""

    run_id: str
    agent_name: str
    status: AgentStatus = AgentStatus.PENDING
    input_data: str = ""
    output_data: str | None = None

    def __post_init__(self) -> None:
        """Require nonblank run and agent identifiers."""

        if not self.run_id.strip():
            raise ValidationError("Run ID cannot be empty")

        if not self.agent_name.strip():
            raise ValidationError("Agent name cannot be empty")
