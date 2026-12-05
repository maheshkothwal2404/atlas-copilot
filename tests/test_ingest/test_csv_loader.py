from atlas.ingest.csv_loader import load_csv


def test_load_csv(tmp_path):

    csv_file = tmp_path / "tickets.csv"

    csv_file.write_text(
        """ticket_id,title,description,status,created_at
T001,Login Issue,Unable to login,open,2026-12-01T10:00:00
""",
        encoding="utf-8",
    )

    records = load_csv(csv_file)

    assert len(records) == 1
    assert records[0].record_id == "T001"
    assert records[0].source == "csv"
