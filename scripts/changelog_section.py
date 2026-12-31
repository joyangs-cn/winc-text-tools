#!/usr/bin/env python3
"""Print one version section from the plugin CHANGELOG."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHANGELOG = ROOT / "plugins" / "text-tools" / "CHANGELOG.md"


def section(text: str, version: str) -> str:
    heading = f"## {version}"
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if not line.startswith(heading):
            continue
        rest = line[len(heading) :]
        if rest and (rest[0].isalnum() or rest[0] == "."):
            continue
        body = []
        for row in lines[index + 1 :]:
            if row.startswith("## "):
                break
            body.append(row)
        return "\n".join(body).strip()
    raise SystemExit(f"CHANGELOG.md has no section for version {version}")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: changelog_section.py VERSION", file=sys.stderr)
        return 2
    print(section(CHANGELOG.read_text(encoding="utf-8"), argv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
