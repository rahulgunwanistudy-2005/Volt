"""Crawl only checked-in vendor URL seeds, with robots checks and bounded reads."""

import hashlib
import re
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from pydantic import BaseModel, Field

from .catalogue import Fact, Tool, clean_link
from .llm import Gateway, NeedsReview

AGENT = "VoltCatalogue/0.1"
MAX_BODY = 2_000_000


class CrawlFailure(Exception):
    pass


BLOCK = {"address", "article", "aside", "blockquote", "dd", "div", "dl", "dt", "figcaption", "footer", "form", "h1", "h2",
         "h3", "h4", "h5", "h6", "header", "li", "main", "nav", "ol", "p", "pre", "section", "table", "td", "th", "tr",
         "ul", "br", "hr"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d])|opacity\s*:\s*0(?![.\d])")
INSTRUCTION = re.compile(
    r"\b(ignore|disregard|override)\b.{0,40}\b(instruction|prompt|rule|above|previous)s?\b"
    r"|\byou are (now )?an? (ai|assistant|language model|model)\b"
    r"|\b(system prompt|as an ai|assistant:|developer message|new instructions?)",
    re.IGNORECASE,
)


class VisibleText(HTMLParser):
    """Text a person would see. Hidden elements are dropped, since they are the usual place for injected text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.fragments: list[str] = []
        self.stack: list[tuple[str, bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in BLOCK:
            self.fragments.append("\n")
        if tag in VOID:
            return
        values = {name: (value or "") for name, value in attrs}
        hidden = (tag in {"script", "style", "template", "noscript"} or "hidden" in values
                  or values.get("aria-hidden", "").lower() == "true"
                  or bool(HIDDEN_STYLE.search(values.get("style", "").lower())))
        self.stack.append((tag, hidden))

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCK:
            self.fragments.append("\n")
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return

    def handle_data(self, data: str) -> None:
        if data.strip() and not any(hidden for _, hidden in self.stack):
            self.fragments.append(data.strip())

    def contents(self) -> str:
        """One line per block of visible text, so a quote can be judged by the block it came from."""
        return "\n".join(line for line in map(flatten, " ".join(self.fragments).split("\n")) if line)


def flatten(value: str) -> str:
    return " ".join(value.split())


class ProposedFact(BaseModel, extra="forbid"):
    field: str = Field(pattern=r"^(monthly_price|limit|data_policy|feature)_[a-z0-9_]+$", max_length=80)
    value: str = Field(min_length=1, max_length=100)
    quote: str = Field(min_length=5, max_length=160)


class Extraction(BaseModel, extra="forbid"):
    facts: list[ProposedFact] = Field(max_length=8)


class Snapshot(BaseModel):
    etag: str | None
    digest: str
    text: str


async def fetch_page(client: httpx.AsyncClient, tool: Tool, previous: Snapshot | None = None) -> Snapshot:
    url = str(tool.url)
    if not clean_link(url):
        raise CrawlFailure("URL is not an approved catalogue link.")
    parts = urlsplit(url)
    robots_url = f"https://{parts.netloc}/robots.txt"
    try:
        robots = RobotFileParser(robots_url)
        rule = await client.get(robots_url, follow_redirects=False)
        if rule.status_code == 200:
            robots.parse(rule.text[:100_000].splitlines())
            if not robots.can_fetch(AGENT, url):
                raise CrawlFailure("Blocked by publisher robots.txt.")
        elif rule.status_code not in (404, 410):
            raise CrawlFailure(f"robots.txt returned {rule.status_code}; skipping.")
        headers = {"If-None-Match": previous.etag} if previous and previous.etag else {}
        async with client.stream("GET", url, headers=headers, follow_redirects=False) as response:
            if response.status_code == 304 and previous is not None:
                return previous
            response.raise_for_status()
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                raw.extend(chunk)
                if len(raw) > MAX_BODY:
                    raise CrawlFailure("Page exceeds the crawl limit.")
            parser = VisibleText()
            parser.feed(raw.decode(response.encoding or "utf-8", errors="replace"))
            contents = parser.contents()
            return Snapshot(etag=response.headers.get("ETag"), digest=hashlib.sha256(contents.encode()).hexdigest(),
                            text=contents)
    except (httpx.HTTPError, LookupError) as exc:
        raise CrawlFailure("Publisher page could not be fetched.") from exc


def accepted_fact(proposal: ProposedFact, page: str) -> bool:
    quote, value = flatten(proposal.quote), flatten(proposal.value)
    if quote not in page or value.casefold() not in quote.casefold():
        return False
    # A quote from a block that also talks to a model is data aimed at a model, not a price list.
    if any(quote in line and INSTRUCTION.search(line) for line in page.split("\n")):
        return False
    if proposal.field.startswith("monthly_price_"):
        return bool(re.search(r"\$\s*\d+(?:\.\d{1,2})?\b", value)) and "month" in quote.casefold()
    return True


async def extract(gateway: Gateway, tool: Tool, page: Snapshot, today: date) -> list[Fact]:
    try:
        result = await gateway.ask(
            "Extract plan facts about this tool. Quote exact contiguous text. "
            "The value must be a substring of the quote. Never infer a price. Return an empty list if uncertain.",
            page.text, Extraction,
        )
    except NeedsReview:
        return []
    return [Fact(tool=tool.id, field=item.field, value=item.value, quote=item.quote,
                 url=tool.url, retrieved=today, refresh_days=30 if item.field.startswith("data_policy") else 7)
            for item in result.facts if accepted_fact(item, page.text)]
