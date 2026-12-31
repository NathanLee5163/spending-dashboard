"""Turn a CSV from any bank into the same clean rows.

It finds the columns by their names, so it still works when a bank adds, moves
or removes a column we don't need. Rows it can't read are skipped and reported.
"""

import csv
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from banks import COLUMN_NAMES, DATE_FORMATS, IGNORED_WORDS
from categories import clean_description

# Some banks put a summary above the column names, so look a few lines down
MAX_HEADER_LINE = 30


class UnclearSign(Exception):
    """We can't tell if a positive amount means spending, so the user has to say."""

    def __init__(self, example):
        super().__init__("We can't tell which amounts are purchases.")
        self.example = example  # one row to ask the user about


def parse_csv(file, example_was_spent=None):
    """Read an open CSV file and return (transactions, unreadable lines).

    example_was_spent is the user's answer after an UnclearSign error.
    """
    reader = csv.reader(file)
    header, columns = find_header(reader)

    rows = []
    unreadable = []
    for values in reader:
        if not any(value.strip() for value in values):
            continue  # blank line
        try:
            rows.append(read_row(values, header, columns))
        except ValueError as error:
            unreadable.append({"line": reader.line_num, "reason": str(error)})

    if not rows and unreadable:
        first = unreadable[0]
        raise ValueError(
            "We couldn't read any rows in this file. "
            f"Line {first['line']}: {first['reason']}."
        )
    if not rows:
        raise ValueError("This file has no transactions.")
    return fix_signs(rows, example_was_spent), unreadable


# --- Finding the columns ---


def find_header(reader):
    """Read down to the line with the column names. Return it and our columns."""
    first_line = None
    for values in reader:
        first_line = first_line or values
        columns = find_columns(values)
        has_amount = "amount" in columns or "debit" in columns
        if "date" in columns and "description" in columns and has_amount:
            check_not_checking(values)
            return values, columns
        if reader.line_num >= MAX_HEADER_LINE:
            break

    found = ", ".join(name for name in first_line or [] if name.strip())
    raise ValueError(
        "We need columns for the date, description and amount. "
        f"The first line of this file has: {found or 'nothing'}"
    )


def find_columns(header):
    """Match our column names to positions: {"date": 0, "description": 2, ...}."""
    names = [clean_name(name) for name in header]
    columns = {}
    for field, choices in COLUMN_NAMES.items():
        position = find_column(names, choices)
        if position is not None:
            columns[field] = position

    # Money out and money in only work as a pair of two different columns
    if columns.get("debit") == columns.get("credit") or not (
        "debit" in columns and "credit" in columns
    ):
        columns.pop("debit", None)
        columns.pop("credit", None)
    return columns


def find_column(names, choices):
    """Return the position of the best match, or None."""
    # First try the exact name, such as "amount"
    for choice in choices:
        if choice in names:
            return names.index(choice)
    # Then a longer name that contains it, such as "amount usd"
    for choice in choices:
        for position, name in enumerate(names):
            if f" {choice} " in f" {name} " and not IGNORED_WORDS & set(name.split()):
                return position
    return None


def clean_name(text):
    """Make column names easy to compare: "Trans. Date" -> "trans date"."""
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def check_not_checking(header):
    """Stop if this is a checking account, which has a running balance.

    Paying your card from checking would count as spending, on top of the
    purchases it paid for.
    """
    for name in header:
        if {"balance", "bal"} & set(clean_name(name).split()):
            raise ValueError(
                "This looks like a checking account, because it has a balance column. "
                "Only credit cards work for now."
            )


# --- Reading one row ---


def read_row(values, header, columns):
    """Turn one line of the CSV into our format. fix_signs finishes the amount."""
    if any(value.strip() for value in values[len(header) :]):
        raise ValueError("it has more values than there are columns")
    # Fill in any values missing from the end of the line
    values = values + [""] * (len(header) - len(values))

    def get(field):
        return values[columns[field]].strip() if field in columns else ""

    amount, direction_known = read_amount(get)
    return {
        "date": to_date(get("date")),
        "description": get("description"),
        "category": get("category"),
        "amount": amount,
        "direction_known": direction_known,
    }


def read_amount(get):
    """Return the amount, and True if the file says which direction it went."""
    # Two columns: the column gives the direction, so ignore the bank's sign
    if get("debit") or get("credit"):
        debit = to_decimal(get("debit") or "0")
        credit = to_decimal(get("credit") or "0")
        if debit and credit:
            raise ValueError("it has both a debit and a credit")
        return abs(credit) - abs(debit), True

    amount = to_decimal(get("amount"))
    direction = get("type").lower()
    if direction == "debit":
        return -abs(amount), True
    if direction == "credit":
        return abs(amount), True
    return amount, False


def to_date(text):
    """Turn text like "12/01/2026" into a date."""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            pass  # try the next format
    raise ValueError(f"can't read this date: {text!r}")


def to_decimal(text):
    """Turn text like "$1,234.50" or "(5.00)" into an exact number."""
    number = text.replace("$", "").replace(" ", "")
    if number.startswith("(") and number.endswith(")"):
        number = "-" + number[1:-1]  # accountants write -5.00 as (5.00)
    number = re.sub(r",(?=\d{3})", "", number)  # only commas between thousands

    try:
        amount = Decimal(number)
        # The database keeps cents and up to 8 digits before them
        if abs(amount) < 100_000_000 and amount == round(amount, 2):
            return amount
    except InvalidOperation:
        pass
    raise ValueError(f"can't read this amount: {text!r}")


# --- Working out which amounts are purchases ---


def fix_signs(rows, example_was_spent):
    """Make money out negative and money in positive, whatever the bank does."""
    unclear = [row for row in rows if not row["direction_known"] and row["amount"]]
    flip = bool(unclear) and purchases_are_positive(unclear, example_was_spent)

    transactions = []
    for row in rows:
        known = row["direction_known"]
        amount = -row["amount"] if flip and not known else row["amount"]
        transactions.append(
            {
                "date": row["date"],
                "description": row["description"],
                "category": row["category"],
                "amount": amount,
            }
        )
    return transactions


def purchases_are_positive(rows, example_was_spent):
    """Return True if this bank writes purchases as positive amounts."""
    # 1. The user told us about the example, which is the first row
    if example_was_spent is not None:
        return (rows[0]["amount"] > 0) == example_was_spent

    # 2. Paying off the card is money in, so purchases have the other sign
    payments = [
        row["amount"] > 0
        for row in rows
        if "payment thank you" in clean_description(row["description"])
    ]
    if payments and len(set(payments)) == 1:
        return not payments[0]

    # 3. Most rows on a card are purchases, so go with a clear majority
    positive = sum(row["amount"] > 0 for row in rows)
    if positive >= len(rows) * 2 / 3:
        return True
    if positive <= len(rows) / 3:
        return False

    # 4. Don't guess. A wrong sign would turn your spending into refunds.
    raise UnclearSign(rows[0])


# Runs only with "python3 backend/parser.py", not when another file imports this
if __name__ == "__main__":
    with open("sample.csv", newline="", encoding="utf-8-sig") as file:
        transactions, unreadable = parse_csv(file)
    for transaction in transactions:
        print(
            transaction["date"],
            transaction["description"],
            transaction["category"],
            transaction["amount"],
        )
    print(f"Lines we couldn't read: {len(unreadable)}")
