"""How each bank writes its CSV files. parser.py uses this to read them.

columns: our name -> the column name in that bank's CSV.
Most banks have one "amount" column. Some split it into "debit" (money spent)
and "credit" (payments and refunds), so they don't need purchases_are_positive.
"""

BANKS = {
    # Made-up data for testing
    "sample": {
        "columns": {
            "date": "Date",
            "description": "Description",
            "category": "Category",
            "amount": "Amount",
        },
        "date_format": "%Y-%m-%d",  # 2026-12-01
        "purchases_are_positive": True,
    },
    "chase_card": {
        "columns": {
            "date": "Transaction Date",
            "description": "Description",
            "category": "Category",
            "amount": "Amount",
        },
        "date_format": "%m/%d/%Y",  # 12/01/2026
        "purchases_are_positive": False,
    },
    # No category column
    "bank_of_america_card": {
        "columns": {
            "date": "Posted Date",
            "description": "Payee",
            "amount": "Amount",
        },
        "date_format": "%m/%d/%Y",
        "purchases_are_positive": False,
    },
    # No category column; spending and payments are in separate columns
    "citi_card": {
        "columns": {
            "date": "Date",
            "description": "Description",
            "debit": "Debit",
            "credit": "Credit",
        },
        "date_format": "%m/%d/%Y",
    },
    "capital_one_card": {
        "columns": {
            "date": "Transaction Date",
            "description": "Description",
            "category": "Category",
            "debit": "Debit",
            "credit": "Credit",
        },
        "date_format": "%Y-%m-%d",
    },
    "discover_card": {
        "columns": {
            "date": "Trans. Date",
            "description": "Description",
            "category": "Category",
            "amount": "Amount",
        },
        "date_format": "%m/%d/%Y",
        "purchases_are_positive": True,
    },
    # No category column in the basic download
    "amex_card": {
        "columns": {
            "date": "Date",
            "description": "Description",
            "amount": "Amount",
        },
        "date_format": "%m/%d/%Y",
        "purchases_are_positive": True,
    },
    # No category column
    "us_bank_card": {
        "columns": {
            "date": "Date",
            "description": "Name",
            "amount": "Amount",
        },
        "date_format": "%Y-%m-%d",
        "purchases_are_positive": False,
    },
}
