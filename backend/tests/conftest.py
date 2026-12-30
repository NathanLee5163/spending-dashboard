"""Setup shared by the tests. pytest finds this file by its name."""

from pathlib import Path

import pytest

from db import connect

SCHEMA = Path(__file__).parent.parent / "schema.sql"


@pytest.fixture
def connection():
    """Give each test its own empty table, so your saved data is never touched."""
    connection = connect()
    # pg_temp is a private space that PostgreSQL deletes when we disconnect
    connection.execute("SET search_path TO pg_temp")
    connection.execute(SCHEMA.read_text())
    yield connection
    connection.close()
