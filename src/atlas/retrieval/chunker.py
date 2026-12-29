from atlas.ingest.schemas import CorpusRecord

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def chunk_record(
    record: CorpusRecord,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Split a record into overlapping chunks at natural text boundaries."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    text = record.content.strip()
    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            midpoint = start + chunk_size // 2
            boundary = max(
                text.rfind("\n\n", midpoint, end),
                text.rfind("\n", midpoint, end),
                text.rfind(". ", midpoint, end),
                text.rfind(" ", midpoint, end),
            )
            if boundary > start:
                end = boundary + (2 if text[boundary : boundary + 2] == ". " else 0)

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)

    return chunks
