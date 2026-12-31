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


def upload(client, content, label="sample", **fields):
    return client.post(
        "/api/uploads",
        files={"file": ("purchases.csv", content)},
        data={"label": label, **fields},
    )


def added_and_skipped(response):
    answer = response.json()
    return answer["added"], answer["skipped"]


def test_labels_used_before_are_listed(client):
    assert client.get("/api/labels").json() == []

    upload(client, SAMPLE.read_bytes(), label="  Chase   Card ")

    assert client.get("/api/labels").json() == ["chase card"]


def test_uploaded_purchases_show_up_in_their_month(client):
    response = upload(client, SAMPLE.read_bytes())
    december = client.get("/api/months/2026/12").json()

    assert response.json() == {
        "added": 8,
        "skipped": 0,
        "kinds": {"purchase": 8},
        "unreadable": [],
        "latest": "2026-12-15",
    }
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

    assert added_and_skipped(second) == (0, 8)
    assert client.get("/api/months/2026/12").json()["spent"] == 185


def test_same_file_with_another_label_is_saved_separately(client):
    upload(client, SAMPLE.read_bytes())
    second_card = upload(client, SAMPLE.read_bytes(), label="Second Card")

    assert added_and_skipped(second_card) == (8, 0)


def test_latest_is_the_newest_date_even_if_it_is_not_last(client):
    # Many banks list the newest purchase first
    content = (
        b"Date,Description,Category,Amount\n"
        b"2027-01-01,Campus Coffee,Dining,5.25\n"
        b"2026-12-31,Taco Place,Dining,12.75\n"
    )

    assert upload(client, content).json()["latest"] == "2027-01-01"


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


def test_blank_label_is_rejected(client):
    response = upload(client, SAMPLE.read_bytes(), label="  ")

    assert response.status_code == 400
    assert response.json()["detail"] == "Write a label for this file."


def test_unclear_file_asks_first_and_saves_after_the_answer(client):
    content = (
        b"Date,Description,Amount\n"
        b"2026-12-01,Campus Coffee,5.25\n"
        b"2026-12-02,Made-up Store,-20.00\n"
    )

    question = upload(client, content)

    assert question.status_code == 409
    assert question.json()["detail"] == {
        "date": "2026-12-01",
        "description": "Campus Coffee",
        "amount": "5.25",
    }
    assert client.get("/api/months/2026/12").json()["transactions"] == []

    answer = upload(client, content, example_was_spent="true")

    assert answer.json()["kinds"] == {"purchase": 1, "refund": 1}
    assert client.get("/api/months/2026/12").json()["spent"] == 5.25


def test_file_that_is_not_a_csv_is_rejected(client):
    response = upload(client, b"\xff\xfe\x00\x01")

    assert response.status_code == 400
    assert response.json()["detail"] == "We can't read this file as a CSV."


def test_file_with_no_transactions_is_rejected(client):
    response = upload(client, b"Date,Description,Category,Amount\n")

    assert response.status_code == 400
    assert response.json()["detail"] == "This file has no transactions."


def test_bad_row_is_reported_and_the_rest_is_saved(client):
    content = (
        b"Date,Description,Category,Amount\n"
        b"2026-12-01,Campus Coffee,Dining,5.25\n"
        b"not a date,Taco Place,Dining,12.75\n"
    )

    response = upload(client, content)

    assert response.json()["added"] == 1
    assert response.json()["unreadable"] == [
        {"line": 3, "reason": "can't read this date: 'not a date'"}
    ]
    assert client.get("/api/months/2026/12").json()["spent"] == 5.25
