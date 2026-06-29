from __future__ import annotations

import re
import httpx
from markdownify import markdownify as md_convert

from models import CheckResult, FetchCache
from ._shared import _find_spa_marker_in_html

MAX_SCORE = 15.0

_WARN_CHARS = 50_000
_FAIL_CHARS = 100_000
_CONTENT_RE = re.compile(r'^(#{1,6} .+|\w.{39,})', re.MULTILINE)


def _content_start(md: str) -> tuple[int, float]:
    m = _CONTENT_RE.search(md)
    if not m:
        return len(md), 100.0
    offset = m.start()
    return offset, offset / len(md) * 100 if md else 100.0


async def check_page_size_html(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        resp = cache.root
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="page-size-html",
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
                check_id="page-size-html",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    raw_html = resp.text
    raw_chars = len(raw_html)

    markdown = md_convert(raw_html, strip=["script", "style", "noscript", "head"])
    md_chars = len(markdown)

    boilerplate_pct = (raw_chars - md_chars) / raw_chars * 100 if raw_chars else 0.0
    content_offset, content_pct = _content_start(markdown)

    spa_marker = _find_spa_marker_in_html(raw_html)
    shell_note = (
        f' (NOTE: id="{spa_marker}" detected — measuring SPA shell, not real content)'
        if spa_marker else ""
    )

    detail = (
        f"raw {raw_chars:,} chars → markdown {md_chars:,} chars "
        f"({boilerplate_pct:.0f}% boilerplate removed); "
        f"content starts at offset {content_offset:,} ({content_pct:.0f}% into doc)"
        f"{shell_note}."
    )

    if md_chars < _WARN_CHARS:
        return CheckResult(
            check_id="page-size-html",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail=detail,
        )
    if md_chars <= _FAIL_CHARS:
        return CheckResult(
            check_id="page-size-html",
            status="warn",
            score=MAX_SCORE / 2,
            max_score=MAX_SCORE,
            detail=detail,
        )
    return CheckResult(
        check_id="page-size-html",
        status="fail",
        score=0.0,
        max_score=MAX_SCORE,
        detail=detail,
    )
