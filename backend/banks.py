"""The names banks use for each column in their CSV files.

parser.py looks for these names, so it never needs to know which bank a file is
from. If a bank uses a name we don't have, add it here.

Names are lowercase with no symbols: "Trans. Date" is "trans date". The first
name in a list that matches wins, so the best one goes first.
"""

COLUMN_NAMES = {
    # The day you bought something, or the day the bank posted it if that's all we get
    "date": ["transaction date", "trans date", "purchase date", "date"],
    "description": ["description", "payee", "merchant", "details", "name", "memo"],
    "category": ["category"],
    # Most banks have one amount column
    "amount": ["amount"],
    # Some split it into money out and money in
    "debit": ["debit", "withdrawal", "withdrawals", "money out"],
    "credit": ["credit", "deposit", "deposits", "money in"],
    # Some say the direction in words: "Debit" or "Credit"
    "type": ["transaction type", "type", "credit debit", "debit credit"],
}

# A column with one of these words is never one of the columns above. For example,
# "Member Name" isn't the name of a store.
IGNORED_WORDS = {"balance", "bal", "member", "account", "number"}

# How banks write dates. %y is a short year, like 26.
DATE_FORMATS = [
    "%m/%d/%Y",  # 12/01/2026
    "%m/%d/%y",  # 12/01/26
    "%Y-%m-%d",  # 2026-12-01
    "%Y/%m/%d",  # 2026/12/01
    "%m-%d-%Y",  # 12-01-2026
    "%b %d, %Y",  # Dec 1, 2026
    "%d %b %Y",  # 1 Dec 2026
]
