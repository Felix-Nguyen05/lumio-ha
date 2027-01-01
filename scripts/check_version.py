"""Check a release tag against the manifest, and the README against the changelog."""

import argparse
import json
import re
from pathlib import Path

MANIFEST = Path("custom_components/lumio_panel/manifest.json")
# README, its changelog, the heading of new features there, the README's own section
# for them, and the words before the version it describes.
PAGES = (
    ("README.md", "CHANGELOG.md", "Added", "What's new", "Current version"),
    ("README.vi.md", "CHANGELOG.vi.md", "Thêm mới", "Có gì mới", "Phiên bản hiện tại"),
)


def section(text, heading, level):
    """Return the text below a heading, up to the next one of its level or above."""
    marks = "#" * level
    match = re.search(rf"^{marks} {heading}[^\n]*$", text, re.MULTILINE)
    if not match:
        return ""
    return re.split(rf"^#{{1,{level}}} ", text[match.end() :], flags=re.MULTILINE)[0]


def readme_gaps(version, root=Path()):
    """Say what the READMEs do not tell customers yet about this version."""
    gaps = []
    for readme, changelog, added, news, current in PAGES:
        page = (root / readme).read_text(encoding="utf-8")
        notes = (root / changelog).read_text(encoding="utf-8")
        if f"{current}: **{version}**" not in page:
            gaps.append(f"{readme}: '{current}' is not {version}.")
        number = re.escape(version)
        features = section(section(notes, rf"\[{number}\]", 2), added, 3)
        wanted = len(re.findall(r"^- \*\*", features, re.MULTILINE))
        wanted = wanted or bool(re.search(r"^- ", features, re.MULTILINE))
        told = section(section(page, re.escape(news), 2), rf"{number}$", 3)
        found = len(re.findall(r"^- ", told, re.MULTILINE))
        if found < wanted:
            gaps.append(
                f"{readme}: '{news}' tells {found} of the {wanted:d} new features "
                f"{changelog} lists for {version}."
            )
    return gaps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    tag = parser.parse_args().tag
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", tag):
        parser.exit(1, "Expected a vX.Y.Z release tag with an optional prerelease.\n")
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    if version != tag[1:]:
        parser.exit(1, "Release tag does not match manifest.json version.\n")
    if gaps := readme_gaps(version):
        parser.exit(
            1, "Update the README before this release.\n" + "\n".join(gaps) + "\n"
        )


if __name__ == "__main__":
    main()
