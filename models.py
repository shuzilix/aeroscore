from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    import httpx


@dataclass
class CheckResult:
    check_id: str
    status: Literal["pass", "warn", "fail", "na"]
    score: float
    max_score: float
    detail: str


@dataclass
class SiteScore:
    site: str
    total_score: float
    max_score: float
    grade: str
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def percentage(self) -> float:
        return (self.total_score / self.max_score * 100) if self.max_score else 0.0


@dataclass
class FetchCache:
    """Pre-fetched HTTP responses shared across all checks for a single site run."""
    root: httpx.Response | None = None             # GET {site}, follow_redirects=True
    root_no_redirect: httpx.Response | None = None  # GET {site}, follow_redirects=False
    http_root: httpx.Response | None = None         # GET http://{site}, no redirects
    llms_txt: httpx.Response | None = None          # first valid llms.txt response (200+text)
    llms_txt_url: str | None = None                 # URL where llms_txt was found
    llms_txt_probes: list[dict] | None = None       # per-candidate probe results for exists check
    root_error: str | None = None                   # exception type name if root fetch failed
