"""Tests for main.py. PostgreSQL has to be running: docker compose up -d --wait"""

from contextlib import nullcontext
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main

SAMPLE = Path(__file__).parent.parent.parent / "sample.csv"


@pytest.fixture
def client(connection, monkeypatch):
    """Send requests to the API, using the empty test table instead of real data."""
    # nullcontext stops main.py from closing the connection after each request
    monkeypatch.setattr(main, "connect", lambda: nullcontext(connection))
    return TestClient(main.app)


def upload(client, content, bank="sample", account=""):
    return client.post(
        "/api/uploads",
        files={"file": ("purchases.csv", content)},
        data={"bank": bank, "account": account},
    )


def test_banks_are_listed(client):
    response = client.get("/api/banks")

    assert response.status_code == 200
    assert "chase_card" in response.json()


def test_uploaded_purchases_show_up_in_their_month(client):
    response = upload(client, SAMPLE.read_bytes())
    december = client.get("/api/months/2026/12").json()

    assert response.json() == {"added": 8, "skipped": 0}
    assert december["spent"] == 185
    assert december["refunded"] == 0
    assert december["categories"] == {
        "Groceries": 80,
        "Transport": 55,
        "Dining": 36,
        "Fun": 14,
    }
    assert december["days"]["2026-12-01"] == 42.5
    assert len(december["transactions"]) == 8


def test_uploading_the_same_file_twice_does_not_double_the_total(client):
    upload(client, SAMPLE.read_bytes())
    second = upload(client, SAMPLE.read_bytes())

    assert second.json() == {"added": 0, "skipped": 8}
    assert client.get("/api/months/2026/12").json()["spent"] == 185


def test_second_card_at_the_same_bank_is_saved_separately(client):
    upload(client, SAMPLE.read_bytes())
    second_card = upload(client, SAMPLE.read_bytes(), account="Second Card")

    assert second_card.json() == {"added": 8, "skipped": 0}


def test_month_with_no_purchases_is_empty(client):
    response = client.get("/api/months/2026/11")

    assert response.status_code == 200
    assert response.json() == {
        "spent": 0,
        "refunded": 0,
        "categories": {},
        "days": {},
        "transactions": [],
    }


def test_month_13_is_rejected(client):
    assert client.get("/api/months/2026/13").status_code == 422


def test_wrong_bank_says_which_column_is_missing(client):
    response = upload(client, SAMPLE.read_bytes(), bank="chase_card")

    assert response.status_code == 400
    assert "Transaction Date" in response.json()["detail"]


def test_file_that_is_not_a_csv_is_rejected(client):
    response = upload(client, b"\xff\xfe\x00\x01")

    assert response.status_code == 400
    assert response.json()["detail"] == "We can't read this file as a CSV."


def test_file_with_one_bad_row_saves_nothing(client):
    content = (
        b"Date,Description,Category,Amount\n"
        b"2026-12-01,Campus Coffee,Dining,5.25\n"
        b"not a date,Taco Place,Dining,12.75\n"
    )

    response = upload(client, content)

    assert response.status_code == 400
    assert "Line 3" in response.json()["detail"]
    assert client.get("/api/months/2026/12").json()["transactions"] == []
