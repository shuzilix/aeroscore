#!/usr/bin/env python3
"""AeroScore CLI — evaluate how agent-ready aerospace documentation sites are.

Single site:   python score.py --site ntrs.nasa.gov
Multiple sites: python score.py --sites ntrs.nasa.gov,drs.faa.gov,easa.europa.eu
"""

import argparse
import asyncio
import sys

from models import SiteScore
from scorer import score_site

STATUS_SYMBOL = {"pass": "✓", "warn": "~", "fail": "✗", "na": "?"}
STATUS_COLOR  = {"pass": "\033[32m", "warn": "\033[33m", "fail": "\033[31m", "na": "\033[90m"}
RESET = "\033[0m"


def _c(text: str, status: str) -> str:
    if not sys.stdout.isatty():
        return text
    return f"{STATUS_COLOR.get(status, '')}{text}{RESET}"


def _normalize(raw: str) -> str:
    return raw.removeprefix("https://").removeprefix("http://").rstrip("/")


# ── Single-site summary ───────────────────────────────────────────────────────

def print_summary(result: SiteScore) -> None:
    print(f"\nAeroScore  —  {result.site}")
    print("=" * 64)
    print(f"{'Check':<26} {'Status':>10} {'Score':>10} {'Max':>6}")
    print("-" * 64)

    for r in result.checks:
        sym = STATUS_SYMBOL.get(r.status, "?")
        status_str = _c(f"{sym} {r.status}", r.status)
        score_str = f"{r.score:.1f}/{r.max_score:.1f}"
        # pad for ANSI escape bytes that aren't visible
        ansi_pad = 10 if sys.stdout.isatty() else 0
        print(f"{r.check_id:<26} {status_str:>{10 + ansi_pad}} {score_str:>10} {'':>6}")
        print(f"  {r.detail}")

    print("=" * 64)
    grade_colored = _c(result.grade, "pass" if result.grade in ("A", "B") else "fail")
    safe = result.site.replace("/", "_").replace(":", "_")
    ansi_pad = 10 if sys.stdout.isatty() else 0
    print(
        f"  Total: {result.total_score:.1f} / {result.max_score:.1f}"
        f"  ({result.percentage:.1f}%)  Grade: {grade_colored:{ansi_pad}}"
    )
    print(f"  Results written to output/{safe}.json\n")


# ── Multi-site comparison table ───────────────────────────────────────────────

def print_comparison(results: list[SiteScore]) -> None:
    print(f"\nAeroScore  —  {len(results)} sites")
    print("=" * 70)
    print(f"{'Site':<32} {'Grade':>6} {'Score':>8} {'Pct':>6}")
    print("-" * 70)
    for r in sorted(results, key=lambda x: x.total_score, reverse=True):
        grade_str = _c(r.grade, "pass" if r.grade in ("A", "B") else "fail")
        ansi_pad = 10 if sys.stdout.isatty() else 0
        print(
            f"{r.site:<32} {grade_str:>{6 + ansi_pad}} "
            f"{r.total_score:>5.1f}/{r.max_score:.0f} "
            f"{r.percentage:>5.1f}%"
        )
    print("=" * 70)
    print(f"  JSON files written to output/\n")


# ── Entry point ───────────────────────────────────────────────────────────────

async def _score_all(sites: list[str]) -> list[SiteScore]:
    return list(await asyncio.gather(*[score_site(s) for s in sites]))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Score aerospace documentation sites on agent-readiness."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--site", metavar="SITE",
                       help="Single site hostname, e.g. ntrs.nasa.gov")
    group.add_argument("--sites", metavar="SITE[,SITE...]",
                       help="Comma-separated list of sites to score concurrently")
    args = parser.parse_args()

    if args.sites:
        sites = [_normalize(s.strip()) for s in args.sites.split(",") if s.strip()]
    else:
        sites = [_normalize(args.site)]

    results = asyncio.run(_score_all(sites))

    if len(results) == 1:
        print_summary(results[0])
    else:
        for r in results:
            print_summary(r)
        print_comparison(results)


if __name__ == "__main__":
    main()
