from __future__ import annotations

import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

from models import CheckResult, FetchCache

MAX_SCORE = 10.0
_WARN_PDF_RATIO = 0.30
_FAIL_PDF_RATIO = 0.60
_MIN_DOC_LINKS = 5

_ASSET_EXTS = {".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
               ".woff", ".woff2", ".ttf", ".eot", ".mp4", ".mp3", ".avi", ".mov"}


def _is_doc_link(href: str, abs_url: str) -> bool:
    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
        return False
    path = urlparse(abs_url).path.lower()
    if not path or path == "/":
        return False
    last = path.rsplit("/", 1)[-1]
    ext = ("." + last.rsplit(".", 1)[-1]) if "." in last else ""
    return ext not in _ASSET_EXTS


async def check_pdf_heaviness(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        resp = cache.root
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="pdf-heaviness",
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
                check_id="pdf-heaviness",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    base = str(resp.url)
    soup = BeautifulSoup(resp.text, "html.parser")

    pdf_count = 0
    doc_count = 0

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        abs_url = urljoin(base, href)
        if not _is_doc_link(href, abs_url):
            continue
        doc_count += 1
        if urlparse(abs_url).path.lower().endswith(".pdf"):
            pdf_count += 1

    if doc_count < _MIN_DOC_LINKS:
        return CheckResult(
            check_id="pdf-heaviness",
            status="na",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Only {doc_count} document link(s) found — fewer than {_MIN_DOC_LINKS} required to score.",
        )

    ratio = pdf_count / doc_count
    detail = f"{pdf_count}/{doc_count} document links are PDFs ({ratio:.0%} ratio)."

    if ratio < _WARN_PDF_RATIO:
        return CheckResult(
            check_id="pdf-heaviness",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail=detail,
        )
    if ratio < _FAIL_PDF_RATIO:
        return CheckResult(
            check_id="pdf-heaviness",
            status="warn",
            score=MAX_SCORE / 2,
            max_score=MAX_SCORE,
            detail=detail,
        )
    return CheckResult(
        check_id="pdf-heaviness",
        status="fail",
        score=0.0,
        max_score=MAX_SCORE,
        detail=detail,
    )
