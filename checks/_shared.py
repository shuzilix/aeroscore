"""Internal utilities shared across check modules and fetcher.py."""
from __future__ import annotations

import httpx
from urllib.parse import urlparse
from bs4 import BeautifulSoup

_SPA_MARKER_IDS = ("__next", "___gatsby", "__nuxt", "root")


def _find_spa_marker(soup: BeautifulSoup) -> str | None:
    for mid in _SPA_MARKER_IDS:
        if soup.find(id=mid):
            return mid
    return None


def _find_spa_marker_in_html(html: str) -> str | None:
    return _find_spa_marker(BeautifulSoup(html, "html.parser"))


def _has_text_content(resp: httpx.Response) -> bool:
    if not resp.content:
        return False
    ct = resp.headers.get("content-type", "")
    if ct.startswith("text/html"):
        return False
    if ct and not ct.startswith("text/"):
        return False
    head = resp.content[:128].lstrip().lower()
    if head.startswith(b"<!doctype") or head.startswith(b"<html"):
        return False
    return b"\x00" not in resp.content[:1024]


def _llms_txt_candidates(site: str) -> list[str]:
    parsed = urlparse(f"https://{site}")
    origin = f"{parsed.scheme}://{parsed.netloc}"
    base_url = f"https://{site}"
    seen: dict[str, None] = {}
    for url in (
        f"{base_url}/llms.txt",
        f"{origin}/llms.txt",
        f"{origin}/docs/llms.txt",
    ):
        seen[url] = None
    return list(seen)


async def _probe_llms_txt(client: httpx.AsyncClient, url: str) -> dict:
    try:
        resp = await client.get(url)
        cross_host = resp.url.host != httpx.URL(url).host
        return {
            "url": url,
            "http_status": resp.status_code,
            "cross_host": cross_host,
            "ok": resp.status_code == 200 and _has_text_content(resp),
            "error": None,
        }
    except httpx.TimeoutException:
        return {"url": url, "http_status": None, "cross_host": False, "ok": False, "error": "timeout"}
    except httpx.RequestError as exc:
        return {"url": url, "http_status": None, "cross_host": False, "ok": False, "error": type(exc).__name__}


def _probe_label(p: dict) -> str:
    if p["error"]:
        return p["error"]
    label = str(p["http_status"])
    if p["cross_host"]:
        label += " (cross-host redirect)"
    return label
