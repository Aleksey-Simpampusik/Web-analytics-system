import pytest
from sqlalchemy import select

from app.models.countries import Country
from app.models.item_types import ItemType
from app.models.orders import Order
from tests.conftest import login


def _order_payload(db_session) -> dict:
    france_id = db_session.scalar(select(Country.id).where(Country.name == "France"))
    snacks_id = db_session.scalar(select(ItemType.id).where(ItemType.name == "Snacks"))
    return {
        "order_id": "2001",
        "country_id": str(france_id),
        "item_type_id": str(snacks_id),
        "order_date": "2024-02-01",
        "ship_date": "2024-02-05",
        "sales_channel": "Offline",
        "order_priority": "H",
        "units_sold": "4",
        "unit_price": "100.00",
        "unit_cost": "60.00",
    }


def test_order_crud_flow(client, db_session):
    login(client, "admin")
    payload = _order_payload(db_session)

    created = client.post("/analytics_sistem/orders/new", data=payload, follow_redirects=False)
    assert created.status_code == 303
    assert created.headers["location"] == "/analytics_sistem/orders/2001"

    order = db_session.scalar(select(Order).where(Order.order_id == 2001))
    assert order is not None
    assert float(order.total_revenue) == pytest.approx(400.0)
    assert float(order.total_cost) == pytest.approx(240.0)
    assert float(order.total_profit) == pytest.approx(160.0)

    detail = client.get("/analytics_sistem/orders/2001")
    assert detail.status_code == 200
    assert "France" in detail.text

    payload["units_sold"] = "10"
    updated = client.post("/analytics_sistem/orders/2001/edit", data=payload, follow_redirects=False)
    assert updated.status_code == 303

    db_session.expire_all()
    order = db_session.scalar(select(Order).where(Order.order_id == 2001))
    assert float(order.total_profit) == pytest.approx(400.0)

    deleted = client.post("/analytics_sistem/orders/2001/delete", follow_redirects=False)
    assert deleted.status_code == 303
    db_session.expire_all()
    assert client.get("/analytics_sistem/orders/2001").status_code == 404


def test_order_validation_errors(client, db_session):
    login(client, "admin")
    payload = _order_payload(db_session)

    bad_quantity = client.post("/analytics_sistem/orders/new", data={**payload, "units_sold": "0"})
    bad_dates = client.post(
        "/analytics_sistem/orders/new",
        data={**payload, "order_date": "2024-02-10", "ship_date": "2024-02-01"},
    )
    bad_channel = client.post("/analytics_sistem/orders/new", data={**payload, "sales_channel": "Phone"})
    duplicate_id = client.post("/analytics_sistem/orders/new", data={**payload, "order_id": "1001"})

    assert bad_quantity.status_code == 400
    assert bad_dates.status_code == 400
    assert bad_channel.status_code == 400
    assert duplicate_id.status_code == 400
    assert db_session.scalar(select(Order).where(Order.order_id == 2001)) is None


def test_orders_list_pagination(client):
    login(client, "analyst")

    first_page = client.get("/analytics_sistem/orders?page=1")
    far_page = client.get("/analytics_sistem/orders?page=999")

    assert first_page.status_code == 200
    assert "1001" in first_page.text
    assert far_page.status_code == 200
