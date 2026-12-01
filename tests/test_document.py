import pytest

from atlas.exceptions import ValidationError
from atlas.models import Document


def test_create_document():
    document = Document(
        document_id="DOC001",
        title="Login Guide",
        content="Steps to resolve login issues",
        source="knowledge_base.pdf",
    )

    assert document.document_id == "DOC001"
    assert document.title == "Login Guide"
    assert document.source == "knowledge_base.pdf"


def test_document_empty_id():
    with pytest.raises(ValidationError):
        Document(
            document_id="",
            title="Login Guide",
            content="Login instructions",
            source="guide.pdf",
        )


def test_document_empty_title():
    with pytest.raises(ValidationError):
        Document(
            document_id="DOC001",
            title="",
            content="Login instructions",
            source="guide.pdf",
        )


def test_document_empty_content():
    with pytest.raises(ValidationError):
        Document(
            document_id="DOC001",
            title="Login Guide",
            content="",
            source="guide.pdf",
        )


def test_document_empty_source():
    with pytest.raises(ValidationError):
        Document(
            document_id="DOC001",
            title="Login Guide",
            content="Login instructions",
            source="",
        )
