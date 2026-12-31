"""Add up purchases and refunds. Card payments never count."""

import sys
from decimal import Decimal

from categories import categorize
from parser import parse_csv


def total_spent(transactions):
    """Add up every purchase."""
    return sum(totals_by_category(transactions).values(), Decimal("0"))


def total_refunded(transactions):
    """Add up every refund. This is kept separate from spending."""
    refunds = [t["amount"] for t in transactions if t["kind"] == "refund"]
    return sum(refunds, Decimal("0"))


def totals_by_category(transactions):
    """Return how much was spent in each category, biggest first."""
    totals = add_up_purchases(transactions, "category")
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def totals_by_day(transactions):
    """Return how much was spent on each date, earliest first."""
    totals = add_up_purchases(transactions, "date")
    return dict(sorted(totals.items()))


def add_up_purchases(transactions, field):
    """Add up purchases that share the same field, such as "category" or "date"."""
    totals = {}
    for transaction in transactions:
        if transaction["kind"] != "purchase":
            continue
        group = transaction[field]
        # Purchases are negative, so subtracting one makes the total go up
        totals[group] = totals.get(group, Decimal("0")) - transaction["amount"]
    return totals


# Runs only with "python3 backend/totals.py". It uses sample.csv unless you
# give it another file: python3 backend/totals.py my_file.csv
if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) == 2 else "sample.csv"
    with open(path, newline="", encoding="utf-8-sig") as file:
        rows, unreadable = parse_csv(file)
    transactions = [categorize(row) for row in rows]

    for category, total in totals_by_category(transactions).items():
        print(f"{category}: {total:.2f}")
    print()
    for day, total in totals_by_day(transactions).items():
        print(f"{day}: {total:.2f}")
    print()
    print(f"Spent: {total_spent(transactions):.2f}")
    print(f"Refunded: {total_refunded(transactions):.2f}")
    print(f"Lines we couldn't read: {len(unreadable)}")
