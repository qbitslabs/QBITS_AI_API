"""Export AI tables to CSV then truncate AI conversation state."""
from __future__ import annotations

import asyncio
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text

from app.db.session import engine

EXPORT_DIR = ROOT.parents[1] / "exports" / "clean-start-2026-12-04"
TABLES = [
    "ai_usage_logs",
    "summary_addons",
    "conversation_summaries",
    "messages",
    "conversations",
    "entities",
]


def cell(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value


async def main() -> None:
    if "--confirm-wipe" not in sys.argv:
        raise SystemExit("Refusing to run without --confirm-wipe")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    async with engine.begin() as conn:
        for table in TABLES:
            result = await conn.execute(text(f'SELECT * FROM "{table}"'))
            rows = result.mappings().all()
            path = EXPORT_DIR / f"ai-{table}.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                if not rows:
                    handle.write("_empty\n")
                    print(f"exported {table}: 0 rows")
                    continue
                keys = list(rows[0].keys())
                writer = csv.DictWriter(handle, fieldnames=keys)
                writer.writeheader()
                for row in rows:
                    writer.writerow({key: cell(row[key]) for key in keys})
            print(f"exported {table}: {len(rows)} rows")

        await conn.execute(
            text(
                "TRUNCATE TABLE "
                "ai_usage_logs, summary_addons, conversation_summaries, "
                "messages, conversations, entities "
                "RESTART IDENTITY CASCADE"
            )
        )
        leftover = await conn.execute(text("SELECT COUNT(*) AS n FROM entities"))
        print(f"wipe done. entities={leftover.scalar()}")


if __name__ == "__main__":
    os.chdir(ROOT)
    asyncio.run(main())
