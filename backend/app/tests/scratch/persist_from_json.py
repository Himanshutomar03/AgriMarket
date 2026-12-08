"""Load fetched mandi JSON and persist to PostgreSQL."""
import json
import os
from datetime import datetime

os.environ["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/agrimarket"

from backend.app.core.database import SessionLocal
from backend.app.data_ingestion.market_price_ingestion import persist_records
from backend.app.models.ingestion_log import IngestionLog

json_path = r"data/raw/mandi_prices_27_11_2026.json"
with open(json_path, encoding="utf-8-sig") as f:
    records = json.load(f)

print(f"Loaded {len(records)} records from JSON")

db = SessionLocal()
try:
    result = persist_records(db, records)
    print(f"Inserted : {result['inserted']}")
    print(f"Skipped  : {result['skipped']}")
    print(f"Total    : {result['total']}")

    log = IngestionLog(
        source="data.gov.in",
        target_date="27/11/2026",
        records_fetched=len(records),
        records_inserted=result["inserted"],
        records_skipped=result["skipped"],
        status="success",
        started_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
    )
    db.add(log)
    db.commit()
    print("Ingestion log saved to DB.")
finally:
    db.close()
