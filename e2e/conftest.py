"""Starts a separate copy of the whole app for the end-to-end tests.

It has its own database and ports, so it never touches your saved data and
can run while you use the app. Everything is stopped when the tests end.
"""

import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen

import pytest

from db import connect

ROOT = Path(__file__).parent.parent
TEST_DATABASE = "spending_e2e"  # the real one is called spending
API_URL = "http://127.0.0.1:8001"  # the real one uses 8000
PAGE_URL = "http://localhost:5174"  # the real one uses 5173


@pytest.fixture(scope="session")
def test_database():
    """Create an empty database, and delete it when the tests end."""
    with connect() as connection:
        connection.autocommit = True  # PostgreSQL needs this to create a database
        # A test run that crashed may have left the old one behind
        connection.execute(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {TEST_DATABASE}")

        with pytest.MonkeyPatch.context() as settings:
            # From here on, connect() uses the test database, also in the test API
            settings.setenv("POSTGRES_DB", TEST_DATABASE)
            with connect() as test_connection:
                # The tests empty the table, so never go on with the real database
                assert test_connection.info.dbname == TEST_DATABASE
                test_connection.execute((ROOT / "backend/schema.sql").read_text())
            yield

        connection.execute(f"DROP DATABASE {TEST_DATABASE} WITH (FORCE)")


# Playwright looks for a fixture named base_url, so page.goto("/") opens this address
@pytest.fixture(scope="session")
def base_url(test_database):
    """Start the API and the page, and stop both when the tests end."""
    api = [sys.executable, "-m", "uvicorn", "main:app", "--app-dir", "backend", "--port", "8001"]
    # strictPort: stop with an error if the port is taken, instead of picking another
    page = ["node", "node_modules/vite/bin/vite.js", "--port", "5174", "--strictPort"]

    with (
        running(api, ROOT, f"{API_URL}/api/labels"),
        running(page, ROOT / "frontend", PAGE_URL),
    ):
        yield PAGE_URL


@contextmanager
def running(command, folder, url):
    """Run a program while the "with" block is active, then stop it."""
    # An old copy left running would answer the tests instead of the new code
    if answers(url):
        raise RuntimeError(f"Something is already running at {url}. Stop it first.")

    program = subprocess.Popen(command, cwd=folder, env={**os.environ, "API_URL": API_URL})
    try:
        for _ in range(150):  # wait up to 30 seconds
            if answers(url):
                break
            if program.poll() is not None:  # it stopped by itself
                raise RuntimeError(f"Couldn't start {url}. The reason is printed above.")
            time.sleep(0.2)
        else:  # the loop ended without a break
            raise RuntimeError(f"{url} didn't answer within 30 seconds.")
        yield
    finally:  # runs even if a test fails
        program.terminate()
        program.wait()


def answers(url):
    """Say whether a program answers at this address without an error."""
    try:
        urlopen(url, timeout=5).close()
        return True
    except OSError:  # nothing is listening, or it answered with an error
        return False


@pytest.fixture(autouse=True)
def empty_table(test_database):
    """Start every test with no transactions."""
    with connect() as connection:
        connection.execute("TRUNCATE transactions")
