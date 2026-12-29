from dataclasses import dataclass

from atlas.ingest.schemas import CorpusRecord


@dataclass(frozen=True)
class ExtractionExpectations:
    severity: str
    category: str
    entities: tuple[str, ...]
    summary_phrases: tuple[str, ...]


@dataclass(frozen=True)
class ExtractionCase:
    case_id: str
    ticket_text: str
    expected: ExtractionExpectations


@dataclass(frozen=True)
class QAExpectations:
    required_facts: tuple[str, ...]
    citations: tuple[str, ...]


@dataclass(frozen=True)
class QACase:
    case_id: str
    question: str
    records: tuple[CorpusRecord, ...]
    expected: QAExpectations


type GoldenCase = ExtractionCase | QACase


GOLDEN_SET: tuple[GoldenCase, ...] = (
    ExtractionCase(
        case_id="extract-authentication-lockout",
        ticket_text=(
            "All employees are unable to sign in to the customer portal after "
            "a password reset. The page reports that the session has expired."
        ),
        expected=ExtractionExpectations(
            severity="high",
            category="authentication",
            entities=("customer portal",),
            summary_phrases=("sign in", "password reset"),
        ),
    ),
    ExtractionCase(
        case_id="extract-billing-duplicate",
        ticket_text=(
            "Invoice INV-204 was charged twice for the February subscription. "
            "Please refund the duplicate charge."
        ),
        expected=ExtractionExpectations(
            severity="medium",
            category="billing",
            entities=("INV-204",),
            summary_phrases=("charged twice", "February"),
        ),
    ),
    QACase(
        case_id="qa-password-reset",
        question="How can I reset my password?",
        records=(
            CorpusRecord(
                record_id="kb-passwords",
                record_type="document",
                title="Password reset",
                content=(
                    "Select Forgot password on the sign-in page. Atlas emails a "
                    "one-time reset link that is valid for 30 minutes."
                ),
                source="markdown",
            ),
        ),
        expected=QAExpectations(
            required_facts=("Forgot password", "sign-in page", "reset link"),
            citations=("kb-passwords",),
        ),
    ),
    QACase(
        case_id="qa-refund-timing",
        question="How long does an approved refund take?",
        records=(
            CorpusRecord(
                record_id="kb-refunds",
                record_type="document",
                title="Refund processing",
                content=(
                    "After approval, refunds are returned to the original "
                    "payment method within 5 business days."
                ),
                source="markdown",
            ),
        ),
        expected=QAExpectations(
            required_facts=("5 business days", "original payment method"),
            citations=("kb-refunds",),
        ),
    ),
)
