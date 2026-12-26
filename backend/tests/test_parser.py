"""Check that parser.py reads each style of bank CSV, using made-up files."""

from datetime import date
from decimal import Decimal
from io import StringIO

import pytest

from parser import parse_csv


def parse(text, bank):
    """Parse text as if it were a CSV file. StringIO makes text act like a file."""
    return parse_csv(StringIO(text), bank)


def test_chase_row_becomes_our_format():
    rows = parse(
        "Transaction Date,Post Date,Description,Category,Type,Amount,Memo\n"
        "12/01/2026,12/02/2026,Made-up Cafe,Food & Drink,Sale,-5.00,\n",
        "chase_card",
    )
    assert rows == [
        {
            "date": date(2026, 12, 1),
            "description": "Made-up Cafe",
            "category": "Food & Drink",
            "amount": Decimal("-5.00"),
        }
    ]


def test_positive_purchases_are_flipped():
    # Discover lists purchases as positive and payments as negative
    rows = parse(
        "Trans. Date,Post Date,Description,Amount,Category\n"
        "12/01/2026,12/01/2026,Made-up Cafe,5.00,Restaurants\n"
        "12/02/2026,12/02/2026,Payment,-50.00,Payments and Credits\n",
        "discover_card",
    )
    assert [row["amount"] for row in rows] == [Decimal("-5.00"), Decimal("50.00")]


def test_debit_is_money_out_and_credit_is_money_in():
    rows = parse(
        "Status,Date,Description,Debit,Credit,Member Name\n"
        "Cleared,12/01/2026,Made-up Cafe,5.00,,A PERSON\n"
        "Cleared,12/02/2026,Made-up Refund,,-20.00,A PERSON\n"
        "Cleared,12/03/2026,Made-up Fee,0.00,,A PERSON\n",
        "citi_card",
    )
    assert [row["amount"] for row in rows] == [
        Decimal("-5.00"),
        Decimal("20.00"),
        Decimal("0.00"),
    ]


def test_bank_without_categories_gets_a_blank_one():
    rows = parse(
        "Posted Date,Reference Number,Payee,Address,Amount\n"
        '12/01/2026,123,Made-up Cafe,"CHICAGO, IL","-1,234.50"\n',
        "bank_of_america_card",
    )
    assert rows[0]["category"] == ""
    assert rows[0]["amount"] == Decimal("-1234.50")


def test_wrong_bank_is_refused():
    with pytest.raises(ValueError, match="Missing columns: Debit, Credit"):
        parse("Date,Description,Amount\n", "citi_card")


def test_unknown_bank_is_refused():
    with pytest.raises(ValueError, match="don't support this bank"):
        parse("Date,Description,Amount\n", "made_up_bank")


def test_bad_amount_says_which_line():
    with pytest.raises(ValueError, match="Line 3: can't read this amount"):
        parse(
            "Date,Description,Category,Amount\n"
            "2026-12-01,Made-up Cafe,Dining,5.00\n"
            "2026-12-02,Made-up Cafe,Dining,oops\n",
            "sample",
        )
