"""Import an archived mandi-price JSON file into PostgreSQL."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal
from backend.app.data_ingestion.market_price_ingestion import persist_records
from backend.app.models.ingestion_log import IngestionLog

DEFAULT_JSON_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "raw"
    / "mandi_prices_27_11_2026.json"
)


def load_price_records(path: Path) -> list[dict]:
    """Load and validate a JSON array of mandi-price records."""
    try:
        with path.open(encoding="utf-8-sig") as source:
            records = json.load(source)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read JSON price data from {path}") from error

    if not isinstance(records, list) or any(
        not isinstance(record, dict) for record in records
    ):
        raise ValueError("The JSON file must contain an array of price records.")
    return records


def import_price_records(db: Session, records: list[dict]) -> dict[str, int]:
    """Persist JSON records and write an ingestion audit entry."""
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    result = persist_records(db, records)
    dates = {
        str(record["arrival_date"])
        for record in records
        if record.get("arrival_date")
    }
    if not dates:
        target_date = "unknown"
    elif len(dates) == 1:
        target_date = next(iter(dates))
    else:
        target_date = "multiple"

    db.add(
        IngestionLog(
            source="mandi_json_import",
            target_date=target_date,
            records_fetched=len(records),
            records_inserted=result["inserted"],
            records_skipped=result["skipped"],
            status="success" if result["skipped"] == 0 else "partial",
            started_at=started_at,
            completed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )
    db.commit()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Import archived mandi prices into PostgreSQL."
    )
    parser.add_argument(
        "json_file",
        nargs="?",
        type=Path,
        default=DEFAULT_JSON_PATH,
        help="JSON file to import (defaults to the archived mandi data file).",
    )
    args = parser.parse_args(argv)

    records = load_price_records(args.json_file)
    db = SessionLocal()
    try:
        result = import_price_records(db, records)
    finally:
        db.close()

    print(
        f"Loaded {result['total']} records: "
        f"{result['inserted']} inserted, {result['skipped']} skipped."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
