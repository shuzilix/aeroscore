from __future__ import annotations

import uuid
import httpx

from models import CheckResult, FetchCache

MAX_HTTP_STATUS = 3.0
MAX_REDIRECT = 2.0


async def check_http_status_codes(site: str, cache: FetchCache | None = None) -> CheckResult:
    """Verify the site returns a real 404 for non-existent paths (no soft 404s)."""
    probe_path = f"/_aeroscore_{uuid.uuid4().hex[:8]}_nonexistent"
    probe_url = f"https://{site}{probe_path}"

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
            resp = await client.get(probe_url)
        status = resp.status_code
    except httpx.RequestError as exc:
        return CheckResult(
            check_id="http-status-codes",
            status="fail",
            score=0.0,
            max_score=MAX_HTTP_STATUS,
            detail=f"Probe request failed: {type(exc).__name__} ({probe_url}).",
        )

    if status == 404:
        return CheckResult(
            check_id="http-status-codes",
            status="pass",
            score=MAX_HTTP_STATUS,
            max_score=MAX_HTTP_STATUS,
            detail=f"Non-existent path correctly returned HTTP 404 ({probe_url}).",
        )
    if status in (301, 302, 307, 308):
        return CheckResult(
            check_id="http-status-codes",
            status="warn",
            score=MAX_HTTP_STATUS / 2,
            max_score=MAX_HTTP_STATUS,
            detail=f"Non-existent path returned {status} (possible catch-all redirect) ({probe_url}).",
        )
    if 200 <= status < 300:
        return CheckResult(
            check_id="http-status-codes",
            status="fail",
            score=0.0,
            max_score=MAX_HTTP_STATUS,
            detail=f"Non-existent path returned HTTP {status} — soft 404 detected ({probe_url}).",
        )
    return CheckResult(
        check_id="http-status-codes",
        status="warn",
        score=MAX_HTTP_STATUS / 2,
        max_score=MAX_HTTP_STATUS,
        detail=f"Non-existent path returned HTTP {status} ({probe_url}).",
    )


async def check_redirect_behavior(site: str, cache: FetchCache | None = None) -> CheckResult:
    """Verify HTTP redirects to HTTPS with a permanent (301/308), single-hop redirect."""
    http_resp = cache.http_root if cache is not None else None
    root_resp = cache.root if cache is not None else None

    if http_resp is None:
        try:
            async with httpx.AsyncClient(follow_redirects=False, timeout=10) as client:
                http_resp = await client.get(f"http://{site}")
        except httpx.RequestError:
            return CheckResult(
                check_id="redirect-behavior",
                status="fail",
                score=0.0,
                max_score=MAX_REDIRECT,
                detail="HTTP variant unreachable — no HTTP→HTTPS redirect in place.",
            )

    if http_resp.status_code not in (301, 302, 307, 308):
        return CheckResult(
            check_id="redirect-behavior",
            status="fail",
            score=0.0,
            max_score=MAX_REDIRECT,
            detail=f"HTTP root returned {http_resp.status_code} — expected a redirect to HTTPS.",
        )

    location = http_resp.headers.get("location", "")
    if not location.startswith("https://"):
        return CheckResult(
            check_id="redirect-behavior",
            status="fail",
            score=0.0,
            max_score=MAX_REDIRECT,
            detail=f"HTTP redirects to non-HTTPS location: {location!r}.",
        )

    is_permanent = http_resp.status_code in (301, 308)
    https_hops = len(root_resp.history) if root_resp is not None else 0

    if is_permanent and https_hops == 0:
        return CheckResult(
            check_id="redirect-behavior",
            status="pass",
            score=MAX_REDIRECT,
            max_score=MAX_REDIRECT,
            detail=(
                f"HTTP→HTTPS redirect: {http_resp.status_code} (permanent), "
                f"single-hop. Location: {location}."
            ),
        )

    issues = []
    if not is_permanent:
        issues.append(f"temporary {http_resp.status_code} (prefer 301/308)")
    if https_hops > 0:
        issues.append(f"{1 + https_hops} total hops (prefer 1)")

    return CheckResult(
        check_id="redirect-behavior",
        status="warn",
        score=MAX_REDIRECT / 2,
        max_score=MAX_REDIRECT,
        detail=f"HTTP→HTTPS redirect present but: {'; '.join(issues)}. Location: {location}.",
    )
