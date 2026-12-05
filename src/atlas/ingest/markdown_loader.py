from pathlib import Path

import yaml

from atlas.ingest.schemas import CorpusRecord


def load_markdown(directory: Path) -> list[CorpusRecord]:
    """Load Markdown files with valid YAML frontmatter as corpus records."""
    records: list[CorpusRecord] = []

    for file_path in directory.glob("*.md"):
        try:
            text = file_path.read_text(encoding="utf-8")

            if not text.startswith("---"):
                print(f"Skipping {file_path.name}: missing frontmatter")
                continue

            parts = text.split("---", 2)

            if len(parts) != 3:
                print(f"Skipping {file_path.name}: invalid frontmatter")
                continue

            metadata = yaml.safe_load(parts[1]) or {}
            if not isinstance(metadata, dict):
                print(f"Skipping {file_path.name}: invalid frontmatter")
                continue

            record_id = metadata.get("id")
            title = metadata.get("title")
            if not isinstance(record_id, str) or not isinstance(title, str):
                print(f"Skipping {file_path.name}: missing or invalid id/title")
                continue

            content = parts[2].strip()

            record = CorpusRecord(
                record_id=record_id,
                record_type="document",
                title=title,
                content=content,
                source="markdown",
            )

            records.append(record)

        except (OSError, yaml.YAMLError, ValueError) as exc:
            print(f"Skipping {file_path.name}: {exc}")

    return records
