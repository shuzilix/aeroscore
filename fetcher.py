"""Pre-fetches all URLs a site run needs, building a shared FetchCache.

One AsyncClient is reused across all requests so TCP connections are pooled.
scorer.py calls build_fetch_cache once per site, then passes the result to
every check function, eliminating redundant fetches.
"""
from __future__ import annotations

import asyncio
import httpx

from models import FetchCache
from checks._shared import _llms_txt_candidates, _has_text_content


async def build_fetch_cache(site: str) -> FetchCache:
    base_url = f"https://{site}"
    cache = FetchCache()

    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        # Root URL: with and without redirect following, in parallel
        try:
            root, root_no_redir = await asyncio.gather(
                client.get(base_url, follow_redirects=True),
                client.get(base_url, follow_redirects=False),
            )
            cache.root = root
            cache.root_no_redirect = root_no_redir
        except httpx.RequestError as exc:
            cache.root_error = type(exc).__name__

        # HTTP variant (for redirect-behaviour check)
        try:
            cache.http_root = await client.get(f"http://{site}", follow_redirects=False)
        except httpx.RequestError:
            pass

        # llms.txt — probe all candidates sequentially, store results + first hit
        probes: list[dict] = []
        for url in _llms_txt_candidates(site):
            try:
                resp = await client.get(url, follow_redirects=True)
                cross_host = resp.url.host != httpx.URL(url).host
                ok = resp.status_code == 200 and _has_text_content(resp)
                probes.append({
                    "url": url,
                    "http_status": resp.status_code,
                    "cross_host": cross_host,
                    "ok": ok,
                    "error": None,
                })
                if ok and cache.llms_txt is None:
                    cache.llms_txt = resp
                    cache.llms_txt_url = url
            except httpx.TimeoutException:
                probes.append({"url": url, "http_status": None, "cross_host": False, "ok": False, "error": "timeout"})
            except httpx.RequestError as exc:
                probes.append({"url": url, "http_status": None, "cross_host": False, "ok": False, "error": type(exc).__name__})

        cache.llms_txt_probes = probes

    return cache
