"""APScheduler-based daily ingestion trigger.

Runs ``run_daily_ingestion`` every day at **00:30 IST** (19:00 UTC) so
that the latest mandi prices are available before the market opens.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.app.core.database import SessionLocal
from backend.app.data_ingestion.market_price_ingestion import (
    run_daily_ingestion,
)

logger = logging.getLogger(__name__)

IST = pytz.timezone("Asia/Kolkata")
scheduler = AsyncIOScheduler(timezone=IST)


async def _daily_price_job() -> None:
    """Scheduled job: ingest the previous day's mandi prices."""
    db = SessionLocal()
    try:
        target_date = (datetime.now(IST).date() - timedelta(days=1)).strftime(
            "%d/%m/%Y"
        )
        log = await run_daily_ingestion(db, target_date=target_date)
        logger.info(
            "Daily ingestion complete: fetched=%d inserted=%d skipped=%d status=%s",
            log.records_fetched,
            log.records_inserted,
            log.records_skipped,
            log.status,
        )
    finally:
        db.close()


def start_scheduler() -> None:
    """Register the daily ingestion job and start the scheduler."""
    scheduler.add_job(
        _daily_price_job,
        trigger=CronTrigger(hour=0, minute=30, timezone=IST),
        id="daily_price_ingestion",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started — daily ingestion job registered (00:30 IST)"
    )
