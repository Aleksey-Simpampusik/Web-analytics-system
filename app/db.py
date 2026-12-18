from sqlalchemy import (
    create_engine,
    text,
)
from sqlalchemy.orm import (
    sessionmaker,
)


DATABASE_URL = (
    "postgresql+psycopg://simpampusik:simpampusik"
    "@localhost:5432/sales_analytics"
)

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
)

if __name__ == "__main__":
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("Все работает: ", result.scalar())


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()