from dataclasses import dataclass

from atlas.exceptions import ValidationError


@dataclass(frozen=True)
class Answer:
    """Immutable answer containing a response and its supporting citations."""

    answer_id: str
    question: str
    response: str
    citations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Require nonblank answer fields and citation values."""

        if not self.answer_id.strip():
            raise ValidationError("Answer ID cannot be empty")

        if not self.question.strip():
            raise ValidationError("Question cannot be empty")

        if not self.response.strip():
            raise ValidationError("Response cannot be empty")

        if any(not citation.strip() for citation in self.citations):
            raise ValidationError("Citation cannot be empty")
