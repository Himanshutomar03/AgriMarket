"""Tests for PostgreSQL-backed grievance endpoints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.api.deps import get_db
from backend.app.core.security import create_access_token
from backend.app.main import app
from backend.app.models.base import Base
from backend.app.models.grievance import Grievance
from backend.app.models.user import User


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [User.__table__, Grievance.__table__]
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


def _create_user(session, role: str) -> User:
    user_number = session.query(User).count()
    user = User(
        full_name=f"Test {role}",
        email=f"{role}@example.test",
        phone=f"123456789{user_number}",
        hashed_password="test-password-hash",
        role=role,
        is_active=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _auth_header(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}


def test_grievance_create_list_owner_access_and_admin_resolution(client) -> None:
    test_client, session = client
    owner = _create_user(session, "farmer")
    other_user = _create_user(session, "buyer")
    admin = _create_user(session, "admin")

    created = test_client.post(
        "/api/v1/grievances/",
        json={"subject": "Damaged produce", "description": "The lot arrived damaged."},
        headers=_auth_header(owner),
    )
    assert created.status_code == 201
    grievance = created.json()
    assert grievance["user_id"] == owner.id
    assert grievance["status"] == "open"

    owner_list = test_client.get(
        "/api/v1/grievances/", headers=_auth_header(owner)
    )
    assert [item["id"] for item in owner_list.json()] == [grievance["id"]]
    assert test_client.get(
        f"/api/v1/grievances/{grievance['id']}",
        headers=_auth_header(other_user),
    ).status_code == 404

    admin_list = test_client.get(
        "/api/v1/grievances/", headers=_auth_header(admin)
    )
    assert len(admin_list.json()) == 1
    resolved = test_client.patch(
        f"/api/v1/grievances/{grievance['id']}/status",
        json={"status": "resolved"},
        headers=_auth_header(admin),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"


def test_grievances_require_auth_and_only_admins_change_status(client) -> None:
    test_client, session = client
    owner = _create_user(session, "farmer")
    created = test_client.post(
        "/api/v1/grievances/",
        json={"subject": "Missing payment", "description": "Payment is overdue."},
        headers=_auth_header(owner),
    )
    grievance_id = created.json()["id"]

    assert test_client.get("/api/v1/grievances/").status_code == 401
    denied = test_client.patch(
        f"/api/v1/grievances/{grievance_id}/status",
        json={"status": "closed"},
        headers=_auth_header(owner),
    )
    assert denied.status_code == 403


def test_signup_cannot_assign_admin_role(client) -> None:
    test_client, _ = client
    response = test_client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": "Self Assigned Admin",
            "email": "admin@example.test",
            "phone": "9999999999",
            "password": "password",
            "role": "admin",
        },
    )
    assert response.status_code == 422
