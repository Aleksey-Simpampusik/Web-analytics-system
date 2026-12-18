from sqlalchemy import (
    String,
    ForeignKey,
    Date,
    Integer,
    Numeric,
)
from sqlalchemy.orm import (
    mapped_column,
    Mapped,
)
from datetime import (
    date,
)

from app.models.base import (
    Base,
)
from decimal import (
    Decimal,
)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        nullable=False,
        unique=True,
    )
    country_id: Mapped[int] = mapped_column(
        ForeignKey("countries.id"),
    )
    item_type_id: Mapped[int] = mapped_column(
        ForeignKey("item_types.id"),
    )
    order_date: Mapped[date] = mapped_column(
        Date,
    )
    ship_date: Mapped[date] = mapped_column(
        Date,
    )
    sales_channel: Mapped[str] = mapped_column(
        String(10),
    )
    order_priority: Mapped[str] = mapped_column(
        String(1),
    )
    units_sold: Mapped[int] = mapped_column(
        Integer,
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(14,2)
    )
    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )
    total_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )
    total_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )
    total_profit: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )