"""Price endpoints: PostgreSQL-backed prices, live feed, and ingestion."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_admin
from backend.app.models.user import User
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


# ── PostgreSQL-backed price query ─────────────────────────────────────────


def _get_price_filter_values(db: Session) -> dict[str, list[str]]:
    states = (
        db.query(Market.state)
        .join(MarketPrice, MarketPrice.market_id == Market.id)
        .distinct()
        .order_by(Market.state.asc())
        .all()
    )
    districts = (
        db.query(Market.district)
        .join(MarketPrice, MarketPrice.market_id == Market.id)
        .filter(Market.district.is_not(None))
        .distinct()
        .order_by(Market.district.asc())
        .all()
    )
    markets = (
        db.query(Market.name)
        .join(MarketPrice, MarketPrice.market_id == Market.id)
        .distinct()
        .order_by(Market.name.asc())
        .all()
    )
    commodities = (
        db.query(Crop.name)
        .join(MarketPrice, MarketPrice.crop_id == Crop.id)
        .distinct()
        .order_by(Crop.name.asc())
        .all()
    )
    return {
        "states": [value for (value,) in states],
        "districts": [value for (value,) in districts],
        "markets": [value for (value,) in markets],
        "commodities": [value for (value,) in commodities],
    }


@router.get("/filters")
def get_price_filters(db: Session = Depends(get_db)) -> dict[str, list[str]]:
    """Return all filter choices that have stored market-price records."""
    return _get_price_filter_values(db)


@router.get("/states")
def get_price_states(db: Session = Depends(get_db)) -> dict[str, list[str]]:
    """Return states that have stored market-price records."""
    return {"states": _get_price_filter_values(db)["states"]}


@router.get("/")
def get_prices(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    arrival_date: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return stored mandi prices from PostgreSQL."""
    query = (
        db.query(MarketPrice, Market, Crop)
        .join(Market, MarketPrice.market_id == Market.id)
        .join(Crop, MarketPrice.crop_id == Crop.id)
    )
    if state:
        query = query.filter(Market.state == state)
    if district:
        query = query.filter(Market.district == district)
    if market:
        query = query.filter(Market.name == market)
    if commodity:
        query = query.filter(Crop.name == commodity)
    if arrival_date:
        try:
            price_date = datetime.strptime(arrival_date, "%d/%m/%Y").date()
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="arrival_date must use DD/MM/YYYY format",
            ) from error
        query = query.filter(MarketPrice.price_date == price_date)

    total = query.count()
    rows = (
        query.order_by(MarketPrice.price_date.desc(), MarketPrice.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "records": [
            {
                "state": market_row.state,
                "district": market_row.district,
                "market": market_row.name,
                "commodity": crop_row.name,
                "variety": price_row.variety,
                "grade": price_row.grade,
                "arrival_date": price_row.price_date.strftime("%d/%m/%Y"),
                "min_price": price_row.min_price,
                "max_price": price_row.max_price,
                "modal_price": price_row.modal_price,
            }
            for price_row, market_row, crop_row in rows
        ],
    }


@router.get("/live")
def get_live_prices(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    arrival_date: str | None = None,
) -> dict[str, object]:
    """Fetch directly from data.gov.in without reading PostgreSQL."""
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
    _admin: User = Depends(require_admin),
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
