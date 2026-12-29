"""Extract and normalize links from HTML using BeautifulSoup."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin, urldefrag, urlparse

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class ExtractedLink:
    url: str
    text: str


def normalize_url(base_url: str, href: str) -> str | None:
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
        return None
    absolute = urljoin(base_url, href.strip())
    absolute, _fragment = urldefrag(absolute)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    return absolute


def extract_links(page_url: str, html: str) -> list[ExtractedLink]:
    soup = BeautifulSoup(html, "lxml")
    seen: set[str] = set()
    results: list[ExtractedLink] = []

    for anchor in soup.find_all("a", href=True):
        normalized = normalize_url(page_url, anchor["href"])
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        text = anchor.get_text(strip=True)[:512]
        results.append(ExtractedLink(url=normalized, text=text))

    return results


def extract_title(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    if soup.title and soup.title.string:
        return soup.title.string.strip()[:512]
    return ""