"""Price endpoints: live pass-through, persisted daily/historical, and admin ingest."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db
from backend.app.data_ingestion.market_price_ingestion import (
    PriceFeedError,
    PriceFeedNotConfiguredError,
    fetch_daily_prices,
    run_daily_ingestion,
)
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.market_price import MarketPrice

router = APIRouter(prefix="/prices", tags=["prices"])


# ── Live pass-through (backward-compatible) ───────────────────────────────


@router.get("/")
def get_prices(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    arrival_date: str | None = None,
) -> dict[str, object]:
    """Pass-through proxy to data.gov.in (original endpoint)."""
    try:
        return fetch_daily_prices(
            limit=limit,
            offset=offset,
            state=state,
            district=district,
            market=market,
            commodity=commodity,
            arrival_date=arrival_date,
        )
    except PriceFeedNotConfiguredError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except PriceFeedError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


# ── Persisted daily prices (from PostgreSQL) ──────────────────────────────


@router.get("/daily")
def get_daily_prices(
    price_date: date | None = Query(default=None),
    state: str | None = None,
    commodity: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return persisted daily prices from the local database."""
    query = db.query(MarketPrice)

    if price_date:
        query = query.filter(MarketPrice.price_date == price_date)
    if state:
        query = query.join(Market).filter(Market.state == state)
    if commodity:
        query = query.join(Crop).filter(Crop.name == commodity)

    total = query.count()
    rows = query.order_by(MarketPrice.price_date.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "records": [
            {
                "id": r.id,
                "market_id": r.market_id,
                "crop_id": r.crop_id,
                "variety": r.variety,
                "price_date": str(r.price_date),
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "arrival_qty": r.arrival_qty,
                "unit": r.unit,
                "source": r.source,
            }
            for r in rows
        ],
    }


# ── Historical prices (for charts / ML) ──────────────────────────────────


@router.get("/historical")
def get_historical_prices(
    commodity: str = Query(..., description="Crop name, e.g. 'Wheat'"),
    market_name: str | None = None,
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return historical price time-series for charting and ML training."""
    cutoff = date.today() - timedelta(days=days)

    query = (
        db.query(MarketPrice)
        .join(Crop)
        .filter(Crop.name == commodity)
        .filter(MarketPrice.price_date >= cutoff)
        .order_by(MarketPrice.price_date.asc())
    )
    if market_name:
        query = query.join(Market).filter(Market.name == market_name)

    rows = query.all()
    return {
        "commodity": commodity,
        "days": days,
        "total": len(rows),
        "records": [
            {
                "price_date": str(r.price_date),
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "variety": r.variety,
                "market_id": r.market_id,
            }
            for r in rows
        ],
    }


# ── Admin: manual ingestion trigger ──────────────────────────────────────


@router.post("/ingest", tags=["admin"])
async def trigger_ingestion(
    target_date: str | None = Query(
        default=None,
        description="Date in DD/MM/YYYY format; defaults to today.",
    ),
    state: str | None = None,
    commodity: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Manually trigger data ingestion for a specific date."""
    try:
        log = await run_daily_ingestion(
            db, target_date=target_date, state=state, commodity=commodity
        )
    except PriceFeedNotConfiguredError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    return {
        "status": log.status,
        "target_date": log.target_date,
        "records_fetched": log.records_fetched,
        "records_inserted": log.records_inserted,
        "records_skipped": log.records_skipped,
        "error_message": log.error_message,
    }
