"""Record the README demo: stack audit, then a decision flipping at break-even. Fictional Lumen data only."""

import io
import os
import re

from PIL import Image
from playwright.sync_api import Page, sync_playwright

BASE = os.getenv("QM_WEB_URL", "http://127.0.0.1:8027")
frames: list[tuple[Image.Image, int]] = []


def shot(page: Page, ms: int) -> None:
    image = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
    frames.append((image.resize((960, int(image.height * 960 / image.width))), ms))


def main() -> None:
    with sync_playwright() as runner:
        channel = os.getenv("QM_BROWSER_CHANNEL")
        browser = runner.chromium.launch(**({"channel": channel} if channel else {}))
        page = browser.new_page(viewport={"width": 1280, "height": 800}, color_scheme="light")
        page.goto(BASE + "/", wait_until="networkidle")
        shot(page, 2200)
        page.mouse.wheel(0, 640)
        page.wait_for_timeout(400)
        slider = page.get_by_role("slider", name="Decks a month")
        for _ in range(4):
            shot(page, 700)
            slider.press("ArrowRight")
            page.wait_for_timeout(350)
        shot(page, 1800)
        page.mouse.wheel(0, -2000)
        page.get_by_role("button", name="Explore a sample business").click()
        page.get_by_role("heading", name="Stack audit", exact=True).wait_for()
        shot(page, 2200)
        page.locator("summary", has_text="Meeting notes").click()
        page.mouse.wheel(0, 380)
        page.wait_for_timeout(300)
        shot(page, 2200)
        page.get_by_role("link", name="Open today’s decisions").click()
        page.get_by_role("button", name=re.compile("Prepare the investor deck")).click()
        page.get_by_role("heading", name="Your gut call first").wait_for()
        shot(page, 1800)
        page.get_by_role("button", name=re.compile(r"^Keep Carry on")).click()
        page.locator(".verdict").wait_for()
        page.get_by_role("heading", name="Watch it change").scroll_into_view_if_needed()
        page.mouse.wheel(0, -260)
        page.wait_for_timeout(300)
        days = page.get_by_role("slider", name=re.compile("Tasks a month"))
        for _ in range(4):
            shot(page, 800)
            days.press("ArrowRight")
            page.wait_for_timeout(350)
        shot(page, 2600)
        browser.close()
    first, *rest = [image.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for image, _ in frames]
    first.save("design/qa/demo.gif", save_all=True, append_images=rest, duration=[ms for _, ms in frames],
               loop=0, optimize=True)
    print(f"{len(frames)} frames, {sum(ms for _, ms in frames) / 1000:.1f} s")


if __name__ == "__main__":
    main()
