from sqlalchemy import (
    String,
)
from sqlalchemy.orm import (
    mapped_column,
    Mapped,
)

from app.models.base import (
    Base,
)


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(200),
        unique=True,
        nullable=False,
    )