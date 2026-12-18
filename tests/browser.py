"""Exercise the built interface against the live FastAPI service."""

import os
import re
from datetime import UTC, datetime
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.getenv("QM_WEB_URL", "http://127.0.0.1:8027")
QA = Path("design/qa")


def sample(page: Page, suffix: str, dark: bool) -> None:
    page.goto(BASE + "/", wait_until="networkidle")
    if dark:
        page.get_by_role("button", name="Use dark theme").click()
    expect(page.get_by_role("heading", name="Pay for the AI tools that pay you back.")).to_be_visible()
    expect(page.get_by_text("Recommended: Keep")).to_be_visible()
    page.screenshot(path=QA / f"landing-{suffix}.png")

    page.get_by_role("button", name="Explore a sample business").click()
    expect(page.get_by_role("heading", name="Stack audit", exact=True)).to_be_visible()
    expect(page.get_by_text("$402.00", exact=True)).to_be_visible()
    expect(page.get_by_label("Statement summary").get_by_text("$100.00", exact=True)).to_be_visible()
    page.locator("summary", has_text="Meeting notes").click()
    expect(page.locator("details[open]").get_by_role("cell", name="Otter", exact=True)).to_be_visible()
    page.screenshot(path=QA / f"audit-{suffix}.png")

    page.get_by_role("link", name="Open today’s decisions").click()
    expect(page.get_by_role("heading", name="Needs you this week")).to_be_visible()
    page.get_by_role("button", name=re.compile("Prepare the investor deck")).click()
    expect(page.get_by_role("heading", name="Your gut call first")).to_be_visible()
    page.get_by_role("button", name=re.compile(r"^Keep Carry on")).click()
    expect(page.get_by_text("Better becomes worth it from 3 tasks a month.")).to_be_visible()
    verdict = page.locator(".verdict")
    expect(verdict).to_contain_text("Recommended: Keep")
    slider = page.get_by_role("slider", name=re.compile("Tasks a month"))
    slider.focus()
    slider.press("ArrowRight")
    slider.press("ArrowRight")
    expect(verdict).to_contain_text("Recommended: Better")
    expect(verdict).to_contain_text("$55.00")
    page.screenshot(path=QA / f"decision-{suffix}.png", full_page=True)

    page.get_by_role("button", name="Reset to your numbers").click()
    expect(verdict).to_contain_text("Recommended: Keep")
    page.get_by_role("radio", name="Reject").check()
    page.get_by_label("Reason").select_option("Quality")
    page.get_by_role("button", name="Record decision").click()
    expect(page.get_by_role("navigation", name="Decisions").get_by_text("Muted by your decision")).to_be_visible()
    page.get_by_role("button", name="Advance a week").click()
    expect(page.get_by_text("New Canva pitch workflow", exact=True).first).to_be_visible()

    page.get_by_role("link", name="Market", exact=True).click()
    expect(page.get_by_text("Fictional launch.", exact=False)).to_be_visible()
    page.get_by_role("link", name="Trust", exact=True).click()
    expect(page.get_by_role("img", name=re.compile("Reliability diagram"))).to_be_visible()
    page.screenshot(path=QA / f"trust-{suffix}.png", full_page=True)
    page.get_by_role("button", name="Delete everything").click()
    page.get_by_role("button", name="Delete workspace data").click()
    expect(page.get_by_role("heading", name="Pay for the AI tools that pay you back.")).to_be_visible()


def upload(page: Page) -> None:
    page.goto(BASE + "/", wait_until="networkidle")
    page.get_by_role("link", name="Audit my stack in 5 minutes").click()
    today = datetime.now(UTC).date()
    page.get_by_label("Statement CSV").set_input_files({
        "name": "statement.csv", "mimeType": "text/csv",
        "buffer": f"Date,Description,Amount\n{today},OTTER AI,24\n".encode()})
    page.get_by_role("button", name="Run stack audit").click()
    expect(page.get_by_label("Statement summary").get_by_text("$24.00", exact=True)).to_be_visible()
    page.get_by_role("link", name="Confirm merchant mappings").click()
    page.get_by_role("button", name="Confirm", exact=True).click()
    expect(page.get_by_text("Confirmed by you.", exact=False)).to_be_visible()
    page.get_by_role("link", name="Continue to the workflow map").click()
    page.get_by_label("Workflow step", exact=True).fill("Write customer notes")
    page.get_by_label("Owner role").fill("Founder")
    methods = page.get_by_label("Work method")
    methods.nth(0).fill("Use Otter")
    methods.nth(1).fill("Take notes by hand")
    page.get_by_role("button", name="Confirm workflow step").click()
    expect(page.get_by_role("heading", name="Write customer notes")).to_be_visible()


def replay(page: Page) -> None:
    import sys
    sys.path.insert(0, "packages/engine")
    from datetime import timedelta

    from qm.sample import START, statement
    cutoff = START - timedelta(days=100)
    rows = [line for line in statement(START) if not (line.descriptor == "OTTER AI" and line.date > cutoff)]
    csv = "Date,Description,Amount\n" + "\n".join(f"{r.date},{r.descriptor},{r.amount}" for r in rows)
    page.goto(BASE + "/replay/", wait_until="networkidle")
    page.get_by_label("Statement CSV").set_input_files({"name": "lumen.csv", "mimeType": "text/csv", "buffer": csv.encode()})
    page.get_by_label("Replay from").fill(cutoff.isoformat())
    page.get_by_role("button", name="Run the replay").click()
    score = page.get_by_label("Replay score")
    expect(score).to_contain_text("Hits1")
    page.get_by_label("What happened to Otter").select_option("unrelated")
    page.get_by_role("button", name="Confirm outcomes and rescore").click()
    expect(score).to_contain_text("Hits0")
    expect(page.get_by_text("All outcomes confirmed by you.")).to_be_visible()


def shop(page: Page) -> None:
    page.goto(BASE + "/", wait_until="networkidle")
    page.get_by_role("button", name="See a clothing shop going online").click()
    expect(page.get_by_text("Mira's Cloth House, a fictional business")).to_be_visible()
    expect(page.get_by_text("$94.00", exact=True)).to_be_visible()
    page.get_by_role("link", name="Open today’s decisions").click()
    page.get_by_role("button", name=re.compile("Reply to customer messages")).click()
    page.get_by_role("button", name=re.compile(r"^Keep Carry on")).click()
    expect(page.locator(".verdict")).to_contain_text("Recommended: Keep")
    expect(page.get_by_text("Below the selected quality bar.").first).to_be_visible()


def main() -> None:
    with sync_playwright() as runner:
        channel = os.getenv("QM_BROWSER_CHANNEL")  # e.g. "chrome" to reuse a local install
        browser = runner.chromium.launch(headless=True, args=["--no-sandbox"], **({"channel": channel} if channel else {}))
        for width, height in [(1440, 1000), (390, 844)]:
            for dark in (False, True):
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                errors: list[str] = []
                page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                sample(page, f'{width}-{"dark" if dark else "light"}', dark)
                assert not errors, errors
                page.close()
        upload(browser.new_page())
        replay(browser.new_page())
        shop(browser.new_page())
        browser.close()
    print("4 responsive sample flows, 1 upload, 1 replay and 1 clothing-shop flow passed.")


if __name__ == "__main__":
    main()
