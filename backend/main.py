"""The web API: the React page asks for data here and gets JSON back."""

import csv
import io
from collections import Counter
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Path, UploadFile

from categories import categorize
from db import connect, get_labels, get_month, save_transactions
from parser import UnclearSign, parse_csv
from totals import total_refunded, total_spent, totals_by_category, totals_by_day

app = FastAPI(title="Spending Dashboard")


@app.get("/api/labels")
def list_labels():
    """Return the labels used so far, so the page can suggest them."""
    with connect() as connection:
        return get_labels(connection)


# ge and le mean "at least" and "at most", so month 13 gets a clear error
@app.get("/api/months/{year}/{month}")
def show_month(
    year: Annotated[int, Path(ge=2000, le=2100)],
    month: Annotated[int, Path(ge=1, le=12)],
):
    """Return everything the page shows for one month."""
    with connect() as connection:
        transactions = get_month(connection, year, month)

    return {
        "spent": total_spent(transactions),
        "refunded": total_refunded(transactions),
        "categories": totals_by_category(transactions),
        "days": totals_by_day(transactions),
        "transactions": transactions,
    }


@app.post("/api/uploads")
def upload_csv(
    file: UploadFile,
    label: Annotated[str, Form()],
    example_was_spent: Annotated[bool | None, Form()] = None,
):
    """Save the new transactions from one CSV.

    label is your name for the card. Use the same one each time, because repeats
    are only skipped within one label.
    example_was_spent is only sent after we asked about an example (error 409).
    """
    label = " ".join(label.lower().split())  # "Chase " and "chase" are the same card
    if not label:
        raise HTTPException(status_code=400, detail="Write a label for this file.")

    try:
        text = file.file.read().decode("utf-8-sig")
        rows, unreadable = parse_csv(io.StringIO(text, newline=""), example_was_spent)
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(status_code=400, detail="We can't read this file as a CSV.")
    except ValueError as error:  # parser.py explains what's wrong
        raise HTTPException(status_code=400, detail=str(error))
    except UnclearSign as error:  # nothing is saved until the user answers
        example = error.example
        raise HTTPException(
            status_code=409,
            detail={
                "date": example["date"].isoformat(),
                "description": example["description"],
                "amount": str(abs(example["amount"])),
            },
        )

    transactions = [categorize(row) for row in rows]
    with connect() as connection:
        added = save_transactions(connection, label, transactions)

    return {
        "added": added,
        "skipped": len(transactions) - added,
        # How many of each kind are in the file, so a mix-up is easy to notice
        "kinds": Counter(row["kind"] for row in transactions),
        "unreadable": unreadable,
        # The page shows this date's month after the upload
        "latest": max(row["date"] for row in transactions),
    }
