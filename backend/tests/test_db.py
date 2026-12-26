"""Tests for db.py. PostgreSQL has to be running: docker compose up -d --wait"""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from db import add_copy_numbers, connect, get_month, save_transactions

SCHEMA = Path(__file__).parent.parent / "schema.sql"


@pytest.fixture
def connection():
    """Give each test its own empty table, so your saved data is never touched."""
    connection = connect()
    # pg_temp is a private space that PostgreSQL deletes when we disconnect
    connection.execute("SET search_path TO pg_temp")
    connection.execute(SCHEMA.read_text())
    yield connection
    connection.close()


def purchase(day, description="Campus Coffee", amount="-5.25"):
    return {
        "date": day,
        "description": description,
        "category": "Dining",
        "kind": "purchase",
        "amount": Decimal(amount),
    }


DEC_1 = date(2026, 12, 1)
DEC_2 = date(2026, 12, 2)
DEC_3 = date(2026, 12, 3)


def test_identical_purchases_get_different_copy_numbers():
    rows = add_copy_numbers([purchase(DEC_1), purchase(DEC_1), purchase(DEC_2)])

    assert [row["copy_number"] for row in rows] == [1, 2, 1]


def test_saved_purchase_comes_back_the_same(connection):
    save_transactions(connection, "chase_card", [purchase(DEC_1)])

    [saved] = get_month(connection, 2026, 12)

    del saved["id"]  # PostgreSQL picks this number
    assert saved == {**purchase(DEC_1), "account": "chase_card"}


def test_uploading_the_same_file_twice_adds_nothing(connection):
    # Two identical coffees: both count, but only once each
    file = [purchase(DEC_1), purchase(DEC_1)]

    assert save_transactions(connection, "chase_card", file) == 2
    assert save_transactions(connection, "chase_card", file) == 0
    assert len(get_month(connection, 2026, 12)) == 2


def test_overlapping_files_only_add_the_new_purchases(connection):
    first_file = [purchase(DEC_1), purchase(DEC_2)]
    second_file = [purchase(DEC_2), purchase(DEC_3)]

    assert save_transactions(connection, "chase_card", first_file) == 2
    assert save_transactions(connection, "chase_card", second_file) == 1
    assert len(get_month(connection, 2026, 12)) == 3


def test_same_purchase_on_another_card_is_saved(connection):
    save_transactions(connection, "chase_card", [purchase(DEC_1)])

    assert save_transactions(connection, "citi_card", [purchase(DEC_1)]) == 1


def test_file_with_no_transactions_adds_nothing(connection):
    assert save_transactions(connection, "chase_card", []) == 0


def test_get_month_leaves_out_other_months(connection):
    days = [
        date(2026, 11, 30),
        date(2026, 12, 1),
        date(2026, 12, 31),
        date(2027, 1, 1),
    ]
    save_transactions(connection, "chase_card", [purchase(day) for day in days])

    november = get_month(connection, 2026, 11)
    december = get_month(connection, 2026, 12)

    assert [row["date"] for row in november] == days[:1]
    assert [row["date"] for row in december] == days[1:3]
