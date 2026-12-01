class AtlasError(Exception):
    """Base exception for Atlas Copilot."""


class ValidationError(AtlasError, ValueError):
    """Raised when domain data is invalid."""


class NotFoundError(AtlasError):
    """Raised when a requested resource is not found."""


class IngestionError(AtlasError):
    """Raised when document ingestion fails."""


class AgentError(AtlasError):
    """Raised when agent execution fails."""
