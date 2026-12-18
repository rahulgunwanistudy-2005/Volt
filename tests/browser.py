"""Exercise the built interface against the live FastAPI service."""

import os
from datetime import UTC, datetime
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.getenv("QM_WEB_URL", "http://127.0.0.1:8027")
QA = Path("design/qa")


def sample(page: Page, suffix: str, dark: bool) -> None:
    page.goto(BASE, wait_until="networkidle")
    if dark:
        page.get_by_role("button", name="Use dark theme").click()
    expect(page.get_by_role("heading", name="Consolidate customer call notes")).to_be_visible()
    page.screenshot(path=QA / f"landing-{suffix}.png")
    page.get_by_role("button", name="Explore a sample business").click()
    expect(page.get_by_role("heading", name="Stack audit", exact=True)).to_be_visible()
    expect(page.get_by_text("$402.00", exact=True)).to_be_visible()
    expect(page.get_by_text("Overlap / Meeting notes")).to_be_visible()
    page.get_by_text("Overlap / Meeting notes").click()
    expect(page.locator("details[open]").get_by_text("Otter · row", exact=False)).to_be_visible()
    page.screenshot(path=QA / f"audit-{suffix}.png")
    page.get_by_role("button", name="Open decision ledger").click()
    expect(page.get_by_text("Your gut call")).to_be_visible()
    page.get_by_role("button", name="Keep", exact=True).click()
    expect(page.get_by_text("Break-even at 3 per month.")).to_be_visible()
    expect(page.locator(".card .standout")).to_contain_text("Keep")
    slider = page.get_by_role("slider", name="Tasks / month", exact=False)
    slider.focus()
    slider.press("ArrowRight")
    slider.press("ArrowRight")
    expect(page.locator(".card .standout")).to_contain_text("Better")
    expect(page.locator(".card .standout")).to_contain_text("$55.00")
    page.screenshot(path=QA / f"decision-{suffix}.png", full_page=True)
    page.get_by_label("Founder action").select_option("Reject")
    page.get_by_label("Reason").select_option("Quality")
    page.get_by_role("button", name="Record decision").click()
    expect(page.get_by_text("Muted by your decision")).to_be_visible()
    page.get_by_role("button", name="Advance a week").click()
    expect(page.get_by_role("complementary", name="Monday brief").get_by_text("New Canva pitch workflow", exact=True)).to_be_visible()
    page.get_by_role("button", name="Market", exact=True).click()
    expect(page.get_by_text("Fictional launch.", exact=False)).to_be_visible()
    page.get_by_role("navigation").get_by_role("button", name="Trust", exact=True).click()
    page.get_by_role("button", name="Delete everything").click()
    page.get_by_role("button", name="Delete workspace data").click()
    expect(page.get_by_role("heading", name="Which AI tools are worth keeping?")).to_be_visible()


def upload(page: Page) -> None:
    page.goto(BASE, wait_until="networkidle")
    page.get_by_role("button", name="Audit my stack in 5 minutes").click()
    file = page.get_by_label("Statement CSV")
    today = datetime.now(UTC).date()
    file.set_input_files({"name": "statement.csv", "mimeType": "text/csv",
                          "buffer": f"Date,Description,Amount\n{today},OTTER AI,24\n".encode()})
    page.get_by_role("button", name="Run stack audit").click()
    expect(page.locator(".metrics").get_by_text("$24.00", exact=True)).to_be_visible()
    page.get_by_role("button", name="Confirm merchant mappings").click()
    page.get_by_role("button", name="Confirm", exact=True).click()
    expect(page.get_by_text("confirmed", exact=True)).to_be_visible()
    page.get_by_role("button", name="Build my workflow map").click()
    page.get_by_label("Workflow step", exact=True).fill("Write customer notes")
    page.get_by_label("Owner role").fill("Founder")
    methods = page.get_by_label("Work method")
    methods.nth(0).fill("Use Otter")
    methods.nth(1).fill("Take notes by hand")
    page.get_by_role("button", name="Confirm workflow step").click()
    expect(page.get_by_role("heading", name="Write customer notes")).to_be_visible()


def main() -> None:
    with sync_playwright() as runner:
        browser = runner.chromium.launch(headless=True, args=["--no-sandbox"])
        for width, height in [(1440, 1050), (390, 844)]:
            for dark in (False, True):
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                errors: list[str] = []
                page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                sample(page, f'{width}-{"dark" if dark else "light"}', dark)
                assert not errors, errors
                page.close()
        upload(browser.new_page())
        browser.close()
    print("4 responsive sample flows and 1 uploaded statement flow passed.")


if __name__ == "__main__":
    main()
