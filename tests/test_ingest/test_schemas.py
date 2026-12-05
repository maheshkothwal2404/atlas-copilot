import pytest
from pydantic import ValidationError

from atlas.ingest.schemas import CorpusRecord


def test_valid_corpus_record():

    record = CorpusRecord(
        record_id="DOC001",
        record_type="document",
        title="Password Reset",
        content="Reset password instructions",
        source="markdown",
    )

    assert record.record_id == "DOC001"


def test_empty_record_id():

    with pytest.raises(ValidationError):
        CorpusRecord(
            record_id="",
            record_type="document",
            title="Password Reset",
            content="Instructions",
            source="markdown",
        )


def test_invalid_source():

    with pytest.raises(ValidationError):
        CorpusRecord(
            record_id="DOC001",
            record_type="document",
            title="Password Reset",
            content="Instructions",
            source="invalid",
        )
