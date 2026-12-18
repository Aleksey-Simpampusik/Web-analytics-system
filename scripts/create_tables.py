from app.db import (
    engine,
)
from app.models.base import (
    Base,
)
from app.models import (
    users,
    regions,
    countries,
    item_types,
    orders,
)


Base.metadata.create_all(engine)
print("Таблицы созданы")