"""The web API: the React page asks for data here and gets JSON back."""

import csv
import io
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Path, UploadFile

from banks import BANKS
from categories import categorize
from db import connect, get_month, save_transactions
from parser import parse_csv
from totals import total_refunded, total_spent, totals_by_category, totals_by_day

app = FastAPI(title="Spending Dashboard")


@app.get("/api/banks")
def list_banks():
    """Return the banks we support, for the upload menu."""
    return list(BANKS)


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
    bank: Annotated[str, Form()],
    account: Annotated[str, Form()] = "",
):
    """Save the new transactions from one bank CSV.

    account is only needed for a second card at the same bank.
    """
    try:
        text = file.file.read().decode("utf-8-sig")
        rows = parse_csv(io.StringIO(text, newline=""), bank)
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(status_code=400, detail="We can't read this file as a CSV.")
    except ValueError as error:  # parser.py explains what's wrong
        raise HTTPException(status_code=400, detail=str(error))

    transactions = [categorize(row) for row in rows]
    account = account.strip().lower() or bank
    with connect() as connection:
        added = save_transactions(connection, account, transactions)

    return {"added": added, "skipped": len(transactions) - added}
