"""Turn any bank's CSV into the same clean rows, using the settings in banks.py."""

import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation

from banks import BANKS


def parse_csv(file, bank_name):
    """Read an open CSV file and return a list of transactions."""
    if bank_name not in BANKS:
        raise ValueError(f"We don't support this bank yet: {bank_name}")
    bank = BANKS[bank_name]

    reader = csv.DictReader(file)
    check_columns(reader.fieldnames or [], bank, bank_name)

    transactions = []
    for row in reader:
        try:
            transactions.append(clean_row(row, bank))
        except ValueError as error:
            raise ValueError(f"Line {reader.line_num}: {error}")
    return transactions


def check_columns(found, bank, bank_name):
    """Stop if the file doesn't have the columns this bank should have."""
    missing = [name for name in bank["columns"].values() if name not in found]
    if missing:
        raise ValueError(
            f"This doesn't look like a {bank_name} file. "
            f"Missing columns: {', '.join(missing)}"
        )


def clean_row(row, bank):
    """Turn one line of the bank's CSV into our format."""
    # DictReader stores extra values under None and fills missing ones with None
    if None in row or None in row.values():
        raise ValueError("wrong number of columns")

    columns = bank["columns"]
    date_text = row[columns["date"]].strip()
    return {
        "date": datetime.strptime(date_text, bank["date_format"]).date(),
        "description": row[columns["description"]].strip(),
        # Some banks have no category, so leave it blank for categories.py
        "category": row[columns["category"]].strip() if "category" in columns else "",
        "amount": get_amount(row, bank),
    }


def get_amount(row, bank):
    """Return the amount with our sign: money out is negative, money in is positive."""
    columns = bank["columns"]

    if "amount" in columns:
        amount = to_decimal(row[columns["amount"]])
        return -amount if bank["purchases_are_positive"] else amount

    # Two columns: the column gives the direction, so ignore the bank's sign
    debit = row[columns["debit"]].strip()
    credit = row[columns["credit"]].strip()
    if debit and not credit:
        return -abs(to_decimal(debit))
    if credit and not debit:
        return abs(to_decimal(credit))
    raise ValueError("expected an amount in either Debit or Credit")


def to_decimal(text):
    """Turn text like "$1,234.50" into an exact number."""
    try:
        return Decimal(text.replace("$", "").replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"can't read this amount: {text!r}")


# Runs only with "python3 backend/parser.py", not when another file imports this
if __name__ == "__main__":
    with open("sample.csv", newline="", encoding="utf-8-sig") as file:
        for transaction in parse_csv(file, "sample"):
            print(
                transaction["date"],
                transaction["description"],
                transaction["category"],
                transaction["amount"],
            )
