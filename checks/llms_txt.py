from __future__ import annotations

import asyncio
import random
import re
import httpx

from models import CheckResult, FetchCache
from ._shared import (
    _has_text_content,
    _llms_txt_candidates,
    _probe_llms_txt,
    _probe_label,
)

MAX_EXISTS = 10.0
MAX_SIZE = 5.0
MAX_LINKS = 5.0

_WARN_CHARS = 50_000
_FAIL_CHARS = 100_000
_SAMPLE_CAP = 20
_LINK_RE = re.compile(r'\[[^\]]*\]\((https?://[^)\s]+)\)')
_NA_DETAIL = "Skipped: no llms.txt found."


async def _resolve_llms_txt(site: str, cache: FetchCache | None) -> tuple[str, str] | None:
    """Return (url, text) from cache when available, or probe on demand."""
    if cache is not None:
        if cache.llms_txt is not None:
            return cache.llms_txt_url, cache.llms_txt.text  # type: ignore[return-value]
        if cache.llms_txt_probes is not None:
            return None  # already probed, nothing found
    # Fallback: fetch on demand (no cache supplied or cache not yet populated)
    timeout = httpx.Timeout(10.0)
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
        for url in _llms_txt_candidates(site):
            try:
                resp = await client.get(url)
                if resp.status_code == 200 and _has_text_content(resp):
                    return url, resp.text
            except httpx.RequestError:
                continue
    return None


async def check_llms_txt_exists(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.llms_txt_probes is not None:
        probes = cache.llms_txt_probes
    else:
        timeout = httpx.Timeout(10.0)
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            probes = [await _probe_llms_txt(client, url) for url in _llms_txt_candidates(site)]

    summary = ", ".join(f"{p['url']} → {_probe_label(p)}" for p in probes)
    hit = next((p for p in probes if p["ok"]), None)

    if hit and not hit["cross_host"]:
        return CheckResult(
            check_id="llms-txt-exists",
            status="pass",
            score=MAX_EXISTS,
            max_score=MAX_EXISTS,
            detail=f"Found at {hit['url']} (200, text). Checked: {summary}.",
        )

    if hit and hit["cross_host"]:
        return CheckResult(
            check_id="llms-txt-exists",
            status="warn",
            score=MAX_EXISTS / 2,
            max_score=MAX_EXISTS,
            detail=f"Found only via cross-host redirect at {hit['url']}. Checked: {summary}.",
        )

    return CheckResult(
        check_id="llms-txt-exists",
        status="fail",
        score=0.0,
        max_score=MAX_EXISTS,
        detail=f"Not found at any candidate. Checked: {summary}.",
    )


async def check_llms_txt_size(site: str, cache: FetchCache | None = None) -> CheckResult:
    found = await _resolve_llms_txt(site, cache)
    if found is None:
        return CheckResult(
            check_id="llms-txt-size",
            status="na",
            score=0.0,
            max_score=MAX_SIZE,
            detail=_NA_DETAIL,
        )

    url, text = found
    n = len(text)

    if n < _WARN_CHARS:
        return CheckResult(
            check_id="llms-txt-size",
            status="pass",
            score=MAX_SIZE,
            max_score=MAX_SIZE,
            detail=f"{n:,} chars — under 50,000-char threshold (from {url}).",
        )
    if n <= _FAIL_CHARS:
        return CheckResult(
            check_id="llms-txt-size",
            status="warn",
            score=MAX_SIZE / 2,
            max_score=MAX_SIZE,
            detail=f"{n:,} chars — between 50,000 and 100,000 chars (from {url}).",
        )
    return CheckResult(
        check_id="llms-txt-size",
        status="fail",
        score=0.0,
        max_score=MAX_SIZE,
        detail=f"{n:,} chars — exceeds 100,000-char limit (from {url}).",
    )


async def _link_resolves(client: httpx.AsyncClient, url: str) -> bool:
    """HEAD with same-host redirect following; GET fallback on 405."""
    original_host = httpx.URL(url).host
    try:
        resp = await client.head(url, follow_redirects=False)
        hops = 0
        while resp.status_code in (301, 302, 307, 308) and hops < 5:
            location = resp.headers.get("location", "")
            next_url = httpx.URL(location)
            if next_url.host and next_url.host != original_host:
                return False
            resp = await client.head(
                str(next_url) if next_url.host else location,
                follow_redirects=False,
            )
            hops += 1
        if resp.status_code == 405:
            resp = await client.get(url, follow_redirects=True)
        return 200 <= resp.status_code < 300
    except httpx.RequestError:
        return False


async def check_llms_txt_links_resolve(site: str, cache: FetchCache | None = None) -> CheckResult:
    found = await _resolve_llms_txt(site, cache)
    if found is None:
        return CheckResult(
            check_id="llms-txt-links-resolve",
            status="na",
            score=0.0,
            max_score=MAX_LINKS,
            detail=_NA_DETAIL,
        )

    url, text = found
    all_links = list(dict.fromkeys(_LINK_RE.findall(text)))
    total = len(all_links)

    if total == 0:
        return CheckResult(
            check_id="llms-txt-links-resolve",
            status="na",
            score=0.0,
            max_score=MAX_LINKS,
            detail=f"No absolute markdown links found in llms.txt at {url}.",
        )

    sampled = all_links if total <= _SAMPLE_CAP else random.sample(all_links, _SAMPLE_CAP)
    n_sampled = len(sampled)

    timeout = httpx.Timeout(10.0)
    async with httpx.AsyncClient(follow_redirects=False, timeout=timeout) as client:
        results = await asyncio.gather(*[_link_resolves(client, lnk) for lnk in sampled])

    resolved = sum(results)
    pct = resolved / n_sampled * 100
    sample_note = f"{n_sampled} sampled of {total} total" if total > _SAMPLE_CAP else f"all {total}"
    detail = f"{resolved}/{n_sampled} links resolved ({pct:.0f}%; {sample_note}) from {url}."

    if pct >= 100:
        return CheckResult(
            check_id="llms-txt-links-resolve",
            status="pass",
            score=MAX_LINKS,
            max_score=MAX_LINKS,
            detail=detail,
        )
    if pct >= 90:
        return CheckResult(
            check_id="llms-txt-links-resolve",
            status="warn",
            score=MAX_LINKS / 2,
            max_score=MAX_LINKS,
            detail=detail,
        )
    return CheckResult(
        check_id="llms-txt-links-resolve",
        status="fail",
        score=0.0,
        max_score=MAX_LINKS,
        detail=detail,
    )
