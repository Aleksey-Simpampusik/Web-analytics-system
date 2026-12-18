from sqlalchemy import (
    String,
    ForeignKey,
)
from sqlalchemy.orm import (
    mapped_column,
    Mapped,
)

from app.models.base import (
    Base,
)


class Country(Base):
    __tablename__ = 'countries'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    region_id: Mapped[int] = mapped_column(
        ForeignKey("regions.id"),
        nullable=False,
    )