import io

import pandas as pd
from pydantic import (
    ValidationError,
)
from sqlalchemy import (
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
)

REQUIRED_COLUMNS = {
    "country",
    "item_type",
    "sales_channel",
    "order_priority",
    "order_date",
    "order_id",
    "ship_date",
    "units_sold",
    "unit_price",
    "unit_cost",
}
BATCH_SIZE = 500
DB_CHECK_CHUNK = 5000
MAX_REPORTED_ERRORS = 20


def _row_error(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return str(exc.errors()[0]["msg"]).removeprefix("Value error, ")
    return str(exc)


def process_csv_upload(db: Session, content: bytes) -> dict:
    try:
        df = pd.read_csv(
            io.BytesIO(content),
            encoding="utf-8-sig",
            dtype=str,
            keep_default_na=False,
        )
    except pd.errors.EmptyDataError as exc:
        raise ValueError("Файл не содержит данных") from exc
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise ValueError("Не удалось прочитать CSV в кодировке UTF-8") from exc

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError("В CSV отсутствуют колонки: " + ", ".join(sorted(missing)))

    for col in REQUIRED_COLUMNS:
        df[col] = df[col].str.strip()

    country_ids = {c.name: c.id for c in db.scalars(select(Country)).all()}
    item_type_ids = {i.name: i.id for i in db.scalars(select(ItemType)).all()}

    df["country_id"] = df["country"].map(country_ids)
    df["item_type_id"] = df["item_type"].map(item_type_ids)
    df["order_id_num"] = pd.to_numeric(df["order_id"], errors="coerce").astype("Int64")
    df["order_date_parsed"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y", errors="coerce")
    df["ship_date_parsed"] = pd.to_datetime(df["ship_date"], format="%m/%d/%Y", errors="coerce")

    has_id = df["order_id_num"].notna()
    file_dup_mask = has_id & df.duplicated(subset=["order_id_num"], keep="first")
    skipped_duplicates = int(file_dup_mask.sum())
    df = df.loc[~file_dup_mask]

    candidate_ids = df.loc[df["order_id_num"].notna(), "order_id_num"].astype(int).tolist()
    db_existing: set[int] = set()
    for start in range(0, len(candidate_ids), DB_CHECK_CHUNK):
        chunk = candidate_ids[start:start + DB_CHECK_CHUNK]
        db_existing.update(
            db.scalars(select(Order.order_id).where(Order.order_id.in_(chunk))).all()
        )

    db_dup_mask = df["order_id_num"].notna() & df["order_id_num"].isin(db_existing)
    skipped_duplicates += int(db_dup_mask.sum())
    df = df.loc[~db_dup_mask]

    imported = 0
    failed = 0
    errors: list[str] = []
    batch: list[Order] = []

    for row in df.itertuples():
        line_no = row.Index + 2
        raw_id = row.order_id

        if pd.isna(row.order_id_num):
            failed += 1
            if len(errors) < MAX_REPORTED_ERRORS:
                errors.append(f"Строка {line_no} (Order ID {raw_id or '—'}): Order ID должен быть целым числом")
            continue
        if pd.isna(row.country_id):
            failed += 1
            if len(errors) < MAX_REPORTED_ERRORS:
                errors.append(f"Строка {line_no} (Order ID {raw_id}): Неизвестная страна «{row.country}»")
            continue
        if pd.isna(row.item_type_id):
            failed += 1
            if len(errors) < MAX_REPORTED_ERRORS:
                errors.append(f"Строка {line_no} (Order ID {raw_id}): Неизвестная категория «{row.item_type}»")
            continue
        if pd.isna(row.order_date_parsed) or pd.isna(row.ship_date_parsed):
            failed += 1
            if len(errors) < MAX_REPORTED_ERRORS:
                errors.append(f"Строка {line_no} (Order ID {raw_id}): Неверный формат даты, ожидается ММ/ДД/ГГГГ")
            continue

        try:
            data = OrderCreate(
                order_id=int(row.order_id_num),
                country_id=int(row.country_id),
                item_type_id=int(row.item_type_id),
                order_date=row.order_date_parsed.date(),
                ship_date=row.ship_date_parsed.date(),
                sales_channel=row.sales_channel,
                order_priority=row.order_priority,
                units_sold=row.units_sold,
                unit_price=row.unit_price,
                unit_cost=row.unit_cost,
            )
        except (ValidationError, ValueError, TypeError) as exc:
            failed += 1
            if len(errors) < MAX_REPORTED_ERRORS:
                errors.append(f"Строка {line_no} (Order ID {raw_id}): {_row_error(exc)}")
            continue

        revenue, cost, profit = data.calculate_totals()
        batch.append(
            Order(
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
        )

        if len(batch) >= BATCH_SIZE:
            db.add_all(batch)
            db.commit()
            imported += len(batch)
            batch.clear()

    if batch:
        db.add_all(batch)
        db.commit()
        imported += len(batch)

    return {
        "imported": imported,
        "skipped_duplicates": skipped_duplicates,
        "failed": failed,
        "errors": errors,
    }