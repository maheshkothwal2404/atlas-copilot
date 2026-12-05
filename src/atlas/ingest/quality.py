from collections import Counter

from atlas.ingest.schemas import CorpusRecord


def check_quality(records: list[CorpusRecord]) -> None:
    """Require a nonempty corpus with unique IDs and nonblank content."""

    if not records:
        raise ValueError("Corpus is empty")

    ids = [record.record_id for record in records]

    duplicates = [record_id for record_id, count in Counter(ids).items() if count > 1]

    if duplicates:
        raise ValueError(f"Duplicate record IDs found: {duplicates}")

    for record in records:
        if not record.title.strip():
            raise ValueError("Record title is empty")

        if not record.content.strip():
            raise ValueError("Record content is empty")

    print("Data quality checks passed")
