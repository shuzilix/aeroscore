#!/usr/bin/env python3
"""
Regenerate src/data/index.ts from the current output/*.json files.
Run from the frontend/ directory: python generate_index.py
"""
import json
import os
import re
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "output"
TARGET = Path(__file__).parent / "src" / "data" / "index.ts"


def to_identifier(filename: str) -> str:
    stem = filename.replace(".json", "")
    # camelCase from the stem
    parts = re.split(r"[._\-]", stem)
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def main():
    json_files = sorted(OUTPUT_DIR.glob("*.json"))
    if not json_files:
        print("No JSON files found in output/")
        return

    lines = [
        'import type { SiteScore } from \'../types\'',
        '',
    ]

    identifiers = []
    for f in json_files:
        ident = to_identifier(f.name)
        identifiers.append(ident)
        rel = f"../../../output/{f.name}"
        lines.append(f"import {ident} from '{rel}'")

    lines += [
        '',
        'export const sites: SiteScore[] = [',
    ]
    for ident in identifiers:
        lines.append(f"  {ident},")
    lines += [
        '].sort((a, b) => b.total_score - a.total_score) as SiteScore[]',
        '',
    ]

    TARGET.write_text("\n".join(lines))
    print(f"Wrote {TARGET} with {len(json_files)} site(s).")


if __name__ == "__main__":
    main()
