from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.data_security import hash_password
from app.db import get_db
from app.main import app
from app.models.base import Base
from app.models.countries import Country
from app.models.item_types import ItemType
from app.models.orders import Order
from app.models.regions import Region
from app.models.users import User

TEST_PASSWORD = "testpass123"
TEST_PASSWORD_HASH = hash_password(TEST_PASSWORD)


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)

    with testing_session() as session:
        region = Region(name="Europe")
        session.add(region)
        session.flush()

        france = Country(name="France", region_id=region.id)
        germany = Country(name="Germany", region_id=region.id)
        snacks = ItemType(name="Snacks")
        fruits = ItemType(name="Fruits")
        session.add_all([france, germany, snacks, fruits])
        session.flush()

        session.add_all(
            [
                User(username="analyst", password_hash=TEST_PASSWORD_HASH, role="analyst", is_active=True),
                User(username="manager", password_hash=TEST_PASSWORD_HASH, role="manager", is_active=True),
                User(username="admin", password_hash=TEST_PASSWORD_HASH, role="admin", is_active=True),
                User(username="superuser", password_hash=TEST_PASSWORD_HASH, role="superuser", is_active=True),
            ]
        )
        session.add(
            Order(
                order_id=1001,
                country_id=france.id,
                item_type_id=snacks.id,
                order_date=date(2024, 1, 10),
                ship_date=date(2024, 1, 15),
                sales_channel="Online",
                order_priority="M",
                units_sold=10,
                unit_price=Decimal("50.00"),
                unit_cost=Decimal("30.00"),
                total_revenue=Decimal("500.00"),
                total_cost=Decimal("300.00"),
                total_profit=Decimal("200.00"),
            )
        )
        session.commit()

    yield testing_session

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def db_session(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def login(client: TestClient, username: str, password: str = TEST_PASSWORD):
    return client.post(
        "/analytics_sistem/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )
