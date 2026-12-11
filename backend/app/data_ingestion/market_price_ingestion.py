"""Ingest daily mandi prices from data.gov.in and persist to PostgreSQL.

The pipeline has three stages:
1. **fetch_all_pages** – async paginated download from the government API.
2. **persist_records** – normalise raw JSON records, resolve Market / Crop
   foreign keys (get-or-create), and upsert into ``market_prices`` with
   deduplication via the unique constraint.
3. **run_daily_ingestion** – orchestrates fetch → persist → audit-log.
"""

from __future__ import annotations

import logging
from datetime import date, datetime

import httpx
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.crop import Crop
from backend.app.models.ingestion_log import IngestionLog
from backend.app.models.market import Market
from backend.app.models.market_price import MarketPrice

logger = logging.getLogger(__name__)

RESOURCE_URL = (
    f"https://api.data.gov.in/resource/{settings.data_gov_in_resource_id}"
)

# data.gov.in stalls requests using default httpx client headers.
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgriMarket/1.0",
    "Accept": "application/json",
}

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class PriceFeedError(RuntimeError):
    """Raised when the government market-price feed cannot be used."""


class PriceFeedNotConfiguredError(PriceFeedError):
    """Raised when the data.gov.in API key is missing."""


# ---------------------------------------------------------------------------
# Stage 1 – Fetch
# ---------------------------------------------------------------------------


async def fetch_all_pages(
    *,
    target_date: str | None = None,
    state: str | None = None,
    commodity: str | None = None,
    limit: int = 10_000,
) -> list[dict]:
    """Paginate through **all** records for the given filters.

    Parameters
    ----------
    target_date:
        ``DD/MM/YYYY`` formatted date string passed as
        ``filters[arrival_date]``.
    state:
        Optional state filter, e.g. ``"Punjab"``.
    commodity:
        Optional commodity filter, e.g. ``"Wheat"``.
    limit:
        Records per page (data.gov.in caps at 10 000).

    Returns
    -------
    list[dict]
        The combined ``records`` arrays from every page.
    """
    if not settings.data_gov_in_api_key:
        raise PriceFeedNotConfiguredError(
            "Set DATA_GOV_IN_API_KEY to enable government price data."
        )

    all_records: list[dict] = []
    offset = 0

    async with httpx.AsyncClient(timeout=30.0, headers=DEFAULT_HEADERS) as client:
        while True:
            params: dict[str, str | int] = {
                "api-key": settings.data_gov_in_api_key,
                "format": "json",
                "limit": limit,
                "offset": offset,
            }
            if target_date:
                params["filters[arrival_date]"] = target_date
            if state:
                params["filters[state]"] = state
            if commodity:
                params["filters[commodity]"] = commodity

            response = await client.get(RESOURCE_URL, params=params)
            response.raise_for_status()
            payload = response.json()

            records = payload.get("records", [])
            all_records.extend(records)

            total = int(payload.get("total", 0))
            offset += limit
            if offset >= total or not records:
                break

    logger.info(
        "Fetched %d records for date=%s state=%s commodity=%s",
        len(all_records),
        target_date,
        state,
        commodity,
    )
    return all_records


# Keep a lightweight synchronous wrapper for backward compatibility with
# the existing ``/prices`` pass-through endpoint and test suite.


def fetch_daily_prices(
    *,
    limit: int = 10_000,
    offset: int = 0,
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    arrival_date: str | None = None,
) -> dict[str, object]:
    """Synchronous single-page fetch (kept for backward compatibility)."""
    if not settings.data_gov_in_api_key:
        raise PriceFeedNotConfiguredError(
            "Set DATA_GOV_IN_API_KEY to enable government price data."
        )

    params: dict[str, str | int] = {
        "api-key": settings.data_gov_in_api_key,
        "format": "json",
        "limit": limit,
        "offset": offset,
    }
    filters = {
        "state": state,
        "district": district,
        "market": market,
        "commodity": commodity,
        "arrival_date": arrival_date,
    }
    params.update(
        {f"filters[{name}]": value for name, value in filters.items() if value}
    )

    try:
        response = httpx.get(
            RESOURCE_URL, params=params, headers=DEFAULT_HEADERS, timeout=15.0
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise PriceFeedError(
            "The government market-price service request failed."
        ) from error

    try:
        payload = response.json()
    except ValueError as error:
        raise PriceFeedError(
            "The government market-price service returned invalid JSON."
        ) from error

    if not isinstance(payload, dict) or not isinstance(
        payload.get("records"), list
    ):
        raise PriceFeedError(
            "The government market-price service returned an unexpected response."
        )
    return payload


# ---------------------------------------------------------------------------
# Stage 2 – Normalise & persist
# ---------------------------------------------------------------------------

_market_cache: dict[tuple[str, str], int] = {}
_crop_cache: dict[str, int] = {}


def _parse_date(date_str: str) -> date:
    """Parse ``DD/MM/YYYY`` → :class:`datetime.date`."""
    return datetime.strptime(date_str.strip(), "%d/%m/%Y").date()


def _safe_float(value: object) -> float | None:
    """Best-effort cast to float; ``None`` on failure."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _get_or_create_market(db: Session, record: dict) -> int:
    """Resolve a Market row (cached), creating one when needed."""
    name = record.get("market", "").strip()
    state_name = record.get("state", "").strip()
    district_name = record.get("district", "").strip()
    key = (name, state_name)

    if key in _market_cache:
        return _market_cache[key]

    market = db.query(Market).filter_by(name=name, state=state_name).first()
    if market is None:
        market = Market(
            name=name, state=state_name, district=district_name, is_active=True
        )
        db.add(market)
        db.flush()

    _market_cache[key] = market.id
    return market.id


def _get_or_create_crop(db: Session, record: dict) -> int:
    """Resolve a Crop row (cached), creating one when needed."""
    name = record.get("commodity", "").strip()

    if name in _crop_cache:
        return _crop_cache[name]

    crop = db.query(Crop).filter_by(name=name).first()
    if crop is None:
        crop = Crop(name=name, is_active=True)
        db.add(crop)
        db.flush()

    _crop_cache[name] = crop.id
    return crop.id


def persist_records(db: Session, records: list[dict]) -> dict[str, int]:
    """Normalise raw API records and upsert into ``market_prices``.

    Returns ``{"inserted": …, "skipped": …, "total": …}``.
    """
    inserted = 0
    skipped = 0

    for record in records:
        try:
            market_id = _get_or_create_market(db, record)
            crop_id = _get_or_create_crop(db, record)
            price_date = _parse_date(record.get("arrival_date", ""))
            variety = record.get("variety", "").strip() or None
            grade = record.get("grade", "").strip() or None

            existing = (
                db.query(MarketPrice)
                .filter_by(
                    market_id=market_id,
                    crop_id=crop_id,
                    variety=variety,
                    price_date=price_date,
                )
                .first()
            )
            if existing is not None:
                skipped += 1
                continue

            db.add(
                MarketPrice(
                    market_id=market_id,
                    crop_id=crop_id,
                    variety=variety,
                    grade=grade,
                    price_date=price_date,
                    min_price=_safe_float(record.get("min_price")),
                    max_price=_safe_float(record.get("max_price")),
                    modal_price=_safe_float(record.get("modal_price")),
                    unit="Quintal",
                    source="data.gov.in",
                )
            )
            db.flush()
            inserted += 1
        except Exception:
            logger.exception("Failed to process record: %s", record)
            skipped += 1

    db.commit()
    return {"inserted": inserted, "skipped": skipped, "total": len(records)}


# ---------------------------------------------------------------------------
# Stage 3 – Orchestrate
# ---------------------------------------------------------------------------


async def run_daily_ingestion(
    db: Session,
    *,
    target_date: str | None = None,
    state: str | None = None,
    commodity: str | None = None,
) -> IngestionLog:
    """Full pipeline: fetch → normalise → persist → audit-log.

    Parameters
    ----------
    db:
        Active SQLAlchemy session.
    target_date:
        ``DD/MM/YYYY`` date to ingest; defaults to today.
    state:
        Optional state filter forwarded to the API.
    commodity:
        Optional commodity filter forwarded to the API.
    """
    if target_date is None:
        target_date = date.today().strftime("%d/%m/%Y")

    log_entry = IngestionLog(
        source="data.gov.in",
        target_date=target_date,
        started_at=datetime.utcnow(),
    )

    try:
        records = await fetch_all_pages(
            target_date=target_date, state=state, commodity=commodity
        )
        log_entry.records_fetched = len(records)

        result = persist_records(db, records)
        log_entry.records_inserted = result["inserted"]
        log_entry.records_skipped = result["skipped"]
        log_entry.status = "success"
    except Exception as exc:
        log_entry.status = "failed"
        log_entry.error_message = str(exc)[:1000]
        logger.exception("Daily ingestion failed for date=%s", target_date)
    finally:
        log_entry.completed_at = datetime.utcnow()
        db.add(log_entry)
        db.commit()

    return log_entry
