"""Tests for the market-price ingestion module and /prices endpoints."""

from dataclasses import replace

import httpx
import pytest

from backend.app.core.config import settings
from backend.app.data_ingestion import market_price_ingestion


# ---------------------------------------------------------------------------
# Synchronous pass-through (fetch_daily_prices – backward compat)
# ---------------------------------------------------------------------------


def test_fetch_daily_prices_sends_key_and_filters(monkeypatch) -> None:
    monkeypatch.setattr(
        market_price_ingestion,
        "settings",
        replace(settings, data_gov_in_api_key="test-key"),
    )
    request_data: dict[str, object] = {}
    payload = {"records": [{"state": "Punjab", "commodity": "Wheat"}]}

    def fake_get(url, *, params, timeout, headers=None):
        request_data.update(url=url, params=params, timeout=timeout)
        return httpx.Response(
            200, json=payload, request=httpx.Request("GET", url)
        )

    monkeypatch.setattr(market_price_ingestion.httpx, "get", fake_get)

    result = market_price_ingestion.fetch_daily_prices(
        limit=25, offset=10, state="Punjab", commodity="Wheat"
    )

    assert result == payload
    assert request_data["url"] == market_price_ingestion.RESOURCE_URL
    assert request_data["params"] == {
        "api-key": "test-key",
        "format": "json",
        "limit": 25,
        "offset": 10,
        "filters[state]": "Punjab",
        "filters[commodity]": "Wheat",
    }


def test_fetch_daily_prices_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(
        market_price_ingestion,
        "settings",
        replace(settings, data_gov_in_api_key=""),
    )

    with pytest.raises(market_price_ingestion.PriceFeedNotConfiguredError):
        market_price_ingestion.fetch_daily_prices()


def test_fetch_daily_prices_rejects_invalid_response(monkeypatch) -> None:
    monkeypatch.setattr(
        market_price_ingestion,
        "settings",
        replace(settings, data_gov_in_api_key="test-key"),
    )

    def fake_get(
        url: str,
        *,
        params: dict[str, str | int],
        timeout: float,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        assert url == market_price_ingestion.RESOURCE_URL
        assert params["api-key"] == "test-key"
        assert timeout == 15.0
        return httpx.Response(
            200,
            json={"message": "unexpected format"},
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(market_price_ingestion.httpx, "get", fake_get)

    with pytest.raises(market_price_ingestion.PriceFeedError):
        market_price_ingestion.fetch_daily_prices()


def test_prices_endpoint_forwards_filters(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from backend.app.api.v1.routes import prices
    from backend.app.main import app

    request_params: dict[str, object] = {}
    payload = {"records": [{"state": "Punjab"}]}

    def fake_fetch_daily_prices(**kwargs):
        request_params.update(kwargs)
        return payload

    monkeypatch.setattr(prices, "fetch_daily_prices", fake_fetch_daily_prices)

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/prices/live?state=Punjab&commodity=Wheat&limit=20&offset=5"
        )

    assert response.status_code == 200
    assert response.json() == payload
    assert request_params == {
        "limit": 20,
        "offset": 5,
        "state": "Punjab",
        "district": None,
        "market": None,
        "commodity": "Wheat",
        "arrival_date": None,
    }


def test_prices_endpoint_reads_postgres_records() -> None:
    from datetime import date

    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from backend.app.api.deps import get_db
    from backend.app.main import app
    from backend.app.models.base import Base
    from backend.app.models.crop import Crop
    from backend.app.models.market import Market
    from backend.app.models.market_price import MarketPrice

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [Crop.__table__, Market.__table__, MarketPrice.__table__]
    Base.metadata.create_all(engine, tables=tables)
    session = sessionmaker(bind=engine)()
    crop = Crop(name="Wheat")
    market = Market(
        name="Ludhiana Market",
        state="Punjab",
        district="Ludhiana",
        is_active=True,
    )
    session.add_all([crop, market])
    session.flush()
    session.add(
        MarketPrice(
            market_id=market.id,
            crop_id=crop.id,
            price_date=date(2026, 12, 7),
            min_price=2500,
            max_price=2580,
            modal_price=2550,
        )
    )
    session.add(
        MarketPrice(
            market_id=market.id,
            crop_id=crop.id,
            price_date=date(2026, 12, 6),
            min_price=2400,
            max_price=2500,
            modal_price=2450,
        )
    )
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/prices/?state=Punjab&district=Ludhiana"
                "&market=Ludhiana%20Market&commodity=Wheat"
                "&arrival_date=07%2F12%2F2026"
            )
            states_response = client.get("/api/v1/prices/states")
            filters_response = client.get("/api/v1/prices/filters")
            previous_page_response = client.get(
                "/api/v1/prices/?state=Punjab&limit=1&offset=1"
            )
    finally:
        app.dependency_overrides.pop(get_db, None)
        session.close()
        Base.metadata.drop_all(engine, tables=tables)
        engine.dispose()

    assert response.status_code == 200
    assert states_response.status_code == 200
    assert states_response.json() == {"states": ["Punjab"]}
    assert filters_response.status_code == 200
    assert filters_response.json() == {
        "states": ["Punjab"],
        "districts": ["Ludhiana"],
        "markets": ["Ludhiana Market"],
        "commodities": ["Wheat"],
    }
    assert previous_page_response.status_code == 200
    previous_page = previous_page_response.json()
    assert previous_page["total"] == 2
    assert previous_page["records"][0]["arrival_date"] == "06/12/2026"
    payload = response.json()
    assert payload["total"] == 1
    assert payload["records"] == [
        {
            "state": "Punjab",
            "district": "Ludhiana",
            "market": "Ludhiana Market",
            "commodity": "Wheat",
            "variety": None,
            "grade": None,
            "arrival_date": "07/12/2026",
            "min_price": 2500.0,
            "max_price": 2580.0,
            "modal_price": 2550.0,
        }
    ]


# ---------------------------------------------------------------------------
# Async paginated fetch (fetch_all_pages)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_fetch_all_pages_paginates(monkeypatch) -> None:
    """Verify that fetch_all_pages loops until offset >= total."""
    monkeypatch.setattr(
        market_price_ingestion,
        "settings",
        replace(settings, data_gov_in_api_key="test-key"),
    )

    call_count = 0

    class FakeResponse:
        status_code = 200

        def __init__(self, page):
            self._page = page

        def raise_for_status(self):
            pass

        def json(self):
            if self._page == 0:
                return {
                    "records": [{"commodity": "Rice"}] * 5,
                    "total": 8,
                }
            return {
                "records": [{"commodity": "Rice"}] * 3,
                "total": 8,
            }

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, *, params):
            nonlocal call_count
            page = call_count
            call_count += 1
            return FakeResponse(page)

    monkeypatch.setattr(
        market_price_ingestion.httpx,
        "AsyncClient",
        lambda **kw: FakeAsyncClient(),
    )

    records = await market_price_ingestion.fetch_all_pages(
        target_date="27/11/2026", limit=5
    )

    assert len(records) == 8
    assert call_count == 2


@pytest.mark.asyncio
async def test_fetch_all_pages_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(
        market_price_ingestion,
        "settings",
        replace(settings, data_gov_in_api_key=""),
    )

    with pytest.raises(market_price_ingestion.PriceFeedNotConfiguredError):
        await market_price_ingestion.fetch_all_pages()


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------


def test_parse_date() -> None:
    d = market_price_ingestion._parse_date("27/11/2026")
    assert d.year == 2026
    assert d.month == 11
    assert d.day == 27


def test_safe_float_valid() -> None:
    assert market_price_ingestion._safe_float("1234.5") == 1234.5


def test_safe_float_invalid() -> None:
    assert market_price_ingestion._safe_float("N/A") is None
    assert market_price_ingestion._safe_float(None) is None
