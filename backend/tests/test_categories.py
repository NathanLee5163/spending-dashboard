"""Check that categories.py picks the right category and kind, using made-up rows."""

import pytest

from categories import categorize


def run(description, category="", amount=-5):
    """Categorize one made-up row. It's a $5 purchase unless we say otherwise."""
    return categorize(
        {"description": description, "category": category, "amount": amount}
    )


def test_bank_category_is_used_first():
    # The description says Dining, but the bank's category wins
    assert run("STARBUCKS", category="Groceries")["category"] == "Groceries"


# pytest runs this test once for each pair below
@pytest.mark.parametrize(
    "description, expected",
    [
        ("STARBUCKS STORE 123", "Dining"),
        ("MCDONALD'S #45", "Dining"),
        ("UBER   *EATS", "Dining"),  # the longest match beats "uber"
        ("UBER *TRIP", "Transport"),
        ("MAIN STREET PARKING", "Transport"),
        ("SINGAPORE STORE", "Other"),  # must not match "gap"
        ("JOE'S PLACE", "Other"),
    ],
)
def test_category_comes_from_the_description(description, expected):
    assert run(description)["category"] == expected


def test_unknown_bank_category_falls_back_to_the_description():
    assert run("STARBUCKS", category="Personal")["category"] == "Dining"


def test_money_out_is_a_purchase():
    assert run("STARBUCKS", amount=-5)["kind"] == "purchase"


def test_money_back_from_a_store_is_a_refund():
    assert run("AMAZON REFUND", amount=30)["kind"] == "refund"


@pytest.mark.parametrize(
    "description",
    ["Payment Thank You-Mobile", "ONLINE PAYMENT, THANK YOU", "MOBILE PYMT", "AUTOPAY"],
)
def test_paying_the_card_is_a_transfer(description):
    assert run(description, amount=200)["kind"] == "transfer"
