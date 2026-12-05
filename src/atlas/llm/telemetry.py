import sqlite3
from pathlib import Path

from atlas.llm.provider import LLMResult

DATABASE_PATH = Path("data/llm_telemetry.db")


def initialize_telemetry() -> None:

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                model TEXT NOT NULL,
                input_tokens INTEGER NOT NULL,
                output_tokens INTEGER NOT NULL,
                estimated_cost_usd REAL NOT NULL,
                status TEXT NOT NULL
            )
            """
        )


def calculate_cost(result: LLMResult) -> float:

    from atlas.llm.config import settings

    input_cost = result.input_tokens * settings.llm_input_price_per_million / 1_000_000

    output_cost = (
        result.output_tokens * settings.llm_output_price_per_million / 1_000_000
    )

    return input_cost + output_cost


def save_telemetry(
    request_id: str,
    result: LLMResult,
    cost: float,
    status: str,
) -> None:

    initialize_telemetry()

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            INSERT INTO llm_telemetry (
                request_id,
                model,
                input_tokens,
                output_tokens,
                estimated_cost_usd,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                result.model,
                result.input_tokens,
                result.output_tokens,
                cost,
                status,
            ),
        )
