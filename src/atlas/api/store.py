from typing import Literal

from atlas.ingest.schemas import CorpusRecord
from atlas.retrieval.vector_store import ChromaVectorStore


class DocumentStore:
    def __init__(self, vector_store: ChromaVectorStore) -> None:
        self._records: list[CorpusRecord] = []
        self._vector_store = vector_store

    def save(self, records: list[CorpusRecord]) -> None:
        self._vector_store.replace(records)
        self._records = records

    def get_all(self) -> list[CorpusRecord]:
        return self._records

    def search(
        self,
        question: str,
        *,
        source: Literal["markdown", "csv", "rest"] | None = None,
        record_type: Literal["document", "ticket"] | None = None,
    ) -> list[CorpusRecord]:
        return self._vector_store.search(
            question,
            source=source,
            record_type=record_type,
        )

    def count(self) -> int:
        return len(self._records)


vector_store = ChromaVectorStore()
document_store = DocumentStore(vector_store)
