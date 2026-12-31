"""End-to-end tests: a real browser uses the whole app like a person would.

PostgreSQL has to be running: docker compose up -d --wait
Run them with: pytest e2e
Watch them happen with: pytest e2e --headed --slowmo 800
"""

from pathlib import Path

from playwright.sync_api import expect

SAMPLE = Path(__file__).parent.parent / "sample.csv"

# "page" is a browser tab. Playwright opens a new one for each test.
# "expect" keeps checking for 5 seconds, because the page needs time to load.


def upload(page, file, label="Chase"):
    """Fill in the Add CSV form and send it."""
    page.get_by_text("Add CSV").click()
    page.get_by_label("CSV file").set_input_files(file)
    page.get_by_label("Label").fill(label)
    page.get_by_role("button", name="Upload").click()


def test_uploaded_purchases_show_on_the_page(page):
    page.goto("/")
    upload(page, SAMPLE)

    # The page jumps to the month in the file and shows its total
    expect(page.get_by_role("heading", name="December 2026")).to_be_visible()
    expect(page.locator(".total")).to_have_text("$185.00 spent")

    # Click a category to see its purchases
    groceries = page.locator("details", has_text="Groceries")
    groceries.locator("summary").click()
    expect(groceries.locator("summary")).to_contain_text("$80.00")
    expect(groceries.get_by_role("listitem")).to_contain_text(["$42.50", "$37.50"])

    # Click a day to see its purchases
    page.get_by_role("button", name="Dec 6, $12.75 spent").click()
    expect(page.locator(".day-details")).to_contain_text("Taco Place")


def test_same_file_again_does_not_double_the_total(page):
    page.goto("/")
    upload(page, SAMPLE)
    expect(page.get_by_role("status")).to_contain_text("Added 8 new.")

    page.reload()  # only what the database saved is left
    upload(page, SAMPLE)

    expect(page.get_by_role("status")).to_contain_text("Added 0 new. Skipped 8")
    expect(page.locator(".total")).to_have_text("$185.00 spent")


def test_unclear_file_asks_before_saving(page, tmp_path):
    # One amount is positive and one is negative, so which one is the purchase?
    unclear = tmp_path / "unclear.csv"
    unclear.write_text(
        "Date,Description,Amount\n"
        "2026-12-01,Campus Coffee,5.25\n"
        "2026-12-02,Made-up Store,-20.00\n"
    )

    page.goto("/")
    upload(page, unclear)
    expect(page.get_by_role("status")).to_contain_text("Did you spend this")
    page.get_by_role("button", name="I spent it").click()

    expect(page.locator(".total")).to_have_text("$5.25 spent")
    expect(page.locator("details", has_text="Refunds")).to_contain_text("+$20.00")
