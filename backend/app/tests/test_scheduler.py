"""Tests for the daily market-price scheduler."""

from datetime import datetime as RealDateTime
from types import SimpleNamespace

import pytest

from backend.app.background_tasks import scheduler as price_scheduler


def test_start_scheduler_registers_daily_ist_job(monkeypatch) -> None:
    registered: dict[str, object] = {}
    started = False

    def fake_add_job(func, **kwargs) -> None:
        registered.update(func=func, **kwargs)

    def fake_start() -> None:
        nonlocal started
        started = True

    monkeypatch.setattr(price_scheduler.scheduler, "add_job", fake_add_job)
    monkeypatch.setattr(price_scheduler.scheduler, "start", fake_start)

    price_scheduler.start_scheduler()

    trigger = registered["trigger"]
    now = price_scheduler.IST.localize(RealDateTime(2026, 12, 8, 12, 0))
    next_run = trigger.get_next_fire_time(None, now)
    assert registered["id"] == "daily_price_ingestion"
    assert started
    assert next_run.hour == 0
    assert next_run.minute == 30
    assert next_run.tzinfo.zone == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_daily_job_ingests_previous_ist_date(monkeypatch) -> None:
    target_dates: list[str] = []
    session = SimpleNamespace(closed=False)
    session.close = lambda: setattr(session, "closed", True)

    class FrozenDateTime:
        @staticmethod
        def now(tz):
            return tz.localize(RealDateTime(2026, 12, 8, 0, 20))

    async def fake_ingestion(db, *, target_date):
        target_dates.append(target_date)
        return SimpleNamespace(
            records_fetched=1,
            records_inserted=1,
            records_skipped=0,
            status="success",
        )

    monkeypatch.setattr(price_scheduler, "datetime", FrozenDateTime)
    monkeypatch.setattr(price_scheduler, "SessionLocal", lambda: session)
    monkeypatch.setattr(price_scheduler, "run_daily_ingestion", fake_ingestion)

    await price_scheduler._daily_price_job()

    assert target_dates == ["07/12/2026"]
    assert session.closed
