"""Regression tests for collection operands in OR and NOT filter groups."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from fastcrud.core.filtering import FilterProcessor


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)


@pytest.mark.parametrize(
    ("group", "operator", "operand", "expected"),
    [
        ("or", "in", [1, 3], [1, 3]),
        ("not", "in", [1, 3], [2, 4]),
        ("or", "not_in", [1, 3], [2, 4]),
        ("not", "not_in", [1, 3], [1, 3]),
        ("or", "between", [2, 3], [2, 3]),
        ("not", "between", [2, 3], [1, 4]),
        ("or", "in", [], []),
        ("not", "not_in", [], []),
        ("or", "eq", [1, 3], [1, 3]),
        ("not", "eq", [1, 3], [2, 4]),
        ("or", "between", [[1, 2], [4, 4]], [1, 2, 4]),
        ("not", "between", [(1, 2), (4, 4)], [3]),
    ],
)
def test_grouped_filter_results(group, operator, operand, expected):
    processor = FilterProcessor(Item)
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            Base.metadata.create_all(connection)
            connection.execute(
                Item.__table__.insert(), [{"id": n} for n in (1, 2, 3, 4)]
            )
            conditions = processor.parse_filters(
                **{f"id__{group}": {operator: operand}}
            )
            query = select(Item.id).where(*conditions).order_by(Item.id)
            assert connection.scalars(query).all() == expected
    finally:
        engine.dispose()


@pytest.mark.parametrize("group", ["or", "not"])
def test_grouped_between_still_validates_operand_length(group):
    with pytest.raises(ValueError, match="exactly 2 values"):
        FilterProcessor(Item).parse_filters(**{f"id__{group}": {"between": [1]}})
