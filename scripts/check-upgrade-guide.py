#!/usr/bin/env python3
"""Check that the upgrade guide was rechecked for the newest release.

Every "## Upgrading to OSISM N" section of the upgrade guide names the release
it was last checked against. It has to be the newest release in the release
table of docs/release-notes/osism-N.md.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDE = Path("docs/guides/upgrade-guide/index.md")
STEP = "step 11 in docs/guides/developer-guide/releases.md"


def newest_release(notes, major):
    rows = re.findall(rf"^\|\s*\[?({major}\.\d+\.\d+)\b", notes, re.MULTILINE)
    return max(rows, key=lambda v: [int(n) for n in v.split(".")], default=None)


def check(root):
    guide = (root / GUIDE).read_text()
    sections = re.findall(
        r"^## Upgrading to OSISM (\d+)$(.*?)(?=^## |\Z)",
        guide,
        re.MULTILINE | re.DOTALL,
    )
    if not sections:
        return [f'{GUIDE}: no "## Upgrading to OSISM N" section found']

    errors = []
    for major, text in sections:
        name = f'{GUIDE}: "Upgrading to OSISM {major}"'
        notes = Path(f"docs/release-notes/osism-{major}.md")
        newest = None
        if (root / notes).is_file():
            newest = newest_release((root / notes).read_text(), major)
        checked = re.search(r"last checked against OSISM (\d+\.\d+\.\d+)", text)
        if newest is None:
            errors.append(f"{name}: no release found in {notes}")
        elif checked is None:
            errors.append(f'{name}: no "last checked against OSISM X.Y.Z" found')
        elif checked[1] != newest:
            errors.append(
                f"{name} was last checked against {checked[1]}, but {notes} "
                f"lists {newest}. Recheck the section, see {STEP}."
            )
    return errors


if __name__ == "__main__":
    problems = check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
    for problem in problems:
        print(f"Error: {problem}", file=sys.stderr)
    sys.exit(1 if problems else 0)
