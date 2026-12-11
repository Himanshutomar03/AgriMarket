"""Tests for auth endpoints and admin route guards."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.api.deps import get_db
from backend.app.api.v1.routes import prices as price_routes
from backend.app.core.security import create_access_token
from backend.app.main import app
from backend.app.models.base import Base
from backend.app.models.user import User


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [User.__table__]
    Base.metadata.create_all(engine, tables=tables)
    session = sessionmaker(bind=engine)()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client, session
    finally:
        app.dependency_overrides.pop(get_db, None)
        session.close()
        Base.metadata.drop_all(engine, tables=tables)
        engine.dispose()


def _create_user(session, role: str, suffix: str = "") -> User:
    user = User(
        full_name=f"User {role}{suffix}",
        email=f"{role}{suffix}@example.test",
        phone=f"900000000{session.query(User).count()}",
        hashed_password="test-password-hash",
        role=role,
        is_active=True,
        is_verified=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def test_signup_signin_and_me_flow(client) -> None:
    test_client, _ = client

    signup_res = test_client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": "Ramesh Kumar",
            "email": "ramesh@example.test",
            "phone": "9876543210",
            "password": "secret-password",
            "role": "farmer",
        },
    )
    assert signup_res.status_code == 201
    token = signup_res.json()["access_token"]

    me_res = test_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json() == {
        "id": signup_res.json()["user"]["id"],
        "full_name": "Ramesh Kumar",
        "email": "ramesh@example.test",
        "phone": "9876543210",
        "role": "farmer",
        "is_active": True,
        "is_verified": False,
    }

    signin_res = test_client.post(
        "/api/v1/auth/signin",
        json={"email": "ramesh@example.test", "password": "secret-password"},
    )
    assert signin_res.status_code == 200
    assert signin_res.json()["user"]["role"] == "farmer"

    assert test_client.get("/api/v1/auth/me").status_code == 401


def test_price_ingest_requires_admin(client, monkeypatch) -> None:
    test_client, session = client
    farmer = _create_user(session, "farmer")
    admin = _create_user(session, "admin")

    async def fake_ingestion(db, *, target_date=None, state=None, commodity=None):
        return SimpleNamespace(
            status="success",
            target_date=target_date or "10/12/2026",
            records_fetched=5,
            records_inserted=5,
            records_skipped=0,
            error_message=None,
        )

    monkeypatch.setattr(price_routes, "run_daily_ingestion", fake_ingestion)

    assert test_client.post("/api/v1/prices/ingest").status_code == 401

    farmer_token = create_access_token(str(farmer.id))
    assert (
        test_client.post(
            "/api/v1/prices/ingest",
            headers={"Authorization": f"Bearer {farmer_token}"},
        ).status_code
        == 403
    )

    admin_token = create_access_token(str(admin.id))
    admin_res = test_client.post(
        "/api/v1/prices/ingest?target_date=10/12/2026",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_res.status_code == 200
    assert admin_res.json()["status"] == "success"
    assert admin_res.json()["records_inserted"] == 5
