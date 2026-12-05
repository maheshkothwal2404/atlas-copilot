"""Print rows from the local LLM telemetry database."""

import sqlite3

connection = sqlite3.connect("data/llm_telemetry.db")

cursor = connection.cursor()

cursor.execute("SELECT * FROM llm_telemetry")

rows = cursor.fetchall()

for row in rows:
    print(row)

connection.close()
