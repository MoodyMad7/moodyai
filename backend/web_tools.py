"""Free, key-less Online Mode tools (web search + safe webpage text fetcher).

Respects Strict Offline Mode and blocks private/loopback IPs (SSRF protection).
"""

from __future__ import annotations

import html
import ipaddress
import re
import socket
from typing import Any
from urllib.parse import quote, urlparse

import httpx

from .config import load_settings


def _ensure_online() -> None:
    settings = load_settings()
    if settings.get("strict_offline"):
        raise RuntimeError(
            "Strict Offline Mode is active — outbound web requests are blocked."
        )
    if not settings.get("web_search_enabled", True):
        raise RuntimeError(
            "Online web tools are disabled in Settings."
        )


def _assert_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http:// and https:// URLs are allowed.")
    host = parsed.hostname
    if not host:
        raise ValueError("URL is missing a hostname.")
    if host.lower() in ("localhost", "localhost.localdomain"):
        raise ValueError("Localhost URLs cannot be fetched for security reasons.")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve host '{host}'.") from exc
    for info in infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("Private or internal network addresses cannot be fetched.")


def _strip_html(raw_html: str) -> str:
    cleaned = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", raw_html)
    cleaned = re.sub(r"(?is)<br\s*/?>|</p>|</div>|</li>|</h[1-6]>", "\n", cleaned)
    cleaned = re.sub(r"(?is)<[^>]+>", " ", cleaned)
    cleaned = html.unescape(cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


async def web_search(query: str, max_results: int = 6) -> dict[str, Any]:
    """Query free, official public JSON endpoints (Wikipedia + DuckDuckGo Instant Answer)."""
    _ensure_online()
    q = query.strip()
    if not q:
        raise ValueError("Search query cannot be empty.")

    results: list[dict[str, str]] = []
    headers = {"User-Agent": "MoodyAI-LocalAssistant/1.0 (https://localhost)"}

    async with httpx.AsyncClient(timeout=12.0, headers=headers, follow_redirects=True) as client:
        # 1. DuckDuckGo Instant Answer API (free, no key, official JSON endpoint)
        try:
            ddg_resp = await client.get(
                "https://api.duckduckgo.com/",
                params={"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"},
            )
            if ddg_resp.status_code == 200:
                ddg = ddg_resp.json()
                if ddg.get("AbstractText") and ddg.get("AbstractURL"):
                    results.append({
                        "title": ddg.get("Heading") or q,
                        "url": ddg["AbstractURL"],
                        "snippet": str(ddg["AbstractText"])[:320],
                        "source": "DuckDuckGo",
                    })
                for topic in (ddg.get("RelatedTopics") or [])[:5]:
                    if isinstance(topic, dict) and topic.get("Text") and topic.get("FirstURL"):
                        results.append({
                            "title": str(topic["Text"]).split(" - ")[0][:80],
                            "url": topic["FirstURL"],
                            "snippet": str(topic["Text"])[:260],
                            "source": "DuckDuckGo",
                        })
        except Exception:
            pass

        # 2. Wikipedia OpenSearch / Search API (free, official, zero key)
        try:
            wiki_resp = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": q,
                    "srlimit": max(3, min(max_results, 8)),
                    "format": "json",
                    "utf8": "1",
                },
            )
            if wiki_resp.status_code == 200:
                hits = ((wiki_resp.json().get("query") or {}).get("search")) or []
                for hit in hits:
                    title = str(hit.get("title") or "")
                    snippet = _strip_html(str(hit.get("snippet") or ""))
                    if title:
                        results.append({
                            "title": title,
                            "url": f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                            "snippet": snippet[:280],
                            "source": "Wikipedia",
                        })
        except Exception:
            pass

    # Deduplicate by URL
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for item in results:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        unique.append(item)
        if len(unique) >= max_results:
            break

    return {"query": q, "results": unique}


async def fetch_webpage(url: str, max_chars: int = 8000) -> dict[str, Any]:
    """Fetch readable text from a public webpage (SSRF-protected)."""
    _ensure_online()
    target = url.strip()
    _assert_public_url(target)

    headers = {"User-Agent": "MoodyAI-LocalAssistant/1.0"}
    async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
        resp = await client.get(target)
        # Check final URL after redirects too
        _assert_public_url(str(resp.url))

    if resp.status_code >= 400:
        raise RuntimeError(f"Website returned HTTP {resp.status_code}.")

    content_type = (resp.headers.get("content-type") or "").lower()
    if "html" in content_type:
        text = _strip_html(resp.text)
    elif any(t in content_type for t in ("text/", "json", "xml")):
        text = resp.text.strip()
    else:
        raise RuntimeError(f"Unsupported content type: {content_type or 'binary'}")

    if len(text) > max_chars:
        text = text[:max_chars] + "\n…(truncated)"

    return {"url": str(resp.url), "content": text}
