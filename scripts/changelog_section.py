"""Print the Keep a Changelog release notes for one tag."""

import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    args = parser.parse_args()
    version = args.tag.removeprefix("v")
    changelog = args.changelog.read_text(encoding="utf-8")
    heading = rf"^##[ \t]+\[{re.escape(version)}\](?:[ \t]+-[ \t]+[^\n]+)?[ \t]*$"
    match = re.search(heading, changelog, re.MULTILINE)
    if match:
        # The final release may be followed by Keep a Changelog comparison links.
        body = re.split(
            r"^##[ \t]+|^\[(?:Unreleased|[0-9][^\]]*)\]:[ \t]+",
            changelog[match.end() :],
            maxsplit=1,
            flags=re.MULTILINE | re.IGNORECASE,
        )[0].strip()
        if body:
            print(body)
            return
    parser.exit(1, f"{args.changelog} has no release notes for this tag.\n")


if __name__ == "__main__":
    main()
