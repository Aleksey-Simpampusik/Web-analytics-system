from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class OrderUpdate(BaseModel):
    country_id: int = Field(gt=0)
    item_type_id: int = Field(gt=0)
    order_date: date
    ship_date: date
    sales_channel: Literal["Online", "Offline"]
    order_priority: Literal["L", "M", "H", "C"]
    units_sold: int = Field(gt=0)
    unit_price: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    unit_cost: Decimal = Field(ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def check_dates(self) -> "OrderUpdate":
        if self.ship_date < self.order_date:
            raise ValueError("Дата отгрузки не может быть раньше даты заказа")
        return self

    def calculate_totals(self) -> tuple[Decimal, Decimal, Decimal]:
        revenue = (self.units_sold * self.unit_price).quantize(Decimal("0.01"))
        cost = (self.units_sold * self.unit_cost).quantize(Decimal("0.01"))
        return revenue, cost, revenue - cost


class OrderCreate(OrderUpdate):
    order_id: int = Field(gt=0)
