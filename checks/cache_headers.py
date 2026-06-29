from __future__ import annotations

import httpx

from models import CheckResult, FetchCache

MAX_SCORE = 5.0
_MIN_MAX_AGE = 3600


def _parse_cache_control(header: str) -> dict[str, str | bool]:
    directives: dict[str, str | bool] = {}
    for part in header.split(","):
        part = part.strip()
        if "=" in part:
            key, _, val = part.partition("=")
            directives[key.strip().lower()] = val.strip().strip('"')
        else:
            directives[part.lower()] = True
    return directives


async def check_cache_header_hygiene(site: str, cache: FetchCache | None = None) -> CheckResult:
    if cache is not None and cache.root is not None:
        headers = cache.root.headers
    elif cache is not None and cache.root_error:
        return CheckResult(
            check_id="cache-header-hygiene",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Request failed: {cache.root_error}.",
        )
    else:
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
                resp = await client.head(f"https://{site}")
            headers = resp.headers
        except httpx.RequestError as exc:
            return CheckResult(
                check_id="cache-header-hygiene",
                status="fail",
                score=0.0,
                max_score=MAX_SCORE,
                detail=f"Request failed: {type(exc).__name__}.",
            )

    cc_raw = headers.get("cache-control", "")
    has_etag = "etag" in headers
    has_last_modified = "last-modified" in headers

    if not cc_raw:
        if has_etag or has_last_modified:
            validators = ", ".join(filter(None, [
                f"ETag: {headers['etag']}" if has_etag else "",
                f"Last-Modified: {headers['last-modified']}" if has_last_modified else "",
            ]))
            return CheckResult(
                check_id="cache-header-hygiene",
                status="warn",
                score=MAX_SCORE / 2,
                max_score=MAX_SCORE,
                detail=f"No Cache-Control; conditional validators present ({validators}).",
            )
        return CheckResult(
            check_id="cache-header-hygiene",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail="No Cache-Control, ETag, or Last-Modified headers found.",
        )

    directives = _parse_cache_control(cc_raw)

    if "no-store" in directives:
        return CheckResult(
            check_id="cache-header-hygiene",
            status="fail",
            score=0.0,
            max_score=MAX_SCORE,
            detail=f"Cache-Control: {cc_raw!r} — no-store disables caching.",
        )

    max_age_raw = directives.get("s-maxage") or directives.get("max-age")
    try:
        max_age = int(str(max_age_raw)) if max_age_raw else None
    except ValueError:
        max_age = None

    has_no_cache = "no-cache" in directives

    if max_age is not None and max_age >= _MIN_MAX_AGE and not has_no_cache:
        return CheckResult(
            check_id="cache-header-hygiene",
            status="pass",
            score=MAX_SCORE,
            max_score=MAX_SCORE,
            detail=f"Cache-Control: {cc_raw!r} — max-age={max_age}s (≥{_MIN_MAX_AGE}s threshold).",
        )

    issues = []
    if has_no_cache:
        issues.append("no-cache (must revalidate every request)")
    if max_age is not None and max_age < _MIN_MAX_AGE:
        issues.append(f"max-age={max_age}s (under {_MIN_MAX_AGE}s threshold)")
    if max_age is None and not has_no_cache:
        issues.append("no max-age or s-maxage directive")

    extra = "; ETag/Last-Modified present" if (has_etag or has_last_modified) else ""
    return CheckResult(
        check_id="cache-header-hygiene",
        status="warn",
        score=MAX_SCORE / 2,
        max_score=MAX_SCORE,
        detail=f"Cache-Control: {cc_raw!r} — {'; '.join(issues)}{extra}.",
    )
