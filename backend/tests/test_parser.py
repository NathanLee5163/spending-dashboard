"""Check that parser.py reads CSVs from different banks, using made-up files."""

from datetime import date
from decimal import Decimal
from io import StringIO

import pytest

from parser import UnclearSign, parse_csv


def parse(text, example_was_spent=None):
    """Parse text as if it were a CSV file. StringIO makes text act like a file."""
    return parse_csv(StringIO(text), example_was_spent)


def amounts(text, example_was_spent=None):
    """Return only the amounts, as text."""
    transactions, _ = parse(text, example_was_spent)
    return [str(row["amount"]) for row in transactions]


# The same purchase, as each bank would write it
@pytest.mark.parametrize(
    "text",
    [
        # Chase
        "Transaction Date,Post Date,Description,Category,Type,Amount,Memo\n"
        "12/01/2026,12/02/2026,Made-up Cafe,Food & Drink,Sale,-5.00,\n",
        # Chase if it added a column, removed two and moved the rest
        "Amount,Rewards,Description,Category,Transaction Date\n"
        "-5.00,12,Made-up Cafe,Food & Drink,12/01/2026\n",
        # Chase if it renamed some
        "Date of Transaction,Merchant Name,Spending Category,Amount (USD)\n"
        "12/01/2026,Made-up Cafe,Food & Drink,-5.00\n",
        # Discover: purchases are positive
        "Trans. Date,Post Date,Description,Amount,Category\n"
        "12/01/2026,12/01/2026,Made-up Cafe,5.00,Food & Drink\n",
        # Capital One: debit and credit columns
        "Transaction Date,Posted Date,Card No.,Description,Category,Debit,Credit\n"
        "2026-12-01,2026-12-02,1234,Made-up Cafe,Food & Drink,5.00,\n",
        # A summary above the column names
        "Card summary,,,\n\nDate,Description,Category,Amount\n"
        "12/01/2026,Made-up Cafe,Food & Drink,5.00\n",
    ],
)
def test_every_layout_becomes_our_format(text):
    transactions, unreadable = parse(text)

    assert unreadable == []
    assert transactions == [
        {
            "date": date(2026, 12, 1),
            "description": "Made-up Cafe",
            "category": "Food & Drink",
            "amount": Decimal("-5.00"),
        }
    ]


def test_debit_is_money_out_and_credit_is_money_in():
    # Citi writes credits as negative
    text = (
        "Status,Date,Description,Debit,Credit,Member Name\n"
        "Cleared,12/01/2026,Made-up Cafe,5.00,,A PERSON\n"
        "Cleared,12/02/2026,Made-up Refund,,-20.00,A PERSON\n"
        "Cleared,12/03/2026,Made-up Fee,0.00,,A PERSON\n"
    )
    assert amounts(text) == ["-5.00", "20.00", "0.00"]


def test_type_column_can_give_the_direction():
    text = (
        "Date,Description,Amount,Transaction Type\n"
        "12/01/2026,Made-up Cafe,5.00,debit\n"
        "12/02/2026,Made-up Refund,20.00,credit\n"
    )
    assert amounts(text) == ["-5.00", "20.00"]


def test_bank_without_categories_gets_a_blank_one():
    # Bank of America
    transactions, _ = parse(
        "Posted Date,Reference Number,Payee,Address,Amount\n"
        '12/01/2026,123,Made-up Cafe,"CHICAGO, IL","-1,234.50"\n'
    )
    assert transactions[0]["description"] == "Made-up Cafe"
    assert transactions[0]["category"] == ""
    assert transactions[0]["amount"] == Decimal("-1234.50")


# --- Which amounts are purchases ---


def test_card_payment_shows_which_sign_is_spending():
    # Only one purchase against two rows of money in, but the payment settles it
    text = (
        "Date,Description,Amount\n"
        "12/01/2026,Made-up Cafe,5.00\n"
        "12/02/2026,Made-up Refund,-20.00\n"
        '12/03/2026,"ONLINE PAYMENT, THANK YOU",-50.00\n'
    )
    assert amounts(text) == ["-5.00", "20.00", "50.00"]


def test_most_rows_are_purchases():
    text = (
        "Date,Description,Amount\n"
        "12/01/2026,Made-up Refund,20.00\n"
        "12/02/2026,Made-up Cafe,-5.00\n"
        "12/03/2026,Made-up Cafe,-6.00\n"
    )
    assert amounts(text) == ["20.00", "-5.00", "-6.00"]


UNCLEAR = (
    "Date,Description,Amount\n"
    "12/01/2026,Made-up Store,20.00\n"
    "12/02/2026,Made-up Cafe,-5.00\n"
)


def test_unclear_file_is_never_guessed():
    with pytest.raises(UnclearSign) as error:
        parse(UNCLEAR)

    assert error.value.example["description"] == "Made-up Store"


def test_answer_about_the_example_settles_it():
    assert amounts(UNCLEAR, example_was_spent=True) == ["-20.00", "5.00"]
    assert amounts(UNCLEAR, example_was_spent=False) == ["20.00", "-5.00"]


# --- Rows and files we can't read ---


def test_bad_rows_are_skipped_and_reported():
    transactions, unreadable = parse(
        "Date,Description,Amount\n"
        "12/01/2026,Made-up Cafe,5.00\n"
        "\n"
        "Pending,Made-up Cafe,5.00\n"
        "12/03/2026,Made-up Cafe,oops\n"
        "12/04/2026,Made-up Cafe, with a comma,5.00\n"
    )
    assert len(transactions) == 1
    assert unreadable == [
        {"line": 4, "reason": "can't read this date: 'Pending'"},
        {"line": 5, "reason": "can't read this amount: 'oops'"},
        {"line": 6, "reason": "it has more values than there are columns"},
    ]


@pytest.mark.parametrize(
    "text, expected",
    [("$1234.5", "-1234.5"), ("(5.00)", "-5.00"), ("- $5.00", "-5.00")],
)
def test_amounts_can_be_written_in_different_ways(text, expected):
    assert amounts(f"Date,Description,Amount\n12/01/2026,Cafe,{text}\n") == [expected]


# "5,25" is how some countries write 5.25. Reading it as 525 would be worse than
# not reading it.
@pytest.mark.parametrize("text", ["", "NaN", "5.255", "999999999", '"5,25"'])
def test_strange_amounts_are_not_guessed(text):
    with pytest.raises(ValueError, match="Line 2: can't read this amount"):
        parse(f"Date,Description,Amount\n12/01/2026,Cafe,{text}\n")


def test_missing_column_says_what_the_file_has():
    with pytest.raises(ValueError) as error:
        parse("Date,Description,Rewards\n12/01/2026,Made-up Cafe,5\n")

    assert str(error.value) == (
        "We need columns for the date, description and amount. "
        "The first line of this file has: Date, Description, Rewards"
    )


def test_checking_account_is_refused():
    with pytest.raises(ValueError, match="looks like a checking account"):
        parse("Date,Description,Amount,Running Bal.\n12/01/2026,Cafe,-5.00,100.00\n")


@pytest.mark.parametrize("text", ["Date,Description,Amount\n", "Date,Description,Amount\n\n"])
def test_file_with_no_rows_is_refused(text):
    with pytest.raises(ValueError, match="This file has no transactions."):
        parse(text)


def test_empty_file_is_refused():
    with pytest.raises(ValueError, match="We need columns"):
        parse("")
