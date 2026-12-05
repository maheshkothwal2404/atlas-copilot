import pytest

from atlas.ingest.quality import check_quality
from atlas.ingest.schemas import CorpusRecord


def create_record(record_id: str) -> CorpusRecord:

    return CorpusRecord(
        record_id=record_id,
        record_type="document",
        title="Test Document",
        content="Test Content",
        source="markdown",
    )


def test_quality_check_passes():

    records = [
        create_record("DOC001"),
        create_record("DOC002"),
    ]

    check_quality(records)


def test_duplicate_ids_fail():

    records = [
        create_record("DOC001"),
        create_record("DOC001"),
    ]

    with pytest.raises(ValueError):
        check_quality(records)


def test_empty_corpus_fails():

    with pytest.raises(ValueError):
        check_quality([])
