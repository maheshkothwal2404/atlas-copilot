from datetime import datetime
from pathlib import Path
from typing import Literal

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.api.types import Metadata, Where

from atlas.ingest.schemas import CorpusRecord
from atlas.retrieval.chunker import chunk_record

TOP_K = 5
MAX_COSINE_DISTANCE = 0.65


class ChromaVectorStore:
    """Persistent local vector index for Atlas corpus chunks."""

    def __init__(
        self,
        persist_directory: Path = Path("data/chroma"),
        collection: Collection | None = None,
    ) -> None:
        if collection is None:
            client = chromadb.PersistentClient(path=str(persist_directory))
            collection = client.get_or_create_collection(
                name="atlas_corpus",
                metadata={"hnsw:space": "cosine"},
            )
        self._collection = collection

    def replace(self, records: list[CorpusRecord]) -> None:
        """Replace indexed corpus content with chunked records and metadata."""
        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[Metadata] = []

        for record in records:
            for chunk_index, chunk in enumerate(chunk_record(record)):
                ids.append(f"{record.record_id}::{chunk_index}")
                documents.append(chunk)
                metadatas.append(
                    {
                        "record_id": record.record_id,
                        "record_type": record.record_type,
                        "title": record.title,
                        "source": record.source,
                        "created_at": record.created_at.isoformat(),
                        "chunk_index": chunk_index,
                    }
                )

        existing_ids = self._collection.get()["ids"]
        if existing_ids:
            self._collection.delete(ids=existing_ids)
        if ids:
            self._collection.add(ids=ids, documents=documents, metadatas=metadatas)

    def search(
        self,
        question: str,
        *,
        source: Literal["markdown", "csv", "rest"] | None = None,
        record_type: Literal["document", "ticket"] | None = None,
    ) -> list[CorpusRecord]:
        """Return relevant source chunks, optionally filtered by metadata."""
        collection_size = self._collection.count()
        if collection_size == 0:
            return []

        where: Where | None = None
        if source is not None and record_type is not None:
            where = {"$and": [{"source": source}, {"record_type": record_type}]}
        elif source is not None:
            where = {"source": source}
        elif record_type is not None:
            where = {"record_type": record_type}

        results = self._collection.query(
            query_texts=[question],
            n_results=min(TOP_K, collection_size),
            where=where,
        )
        result_documents = results["documents"]
        result_metadatas = results["metadatas"]
        result_distances = results["distances"]
        if (
            result_documents is None
            or result_metadatas is None
            or result_distances is None
            or not result_documents
            or not result_metadatas
            or not result_distances
        ):
            return []

        chunks: list[CorpusRecord] = []
        for document, metadata, distance in zip(
            result_documents[0],
            result_metadatas[0],
            result_distances[0],
            strict=True,
        ):
            if document is None or distance is None:
                continue
            if distance > MAX_COSINE_DISTANCE:
                continue
            if metadata is None:
                continue
            record_id = metadata.get("record_id")
            title = metadata.get("title")
            source_value = metadata.get("source")
            record_type_value = metadata.get("record_type")
            created_at = metadata.get("created_at")
            if not (
                isinstance(record_id, str)
                and isinstance(title, str)
                and isinstance(source_value, str)
                and isinstance(record_type_value, str)
                and isinstance(created_at, str)
            ):
                continue
            if source_value == "markdown":
                record_source: Literal["markdown", "csv", "rest"] = "markdown"
            elif source_value == "csv":
                record_source = "csv"
            elif source_value == "rest":
                record_source = "rest"
            else:
                continue
            if record_type_value == "document":
                retrieved_record_type: Literal["document", "ticket"] = "document"
            elif record_type_value == "ticket":
                retrieved_record_type = "ticket"
            else:
                continue
            chunks.append(
                CorpusRecord(
                    record_id=record_id,
                    record_type=retrieved_record_type,
                    title=title,
                    content=document,
                    source=record_source,
                    created_at=datetime.fromisoformat(created_at),
                )
            )

        return chunks
