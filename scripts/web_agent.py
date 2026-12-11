#!/usr/bin/env python3
"""Standard-library client for Mushroom Forecast public web pages and indexes.

Supports:
  - Fetching llms.txt site overview
  - Searching sitemap.xml for country/state/city forecast URLs
  - Fetching and extracting structured forecast summaries (title, meta description,
    JSON-LD Dataset/WebPage blocks, and readable text) from public forecast pages.

Requires Python 3 standard library only.
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_WEB_BASE = "https://mushroom-forecast.com"
DEFAULT_TIMEOUT = 20
USER_AGENT = "mushroom-forecast-skill/1.0 (+https://github.com/askie/mushroom-forecast)"


class WebAgentError(Exception):
    """Raised when a web request or validation fails."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def normalize_base_url(raw: str) -> str:
    value = (raw or "").strip().rstrip("/")
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise WebAgentError(f"Invalid base URL: {raw!r}. Must be http(s)://host")
    if parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise WebAgentError("Base URL must not contain credentials, query, or fragment")
    return value


def resolve_base_url(market: str, base_url: str | None) -> str:
    if base_url:
        return normalize_base_url(base_url)
    env_url = os.environ.get("MUSHROOM_WEB_BASE_URL", "").strip()
    if env_url:
        return normalize_base_url(env_url)
    return DEFAULT_WEB_BASE


def normalize_market_path(market: str, path: str) -> str:
    cleaned = (path or "/").strip()
    if cleaned.startswith("http://") or cleaned.startswith("https://"):
        return cleaned
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
    if market.lower() == "cn" and not cleaned.startswith("/cn/") and cleaned != "/cn":
        if cleaned == "/":
            return "/cn/"
        return "/cn" + cleaned
    return cleaned


def build_page_url(base_url: str, path: str) -> str:
    cleaned = (path or "/").strip()
    if cleaned.startswith("http://") or cleaned.startswith("https://"):
        parsed = urllib.parse.urlsplit(cleaned)
        if not parsed.hostname:
            raise WebAgentError(f"Invalid URL: {path!r}")
        return cleaned
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
    return base_url + cleaned


def fetch_text(url: str, timeout: int = DEFAULT_TIMEOUT) -> tuple[int, str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xml,text/plain;q=0.9,*/*;q=0.8",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            text = raw.decode("utf-8", errors="replace")
            return status, content_type, text
    except urllib.error.HTTPError as exc:
        raise WebAgentError(f"HTTP {exc.code} fetching {url}", status=exc.code) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise WebAgentError(f"Network error fetching {url}: {exc}") from exc


class ForecastHTMLParser(HTMLParser):
    """Lightweight HTML extractor for title, meta description, JSON-LD, and headings/text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self.canonical = ""
        self.json_ld: list[object] = []
        self.headings: list[str] = []
        self._text_parts: list[str] = []
        self._in_title = False
        self._in_json_ld = False
        self._json_ld_buf: list[str] = []
        self._in_heading = False
        self._heading_buf: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            if t == "script" and attr_map.get("type", "").lower() == "application/ld+json":
                self._in_json_ld = True
                self._json_ld_buf = []
            else:
                self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
        elif t == "meta" and attr_map.get("name", "").lower() == "description":
            if attr_map.get("content"):
                self.description = attr_map["content"].strip()
        elif t == "link" and attr_map.get("rel", "").lower() == "canonical":
            if attr_map.get("href"):
                self.canonical = attr_map["href"].strip()
        elif t in ("h1", "h2", "h3"):
            self._in_heading = True
            self._heading_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script" and self._in_json_ld:
            self._in_json_ld = False
            raw = "".join(self._json_ld_buf).strip()
            if raw:
                try:
                    self.json_ld.append(json.loads(raw))
                except json.JSONDecodeError:
                    pass
            return
        if t in ("script", "style", "noscript", "svg") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "title":
            self._in_title = False
        elif t in ("h1", "h2", "h3") and self._in_heading:
            self._in_heading = False
            heading = re.sub(r"\s+", " ", "".join(self._heading_buf)).strip()
            if heading:
                self.headings.append(heading)

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._json_ld_buf.append(data)
            return
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title += data
            return
        if self._in_heading:
            self._heading_buf.append(data)
        cleaned = re.sub(r"\s+", " ", data).strip()
        if cleaned:
            self._text_parts.append(cleaned)

    def summary_text(self, max_chars: int = 2000) -> str:
        joined = "\n".join(self._text_parts)
        if len(joined) <= max_chars:
            return joined
        return joined[:max_chars].rstrip() + "..."


def parse_forecast_html(url: str, html_text: str, max_chars: int = 2000) -> dict[str, object]:
    parser = ForecastHTMLParser()
    parser.feed(html_text)
    return {
        "url": url,
        "canonical": parser.canonical or url,
        "title": re.sub(r"\s+", " ", parser.title).strip(),
        "description": parser.description,
        "headings": parser.headings[:20],
        "jsonLd": parser.json_ld,
        "excerpt": parser.summary_text(max_chars=max_chars),
    }


def parse_sitemap_urls(xml_text: str, query: str = "", limit: int = 50) -> list[str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise WebAgentError(f"Invalid sitemap XML: {exc}") from exc

    needle = query.strip().lower()
    urls: list[str] = []
    for elem in root.iter():
        if elem.tag.endswith("loc") and elem.text:
            loc = elem.text.strip()
            if not needle or needle in loc.lower():
                urls.append(loc)
                if len(urls) >= limit:
                    break
    return urls


def cmd_llms(base_url: str, timeout: int) -> dict[str, object]:
    url = build_page_url(base_url, "/llms.txt")
    status, _, text = fetch_text(url, timeout=timeout)
    return {"ok": True, "status": status, "url": url, "content": text}


def cmd_sitemap(base_url: str, path: str, query: str, limit: int, timeout: int) -> dict[str, object]:
    url = build_page_url(base_url, path)
    status, _, xml_text = fetch_text(url, timeout=timeout)
    urls = parse_sitemap_urls(xml_text, query=query, limit=limit)
    return {"ok": True, "status": status, "url": url, "count": len(urls), "urls": urls}


def cmd_page(base_url: str, path: str, max_chars: int, timeout: int) -> dict[str, object]:
    url = build_page_url(base_url, path)
    status, content_type, text = fetch_text(url, timeout=timeout)
    parsed = parse_forecast_html(url, text, max_chars=max_chars)
    parsed["ok"] = True
    parsed["status"] = status
    parsed["contentType"] = content_type
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Query Mushroom Forecast public web pages, llms.txt, and sitemaps."
    )
    parser.add_argument(
        "--market",
        choices=("global", "cn"),
        default="global",
        help="Target site: global (mushroom-forecast.com) or cn (mogu.dhf.pub).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Override base URL (or set MUSHROOM_WEB_BASE_URL).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("llms", help="Fetch /llms.txt site overview.")

    p_sitemap = sub.add_parser("sitemap", help="Search sitemap.xml for forecast page URLs.")
    p_sitemap.add_argument(
        "--path",
        default="/sitemap.xml",
        help="Sitemap path (e.g. /sitemap.xml or /eu/sitemap.xml).",
    )
    p_sitemap.add_argument(
        "--query",
        default="",
        help="Case-insensitive substring filter for URLs (e.g. oregon, portland, yunnan).",
    )
    p_sitemap.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Maximum URLs to return (default: 30).",
    )

    p_page = sub.add_parser("page", help="Fetch and extract structured data from a forecast page.")
    p_page.add_argument(
        "path",
        help="Page path or full URL (e.g. /us/oregon/portland/ or /eu/de/bayern/).",
    )
    p_page.add_argument(
        "--max-chars",
        type=int,
        default=2000,
        help="Maximum excerpt characters to return (default: 2000).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        base_url = resolve_base_url(args.market, args.base_url)
        if args.command == "llms":
            result = cmd_llms(base_url, timeout=args.timeout)
        elif args.command == "sitemap":
            sitemap_path = args.path
            if args.market == "cn" and sitemap_path == "/sitemap.xml":
                sitemap_path = "/cn/sitemap.xml"
            result = cmd_sitemap(
                base_url,
                path=sitemap_path,
                query=args.query,
                limit=max(1, min(args.limit, 200)),
                timeout=args.timeout,
            )
        elif args.command == "page":
            page_path = normalize_market_path(args.market, args.path)
            result = cmd_page(
                base_url,
                path=page_path,
                max_chars=max(200, min(args.max_chars, 20000)),
                timeout=args.timeout,
            )
        else:
            raise WebAgentError(f"Unknown command: {args.command}")
    except WebAgentError as exc:
        payload = {"ok": False, "error": str(exc)}
        if exc.status is not None:
            payload["status"] = exc.status
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
