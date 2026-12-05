from pathlib import Path

from atlas.ingest import run_pipeline

data_directory = Path("data")

corpus = run_pipeline(
    data_directory=data_directory,
    include_rest=False,
)

print("\nNormalized Corpus:\n")

for record in corpus:
    print(record.model_dump_json(indent=2))
