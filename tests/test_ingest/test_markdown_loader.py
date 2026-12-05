from atlas.ingest.markdown_loader import load_markdown


def test_load_markdown(tmp_path):

    markdown_file = tmp_path / "test.md"

    markdown_file.write_text(
        """---
id: DOC001
title: Password Reset
---

Reset your password using the login page.
""",
        encoding="utf-8",
    )

    records = load_markdown(tmp_path)

    assert len(records) == 1
    assert records[0].record_id == "DOC001"
    assert records[0].source == "markdown"
