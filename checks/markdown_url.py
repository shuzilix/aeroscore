from __future__ import annotations

import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from models import CheckResult, FetchCache
from ._shared import _has_text_content

MAX_SCORE = 10.0
_PROBE_COUNT = 3
_ASSET_EXTS = {".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
               ".woff", ".woff2", ".ttf", ".eot", ".pdf", ".zip", ".tar", ".gz",
               ".mp4", ".mp3", ".xml"}


def _sample_page_links(resp: httpx.Response, n: int) -> list[str]:
    base = str(resp.url)
    host = resp.url.host
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception:
        return []

    seen: dict[str, None] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
            continue
        url = urljoin(base, href).split("#")[0]
        p = urlparse(url)
        if p.netloc != host:
            continue
        path = p.path.rstrip("/")
        if not path or path == "/":
            continue
        last = path.rsplit("/", 1)[-1]
        ext = ("." + last.rsplit(".", 1)[-1].lower()) if "." in last else ""
        if ext in _ASSET_EXTS:
            continue
        seen[url] = None
        if len(seen) >= n:
            break

    return list(seen)


def _to_md_url(page_url: str) -> str:
    url = page_url.rstrip("/")
    if url.endswith(".html"):
        return url[:-5] + ".md"
    return url + ".md"


def _is_valid_markdown(resp: httpx.Response) -> bool:
    return resp.status_code == 200 and _has_text_content(resp)


async def check_markdown_url_support(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        resp = cache.root
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="markdown-url-support",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Request failed: {cache.root_error}.",
        )
    else:
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
                resp = await client.get(f"https://{site}")
        except httpx.RequestError as exc:
            return CheckResult(
                check_id="markdown-url-support",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    page_links = _sample_page_links(resp, _PROBE_COUNT)
    if not page_links:
        return CheckResult(
            check_id="markdown-url-support",
            status="na",
            score=0.0,
            max_score=MAX_SCORE,
            detail="No internal page links found to probe for Markdown support.",
        )

    probe_urls = [_to_md_url(link) for link in page_links]
    results: list[tuple[str, bool]] = []

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
            for url in probe_urls:
                try:
                    r = await client.get(url)
                    results.append((url, _is_valid_markdown(r)))
                except httpx.RequestError:
                    results.append((url, False))
    except Exception:
        pass

    if not results:
        return CheckResult(
            check_id="markdown-url-support",
            status="na",
            score=0.0,
            max_score=MAX_SCORE,
            detail="Could not probe any Markdown URLs.",
        )

    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    passing_urls = [url for url, ok in results if ok]
    detail = (
        f"{passed}/{total} probed URLs returned valid Markdown"
        + (f": {', '.join(passing_urls)}" if passing_urls else "")
        + "."
    )

    if passed == total:
        return CheckResult(
            check_id="markdown-url-support",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail=detail,
        )
    if passed > 0:
        return CheckResult(
            check_id="markdown-url-support",
            status="warn",
            score=MAX_SCORE / 2,
            max_score=MAX_SCORE,
            detail=detail,
        )
    return CheckResult(
        check_id="markdown-url-support",
        status="fail",
        score=0.0,
        max_score=MAX_SCORE,
        detail=detail,
    )
