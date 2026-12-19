import pytest
from sqlalchemy import select

from app.models.orders import Order
from tests.conftest import login

CSV_TEXT = (
    "Region,Country,Item Type,Sales Channel,Order Priority,Order Date,Ship Date,Units Sold,Unit Price,Unit Cost,Order ID\n"
    "Europe,France,Snacks,Online,M,2/1/2024,2/5/2024,5,20.00,10.00,3001\n"
    "Europe,France,Snacks,Online,M,1/10/2024,1/15/2024,10,50.00,30.00,1001\n"
    "Europe,France,Snacks,Online,M,2/1/2024,2/5/2024,-3,20.00,10.00,3002\n"
)


def test_csv_upload_counts(client, db_session):
    login(client, "admin")
    files = {"file": ("orders.csv", CSV_TEXT.encode("utf-8"), "text/csv")}

    response = client.post("/analytics_sistem/upload", files=files)

    assert response.status_code == 200
    assert "Загружено:" in response.text
    assert "Дублей пропущено:" in response.text

    imported = db_session.scalar(select(Order).where(Order.order_id == 3001))
    rejected = db_session.scalar(select(Order).where(Order.order_id == 3002))
    assert imported is not None
    assert float(imported.total_profit) == pytest.approx(50.0)
    assert rejected is None


def test_csv_upload_rejects_non_csv(client):
    login(client, "admin")
    files = {"file": ("notes.txt", b"hello", "text/plain")}

    response = client.post("/analytics_sistem/upload", files=files)

    assert response.status_code == 400
    assert "формате .csv" in response.text
