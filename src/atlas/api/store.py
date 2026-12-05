from atlas.ingest.schemas import CorpusRecord


class DocumentStore:

    def __init__(self) -> None:
        self._records: list[CorpusRecord] = []

    def save(self, records: list[CorpusRecord]) -> None:
        self._records = records

    def get_all(self) -> list[CorpusRecord]:
        return self._records

    def count(self) -> int:
        return len(self._records)


document_store = DocumentStore()
