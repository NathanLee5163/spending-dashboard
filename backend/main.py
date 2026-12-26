"""The web API: the React page asks for data here and gets JSON back."""

from fastapi import FastAPI

from banks import BANKS

app = FastAPI(title="Spending Dashboard")


@app.get("/api/banks")
def list_banks():
    """Return the banks we support, for the upload menu."""
    return list(BANKS)
