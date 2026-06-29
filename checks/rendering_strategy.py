from __future__ import annotations

import httpx
from bs4 import BeautifulSoup

from models import CheckResult, FetchCache
from ._shared import _find_spa_marker

MAX_SCORE = 15.0

_BASE_STRIP = {"script", "style", "noscript"}
_CHROME_TAGS = {"nav", "header", "footer", "aside"}

_SPA_TEXT_LIMIT = 500
_PASS_PROSE_MIN = 1_000
_PASS_HEADING_MIN = 2
_PASS_PARA_MIN = 2


def _stripped_soup(soup: BeautifulSoup, strip_tags: set[str]) -> BeautifulSoup:
    clone = BeautifulSoup(str(soup), "html.parser")
    for tag in clone.find_all(list(strip_tags)):
        tag.decompose()
    return clone


def _text_len(soup: BeautifulSoup) -> int:
    return len(" ".join(soup.get_text(separator=" ").split()))


async def check_rendering_strategy(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        resp = cache.root
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="rendering-strategy",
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
                check_id="rendering-strategy",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    soup = BeautifulSoup(resp.text, "html.parser")
    spa_marker = _find_spa_marker(soup)

    bare_soup = _stripped_soup(soup, _BASE_STRIP)
    bare_len = _text_len(bare_soup)

    prose_soup = _stripped_soup(soup, _BASE_STRIP | _CHROME_TAGS)
    prose_len = _text_len(prose_soup)
    heading_count = len(prose_soup.find_all(["h1", "h2", "h3", "h4"]))
    para_count = sum(
        1 for p in prose_soup.find_all("p")
        if len(p.get_text(strip=True)) >= 60
    )

    marker_note = f'id="{spa_marker}"' if spa_marker else "no framework marker"

    if spa_marker and bare_len < _SPA_TEXT_LIMIT:
        return CheckResult(
            check_id="rendering-strategy",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=(
                f"SPA shell detected ({marker_note}); {bare_len:,} visible chars after "
                f"stripping script/style/noscript — under {_SPA_TEXT_LIMIT:,}-char threshold."
            ),
        )

    enough_prose = prose_len >= _PASS_PROSE_MIN
    enough_structure = heading_count >= _PASS_HEADING_MIN or para_count >= _PASS_PARA_MIN
    if enough_prose and enough_structure:
        return CheckResult(
            check_id="rendering-strategy",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail=(
                f"Substantive SSR content ({marker_note}): {prose_len:,} prose chars, "
                f"{heading_count} headings, {para_count} prose paragraphs after stripping chrome."
            ),
        )

    return CheckResult(
        check_id="rendering-strategy",
        status="warn",
        score=MAX_SCORE / 2,
        max_score=MAX_SCORE,
        detail=(
            f"Sparse content ({marker_note}): {prose_len:,} prose chars, "
            f"{heading_count} headings, {para_count} prose paragraphs — "
            f"possible partial hydration or legitimately minimal page."
        ),
    )
