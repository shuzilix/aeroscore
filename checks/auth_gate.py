from __future__ import annotations

import re
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from models import CheckResult, FetchCache

MAX_SCORE = 20.0

_SSO_DOMAINS = {"okta.com", "auth0.com", "login.microsoftonline.com"}
_SIGN_IN_RE = re.compile(r'\b(sign[\s\-]?in|log[\s\-]?in)\b', re.IGNORECASE)
_DEEP_SAMPLE_COUNT = 3
_ASSET_EXTS = {".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
               ".woff", ".woff2", ".ttf", ".eot", ".xml", ".txt"}


def _auth_gate_reason(resp: httpx.Response) -> str | None:
    if resp.status_code in (401, 403):
        return f"HTTP {resp.status_code}"

    final_host = resp.url.host
    for domain in _SSO_DOMAINS:
        if final_host == domain or final_host.endswith(f".{domain}"):
            return f"redirected to SSO domain ({final_host})"

    for hist in resp.history:
        loc = hist.headers.get("location", "")
        if loc:
            loc_host = urlparse(loc).netloc
            for domain in _SSO_DOMAINS:
                if loc_host == domain or loc_host.endswith(f".{domain}"):
                    return f"redirect via SSO domain ({loc_host})"

    ct = resp.headers.get("content-type", "")
    if "text/html" not in ct:
        return None

    try:
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception:
        return None

    if soup.find("input", {"type": "password"}):
        return 'login form detected (<input type="password">)'

    title = soup.find("title")
    if title and _SIGN_IN_RE.search(title.get_text()):
        return f'page title suggests login: "{title.get_text(strip=True)}"'

    h1 = soup.find("h1")
    if h1 and _SIGN_IN_RE.search(h1.get_text()):
        return f'h1 suggests login: "{h1.get_text(strip=True)}"'

    return None


def _internal_page_links(resp: httpx.Response, n: int) -> list[str]:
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
        path = p.path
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


async def check_auth_gate(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        resp = cache.root
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="auth-gate-detection",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Request failed: {cache.root_error}.",
        )
    else:
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
                resp = await client.get(f"https://{site}")
        except httpx.RequestError as exc:
            return CheckResult(
                check_id="auth-gate-detection",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    root_reason = _auth_gate_reason(resp)
    if root_reason:
        return CheckResult(
            check_id="auth-gate-detection",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Root page is auth-gated: {root_reason}.",
        )

    deep_links = _internal_page_links(resp, _DEEP_SAMPLE_COUNT)
    if not deep_links:
        return CheckResult(
            check_id="auth-gate-detection",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail="Root freely accessible; no deep links found to probe.",
        )

    gated_url: str | None = None
    gated_reason: str | None = None
    probed: list[str] = []

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
            for url in deep_links:
                try:
                    dr = await client.get(url)
                    probed.append(url)
                    reason = _auth_gate_reason(dr)
                    if reason:
                        gated_url, gated_reason = url, reason
                        break
                except httpx.RequestError:
                    pass
    except Exception:
        pass

    if gated_url:
        return CheckResult(
            check_id="auth-gate-detection",
            status="warn",
            score=MAX_SCORE / 2,
            max_score=MAX_SCORE,
            detail=f"Root freely accessible but deep path is gated ({gated_reason}): {gated_url}.",
        )

    return CheckResult(
        check_id="auth-gate-detection",
        status="pass",
        score=MAX_SCORE,
        max_score=MAX_SCORE,
        detail=f"Root and {len(probed)} sampled deep page(s) freely accessible.",
    )
