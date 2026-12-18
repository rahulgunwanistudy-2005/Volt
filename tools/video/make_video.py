"""Make video/volt-explainer.mp4: Volt-styled slides, one live take timed to the narration, Ava's voice
and burned-in captions, plus video/captions.srt. The words are in script.json.

Needs macOS with the "Ava (Premium)" voice, Google Chrome, ffmpeg, and the app at QM_WEB_URL
(default: a local build on port 8027).

    PYTHONPATH=packages/engine uv run python tools/video/make_video.py
"""

import html
import json
import os
import re
import subprocess
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = os.getenv("QM_WEB_URL", "http://127.0.0.1:8027")
OUT = Path("video/build")
SCRIPT = json.loads(Path(__file__).with_name("script.json").read_text())
VOICE, RATE, GAP = "Ava (Premium)", "190", 0.2


def run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def duration(path: Path) -> float:
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)))


def slide_html(title: str, sub: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@import url('https://fonts.googleapis.com/css2?family=Scheherazade+New&family=Hanken+Grotesk:wght@400;500&display=swap');
body{{margin:0;width:1440px;height:900px;background:#fefefe;color:#16170b;font-family:'Hanken Grotesk',sans-serif;
background-image:repeating-linear-gradient(90deg,transparent 0 179px,#ecede9 179px 180px);display:grid;align-content:center}}
.box{{margin:0 120px;padding:64px 72px;background:#fefefe;border-left:6px solid #1b4037}}
.mark{{font:500 30px 'Scheherazade New',serif;display:flex;gap:12px;align-items:center;margin-bottom:40px}}
.dot{{width:14px;height:14px;border-radius:50%;background:#effd00;border:2px solid #16170b}}
h1{{font:400 84px/1.08 'Scheherazade New',serif;margin:0 0 28px;letter-spacing:-.01em;max-width:1050px}}
p{{font-size:34px;line-height:1.45;color:#5f6367;margin:0;max-width:1060px}}</style></head><body><div class="box">
<div class="mark"><span class="dot"></span>Volt</div><h1>{html.escape(title)}</h1><p>{html.escape(sub)}</p></div></body></html>"""


def act(page: Page, name: str) -> None:
    """The live action for each segment. Waiting for narration happens outside."""
    if name == "band":
        page.goto(BASE + "/", wait_until="networkidle")
        page.mouse.wheel(0, 640)
        page.wait_for_timeout(1800)
        slider = page.get_by_role("slider", name="Decks a month")
        for _ in range(2):
            slider.press("ArrowRight")
            page.wait_for_timeout(1500)
    elif name == "audit":
        page.goto(BASE + "/", wait_until="networkidle")
        page.get_by_role("button", name="See a clothing shop going online").click()
        page.get_by_role("heading", name="Stack audit", exact=True).wait_for()
        page.wait_for_timeout(3500)
        page.locator("summary", has_text="Images and design").click()
        page.mouse.wheel(0, 380)
    elif name == "today":
        page.goto(BASE + "/today/", wait_until="networkidle")
    elif name == "gut":
        page.goto(BASE + "/today/?card=messages", wait_until="networkidle")
        page.get_by_role("heading", name="Your gut call first").scroll_into_view_if_needed()
        page.wait_for_timeout(4000)
        page.get_by_role("button", name=re.compile(r"^Keep Carry on")).click()
    elif name == "byhand":
        page.locator(".verdict").scroll_into_view_if_needed()
        page.mouse.wheel(0, -140)
        page.wait_for_timeout(4500)
        page.get_by_role("heading", name="All five options").scroll_into_view_if_needed()
    elif name == "cheaper":
        page.goto(BASE + "/today/?card=descriptions", wait_until="networkidle")
        page.get_by_role("button", name=re.compile(r"^Keep Carry on")).click()
        page.locator(".verdict").scroll_into_view_if_needed()
        page.mouse.wheel(0, -140)
        page.wait_for_timeout(3500)
        page.get_by_role("heading", name=re.compile("The best case for")).scroll_into_view_if_needed()
    elif name == "decide":
        page.get_by_role("heading", name="Your decision").scroll_into_view_if_needed()
        page.wait_for_timeout(1200)
        page.get_by_role("radio", name="Reject").check()
        page.get_by_label("Reason").select_option("Quality")
        page.wait_for_timeout(1500)
        page.get_by_role("button", name="Record decision").click()
    elif name == "travel":
        page.mouse.wheel(0, -5000)
        page.wait_for_timeout(800)
        page.get_by_role("button", name="Advance a week").click()
        page.wait_for_timeout(1500)
        page.goto(BASE + "/market/", wait_until="networkidle")
    elif name == "trust":
        page.goto(BASE + "/trust/", wait_until="networkidle")
        page.get_by_role("img", name=re.compile("Reliability diagram")).scroll_into_view_if_needed()
    elif name == "replay":
        page.goto(BASE + "/replay/", wait_until="networkidle")


def main() -> None:
    for folder in ("voice", "slides", "segments"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    for seg in SCRIPT:
        seg["voice"] = OUT / "voice" / f"{seg['id']}.aiff"
        run("say", "-v", VOICE, "-r", RATE, "-o", str(seg["voice"]), seg["say"])
        seg["length"] = duration(seg["voice"]) + GAP
    with sync_playwright() as runner:
        browser = runner.chromium.launch(channel="chrome")
        shot = browser.new_page(viewport={"width": 1440, "height": 900})
        for seg in SCRIPT:
            if "slide" in seg:
                shot.set_content(slide_html(*seg["slide"]), wait_until="networkidle")
                shot.screenshot(path=str(OUT / "slides" / f"{seg['id']}.png"))
        context = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light",
                                      record_video_dir=str(OUT / "take"), record_video_size={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(BASE + "/", wait_until="networkidle")
        began = time.monotonic()
        for seg in SCRIPT:
            if "live" not in seg:
                continue
            seg["at"] = time.monotonic() - began
            act(page, seg["live"])
            remaining = seg["length"] - (time.monotonic() - began - seg["at"])
            if remaining > 0:
                page.wait_for_timeout(int(remaining * 1000))
            seg["length"] = time.monotonic() - began - seg["at"]
        context.close()
        browser.close()
    take = next((OUT / "take").glob("*.webm"))
    lead = duration(take) - (time.monotonic() - began)  # page load before the clock started
    x264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30"]
    parts, srt, clock = [], [], 0.0
    for index, seg in enumerate(SCRIPT):
        picture = OUT / "segments" / f"{index:02}-{seg['id']}.mp4"
        if "slide" in seg:
            run("ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{seg['length']:.3f}", "-i",
                str(OUT / "slides" / f"{seg['id']}.png"), "-i", str(seg["voice"]), "-af", "apad",
                "-t", f"{seg['length']:.3f}", *x264, "-c:a", "aac", str(picture))
        else:
            run("ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, seg['at'] + lead):.3f}", "-t", f"{seg['length']:.3f}",
                "-i", str(take), "-i", str(seg["voice"]), "-map", "0:v", "-map", "1:a", "-af", "apad",
                "-t", f"{seg['length']:.3f}", *x264, "-c:a", "aac", str(picture))
        parts.append(picture)
        stamp = lambda t: f"{int(t // 3600):02}:{int(t % 3600 // 60):02}:{int(t % 60):02},{int(t % 1 * 1000):03}"  # noqa: E731
        srt.append(f"{index + 1}\n{stamp(clock)} --> {stamp(clock + seg['length'] - 0.1)}\n{seg['say']}\n")
        clock += seg["length"]
    (OUT / "list.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"), "-c", "copy",
        str(OUT / "joined.mp4"))
    Path("video/captions.srt").write_text("\n".join(srt))
    style = "FontName=Helvetica,FontSize=15,PrimaryColour=&HFFFFFF&,BackColour=&HC8000000&,BorderStyle=4,Outline=0,MarginV=28"
    run("ffmpeg", "-v", "error", "-y", "-i", str(OUT / "joined.mp4"), "-vf",
        f"subtitles=video/captions.srt:force_style='{style}'", *x264, "-c:a", "copy", "-movflags", "+faststart",
        "video/volt-explainer.mp4")
    print(f"video/volt-explainer.mp4, {duration(Path('video/volt-explainer.mp4')):.1f} s")


if __name__ == "__main__":
    main()
