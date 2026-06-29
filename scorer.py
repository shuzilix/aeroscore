import asyncio
import json
from pathlib import Path

from checks import (
    check_auth_gate,
    check_llms_txt_exists,
    check_llms_txt_size,
    check_llms_txt_links_resolve,
    check_rendering_strategy,
    check_page_size_html,
    check_markdown_url_support,
    check_http_status_codes,
    check_redirect_behavior,
    check_cache_header_hygiene,
    check_pdf_heaviness,
)
from fetcher import build_fetch_cache
from models import CheckResult, SiteScore

OUTPUT_DIR = Path(__file__).parent / "output"

_CHECKS = [
    check_auth_gate,
    check_llms_txt_exists,
    check_llms_txt_size,
    check_llms_txt_links_resolve,
    check_rendering_strategy,
    check_page_size_html,
    check_markdown_url_support,
    check_http_status_codes,
    check_redirect_behavior,
    check_cache_header_hygiene,
    check_pdf_heaviness,
]


def _letter_grade(score: float, max_score: float) -> str:
    pct = (score / max_score * 100) if max_score else 0.0
    if pct >= 85:
        return "A"
    if pct >= 70:
        return "B"
    if pct >= 50:
        return "C"
    if pct >= 30:
        return "D"
    return "F"


async def score_site(site: str) -> SiteScore:
    cache = await build_fetch_cache(site)
    results: list[CheckResult] = await asyncio.gather(
        *[check(site, cache) for check in _CHECKS]
    )

    total = sum(r.score for r in results)
    maximum = sum(r.max_score for r in results)

    site_score = SiteScore(
        site=site,
        total_score=total,
        max_score=maximum,
        grade=_letter_grade(total, maximum),
        checks=results,
    )

    _write_output(site_score)
    return site_score


def _write_output(site_score: SiteScore) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    safe_name = site_score.site.replace("/", "_").replace(":", "_")
    path = OUTPUT_DIR / f"{safe_name}.json"
    payload = {
        "site": site_score.site,
        "total_score": site_score.total_score,
        "max_score": site_score.max_score,
        "percentage": round(site_score.percentage, 1),
        "grade": site_score.grade,
        "checks": [
            {
                "check_id": r.check_id,
                "status": r.status,
                "score": r.score,
                "max_score": r.max_score,
                "detail": r.detail,
            }
            for r in site_score.checks
        ],
    }
    path.write_text(json.dumps(payload, indent=2))
