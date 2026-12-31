"""Save transactions in PostgreSQL and read one month back."""

import os
from datetime import date

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# %(name)s is a blank that psycopg fills in safely from a dictionary
INSERT_TRANSACTION = """
    INSERT INTO transactions
        (account, date, description, category, kind, amount, copy_number)
    VALUES
        (%(account)s, %(date)s, %(description)s, %(category)s, %(kind)s,
         %(amount)s, %(copy_number)s)
    ON CONFLICT DO NOTHING
"""

SELECT_MONTH = """
    SELECT id, account, date, description, category, kind, amount
    FROM transactions
    WHERE date >= %(start)s AND date < %(end)s
    ORDER BY date, id
"""


def connect():
    """Open a connection to the database, using the password in .env."""
    load_dotenv()
    return psycopg.connect(
        host="127.0.0.1",
        # The end-to-end tests set POSTGRES_DB, so they never touch your real data
        dbname=os.environ.get("POSTGRES_DB", "spending"),
        user="spending",
        password=os.environ["POSTGRES_PASSWORD"],
        row_factory=dict_row,  # give each row back as a dictionary
    )


def save_transactions(connection, account, transactions):
    """Save the transactions we don't have yet and return how many were new."""
    rows = [{**t, "account": account} for t in add_copy_numbers(transactions)]
    if not rows:
        return 0
    with connection.cursor() as cursor:
        cursor.executemany(INSERT_TRANSACTION, rows)
        return cursor.rowcount


def add_copy_numbers(transactions):
    """Number identical transactions 1, 2, 3... so each one can be saved."""
    seen = {}
    numbered = []
    for transaction in transactions:
        key = (transaction["date"], transaction["description"], transaction["amount"])
        seen[key] = seen.get(key, 0) + 1
        numbered.append({**transaction, "copy_number": seen[key]})
    return numbered


def get_labels(connection):
    """Return every label used so far, in alphabetical order."""
    rows = connection.execute("SELECT DISTINCT account FROM transactions ORDER BY account")
    return [row["account"] for row in rows]


def get_month(connection, year, month):
    """Return every transaction from one month, earliest first."""
    start = date(year, month, 1)
    # December is followed by January of the next year
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return connection.execute(SELECT_MONTH, {"start": start, "end": end}).fetchall()


# Runs only with "python3 backend/db.py": saves sample.csv, then reads it back
if __name__ == "__main__":
    from categories import categorize
    from parser import parse_csv
    from totals import total_spent

    with open("sample.csv", newline="", encoding="utf-8-sig") as file:
        rows, _ = parse_csv(file)  # sample.csv has no unreadable lines
    transactions = [categorize(row) for row in rows]

    # "with" saves the changes at the end, or undoes them all if there's an error
    with connect() as connection:
        added = save_transactions(connection, "sample", transactions)
        december = get_month(connection, 2026, 12)

    print(f"New: {added}, skipped: {len(transactions) - added}")
    print(f"December has {len(december)} transactions, {total_spent(december):.2f} spent")
