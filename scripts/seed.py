from decimal import (
    Decimal,
)
from pathlib import (
    Path,
)
from sqlalchemy.orm import (
    Session,
)

import pandas as pd
from sqlalchemy import (
    select,
)

from app.db import (
    SessionLocal,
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
from app.models.regions import (
    Region,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = PROJECT_ROOT / "additional_files" / "100000_Sales_Records.csv"
BATCH_SIZE = 1000
MONEY_COLUMNS = ["Unit Price", "Unit Cost", "Total Revenue", "Total Cost", "Total Profit"]


def read_sales(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, dtype={column: str for column in MONEY_COLUMNS})
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y").dt.date
    df["ship_date"] = pd.to_datetime(df["ship_date"], format="%m/%d/%Y").dt.date
    return df


def load_references(session: Session, df: pd.DataFrame) -> tuple[dict[str, int], dict[str, int]]:
    region_names = df["region"].unique()
    countries_df = df[["country", "region"]].drop_duplicates()
    item_type_names = df["item_type"].unique()

    regions = [Region(name=name) for name in sorted(region_names)]
    session.add_all(regions)
    session.flush()
    region_ids = {region.name: region.id for region in regions}

    countries = [
        Country(name=row.country, region_id=region_ids[row.region])
        for row in countries_df.itertuples(index=False)
    ]
    session.add_all(countries)

    item_types = [ItemType(name=name) for name in sorted(item_type_names)]
    session.add_all(item_types)
    session.flush()

    country_ids = {country.name: country.id for country in countries}
    item_type_ids = {item_type.name: item_type.id for item_type in item_types}

    session.commit()
    print(f"Справочники загружены: регионов={len(regions)}, стран={len(countries)}, категорий={len(item_types)}")

    return country_ids, item_type_ids


def load_orders(
    session: Session,
    df: pd.DataFrame,
    country_ids: dict[str, int],
    item_type_ids: dict[str, int],
) -> int:
    batch = []
    loaded_count = 0

    for row in df.itertuples(index=False):
        batch.append(
            Order(
                order_id=int(row.order_id),
                country_id=country_ids[row.country],
                item_type_id=item_type_ids[row.item_type],
                order_date=row.order_date,
                ship_date=row.ship_date,
                sales_channel=row.sales_channel,
                order_priority=row.order_priority,
                units_sold=int(row.units_sold),
                unit_price=Decimal(row.unit_price),
                unit_cost=Decimal(row.unit_cost),
                total_revenue=Decimal(row.total_revenue),
                total_cost=Decimal(row.total_cost),
                total_profit=Decimal(row.total_profit),
            )
        )

        if len(batch) >= BATCH_SIZE:
            session.add_all(batch)
            session.commit()
            loaded_count += len(batch)
            batch.clear()

            if loaded_count % 10000 == 0:
                print(f"Загружено заказов: {loaded_count}")

    if batch:
        session.add_all(batch)
        session.commit()
        loaded_count += len(batch)

    return loaded_count


def main():
    with SessionLocal() as session:
        if session.scalar(select(Order.id).limit(1)) is not None:
            print("В базе данных уже есть заказы. Повторная загрузка отменена.")
            return
        else:
            df = read_sales(CSV_PATH)
            country_ids, item_type_ids = load_references(session, df)
            loaded_count = load_orders(session, df, country_ids, item_type_ids)

            print(f"Готово. Всего загружено заказов: {loaded_count}")


if __name__ == "__main__":
    main()
