import math

from sqlalchemy import (
    func,
    select,
)
from sqlalchemy.orm import (
    Session,
)

from app.models.countries import (
    Country,
)
from app.models.item_types import (
    ItemType,
)
from app.models.orders import (
    Order,
)
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
)


PER_PAGE = 50


def get_orders_page(db: Session, page: int = 1, per_page: int = PER_PAGE) -> dict:
    page = max(1, page)
    total_count = db.scalar(select(func.count()).select_from(Order)) or 0
    total_pages = max(1, math.ceil(total_count / per_page))
    page = min(page, total_pages)

    stmt = (
        select(Order, Country.name.label("country"), ItemType.name.label("item_type"))
        .join(Country, Order.country_id == Country.id)
        .join(ItemType, Order.item_type_id == ItemType.id)
        .order_by(Order.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    rows = db.execute(stmt).all()

    return {
        "rows": rows,
        "page": page,
        "per_page": per_page,
        "total_count": total_count,
        "total_pages": total_pages,
    }


def get_order_detail(db: Session, order_id: int):
    stmt = (
        select(Order, Country.name.label("country"), ItemType.name.label("item_type"))
        .join(Country, Order.country_id == Country.id)
        .join(ItemType, Order.item_type_id == ItemType.id)
        .where(Order.order_id == order_id)
    )
    return db.execute(stmt).first()


def get_form_options(db: Session) -> dict:
    return {
        "countries": db.scalars(select(Country).order_by(Country.name)).all(),
        "item_types": db.scalars(select(ItemType).order_by(ItemType.name)).all(),
    }


def _references_exist(db: Session, country_id: int, item_type_id: int) -> bool:
    return db.get(Country, country_id) is not None and db.get(ItemType, item_type_id) is not None


def create_order(db: Session, data: OrderCreate) -> tuple[Order | None, str | None]:
    if db.scalar(select(Order.id).where(Order.order_id == data.order_id)) is not None:
        return None, "Заказ с таким Order ID уже существует"
    if not _references_exist(db, data.country_id, data.item_type_id):
        return None, "Выбрана несуществующая страна или категория товара"

    revenue, cost, profit = data.calculate_totals()
    order = Order(
        order_id=data.order_id,
        country_id=data.country_id,
        item_type_id=data.item_type_id,
        order_date=data.order_date,
        ship_date=data.ship_date,
        sales_channel=data.sales_channel,
        order_priority=data.order_priority,
        units_sold=data.units_sold,
        unit_price=data.unit_price,
        unit_cost=data.unit_cost,
        total_revenue=revenue,
        total_cost=cost,
        total_profit=profit,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order, None


def update_order(db: Session, order_id: int, data: OrderUpdate) -> tuple[Order | None, str | None]:
    order = db.scalar(select(Order).where(Order.order_id == order_id))
    if order is None:
        return None, "Заказ не найден"
    if not _references_exist(db, data.country_id, data.item_type_id):
        return None, "Выбрана несуществующая страна или категория товара"

    revenue, cost, profit = data.calculate_totals()
    order.country_id = data.country_id
    order.item_type_id = data.item_type_id
    order.order_date = data.order_date
    order.ship_date = data.ship_date
    order.sales_channel = data.sales_channel
    order.order_priority = data.order_priority
    order.units_sold = data.units_sold
    order.unit_price = data.unit_price
    order.unit_cost = data.unit_cost
    order.total_revenue = revenue
    order.total_cost = cost
    order.total_profit = profit

    db.commit()
    db.refresh(order)
    return order, None


def delete_order(db: Session, order_id: int) -> bool:
    order = db.scalar(select(Order).where(Order.order_id == order_id))
    if order is None:
        return False
    db.delete(order)
    db.commit()
    return True
