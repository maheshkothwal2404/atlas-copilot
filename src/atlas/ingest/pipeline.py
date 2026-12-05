from pathlib import Path

from atlas.ingest.csv_loader import load_csv
from atlas.ingest.markdown_loader import load_markdown
from atlas.ingest.quality import check_quality
from atlas.ingest.rest_loader import load_rest
from atlas.ingest.schemas import CorpusRecord


def run_pipeline(
    data_directory: Path,
    include_rest: bool = False,
) -> list[CorpusRecord]:
    """Load local records and optional REST data, then validate the corpus."""

    corpus: list[CorpusRecord] = []

    markdown_directory = data_directory / "markdown"
    csv_file = data_directory / "tickets.csv"

    print("Starting Atlas ingestion pipeline...")

    # 1. Load Markdown documents
    if markdown_directory.exists():
        markdown_records = load_markdown(markdown_directory)
        corpus.extend(markdown_records)

    # 2. Load CSV tickets
    if csv_file.exists():
        csv_records = load_csv(csv_file)
        corpus.extend(csv_records)

    # 3. Load REST API records when requested
    if include_rest:
        rest_records = load_rest()
        corpus.extend(rest_records)

    # 4. Validate corpus quality
    check_quality(corpus)

    print(f"Total records loaded: {len(corpus)}")

    return corpus
