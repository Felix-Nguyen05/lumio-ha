"""Check a release tag against the Lumio Panel integration manifest."""

import argparse
import json
import re
from pathlib import Path

MANIFEST = Path("custom_components/lumio_panel/manifest.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    tag = parser.parse_args().tag
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", tag):
        parser.exit(1, "Expected a vX.Y.Z release tag with an optional prerelease.\n")
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    if version != tag[1:]:
        parser.exit(1, "Release tag does not match manifest.json version.\n")


if __name__ == "__main__":
    main()
