"""Check that totals.py adds things up correctly, using made-up rows."""

from datetime import date
from decimal import Decimal

from totals import total_refunded, total_spent, totals_by_category, totals_by_day


def make_row(day, category, amount, kind="purchase"):
    """Build one row like the ones categories.py returns."""
    return {
        "date": date(2026, 12, day),
        "description": "Made-up store",
        "category": category,
        "amount": Decimal(amount),
        "kind": kind,
    }


ROWS = [
    make_row(3, "Dining", "-5.25"),
    make_row(1, "Dining", "-12.75"),
    make_row(1, "Groceries", "-42.50"),
    make_row(2, "Shopping", "30.00", kind="refund"),
    make_row(3, "Other", "200.00", kind="transfer"),
]


def test_total_spent_counts_only_purchases():
    assert total_spent(ROWS) == Decimal("60.50")


def test_total_refunded_counts_only_refunds():
    assert total_refunded(ROWS) == Decimal("30.00")


def test_categories_are_added_up_biggest_first():
    # Compare as lists, because comparing dictionaries ignores the order
    assert list(totals_by_category(ROWS).items()) == [
        ("Groceries", Decimal("42.50")),
        ("Dining", Decimal("18.00")),
    ]


def test_days_are_added_up_earliest_first():
    assert list(totals_by_day(ROWS).items()) == [
        (date(2026, 12, 1), Decimal("55.25")),
        (date(2026, 12, 3), Decimal("5.25")),
    ]


def test_no_rows_gives_zero():
    assert total_spent([]) == 0
    assert total_refunded([]) == 0
    assert totals_by_category([]) == {}
    assert totals_by_day([]) == {}
