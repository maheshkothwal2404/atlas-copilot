from typing import Any

from atlas.ingest.schemas import CorpusRecord
from atlas.retrieval.chunker import chunk_record
from atlas.retrieval.vector_store import ChromaVectorStore


def make_record(
    record_id: str,
    content: str,
    *,
    source: str = "markdown",
    record_type: str = "document",
) -> CorpusRecord:
    return CorpusRecord(
        record_id=record_id,
        record_type=record_type,
        title=f"Title {record_id}",
        content=content,
        source=source,
    )


class FakeCollection:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}
        self.last_where: dict[str, Any] | None = None

    def get(self) -> dict[str, list[str]]:
        return {"ids": list(self.items)}

    def delete(self, *, ids: list[str]) -> None:
        for item_id in ids:
            self.items.pop(item_id, None)

    def add(
        self,
        *,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, str | int]],
    ) -> None:
        for item_id, document, metadata in zip(
            ids,
            documents,
            metadatas,
            strict=True,
        ):
            self.items[item_id] = {
                "document": document,
                "metadata": metadata,
                "distance": 0.2,
            }

    def count(self) -> int:
        return len(self.items)

    def query(
        self,
        *,
        query_texts: list[str],
        n_results: int,
        where: dict[str, Any] | None = None,
    ) -> dict[str, list[list[Any]]]:
        self.last_where = where
        items = list(self.items.values())
        if where and "$and" in where:
            filters = where["$and"]
        elif where:
            filters = [where]
        else:
            filters = []
        items = [
            item
            for item in items
            if all(
                item["metadata"].get(key) == value
                for filter_item in filters
                for key, value in filter_item.items()
            )
        ][:n_results]

        return {
            "documents": [[item["document"] for item in items]],
            "metadatas": [[item["metadata"] for item in items]],
            "distances": [[item["distance"] for item in items]],
        }


def test_chunk_record_splits_long_text_with_overlap():
    record = make_record(
        "long-guide",
        " ".join(f"word-{index}" for index in range(40)),
    )

    chunks = chunk_record(record, chunk_size=60, overlap=10)

    assert len(chunks) > 1
    assert all(len(chunk) <= 60 for chunk in chunks)
    assert all(chunk.strip() for chunk in chunks)


def test_chunk_record_rejects_invalid_overlap():
    record = make_record("guide", "Short content.")

    try:
        chunk_record(record, chunk_size=10, overlap=10)
    except ValueError as error:
        assert "overlap" in str(error)
    else:
        raise AssertionError("Invalid overlap should be rejected.")


def test_vector_store_applies_metadata_filters_and_relevance_cutoff():
    collection = FakeCollection()
    store = ChromaVectorStore(collection=collection)  # type: ignore[arg-type]
    store.replace(
        [
            make_record("doc-1", "Password reset details."),
            make_record(
                "ticket-1",
                "Ticket about password reset.",
                source="csv",
                record_type="ticket",
            ),
            make_record(
                "ticket-irrelevant",
                "Unrelated ticket content.",
                source="csv",
                record_type="ticket",
            ),
        ]
    )
    collection.items["ticket-irrelevant::0"]["distance"] = 0.9

    results = store.search(
        "How to reset a password?",
        source="csv",
        record_type="ticket",
    )

    assert collection.last_where == {
        "$and": [{"source": "csv"}, {"record_type": "ticket"}]
    }
    assert [record.record_id for record in results] == ["ticket-1"]


def test_vector_store_replaces_index_and_returns_empty_for_no_matches():
    collection = FakeCollection()
    store = ChromaVectorStore(collection=collection)  # type: ignore[arg-type]
    store.replace([make_record("doc-1", "A source record.")])
    store.replace([])

    assert store.search("Question") == []
    assert collection.count() == 0
