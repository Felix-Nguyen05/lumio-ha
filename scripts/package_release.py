"""Package the Lumio Panel integration for Home Assistant Marketplace."""

import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

COMPONENT = Path("custom_components/lumio_panel")
# HA-Automation keeps blueprints at the repository root; the integration installs
# the bundled copy into /config/blueprints on setup.
BLUEPRINTS = Path("blueprints/automation/lumio_panel")
# B19 Assist sentences, also outside the component, a folder for each language; setup
# copies them into /config/custom_sentences.
SENTENCES = Path("custom_sentences")
ASSET = Path("lumio_panel.zip")
MINIMUM_CORE = (2026, 11, 0)
# Apache-2.0 §4: every redistributed copy carries the license and attribution.
ATTRIBUTION = ("LICENSE", "NOTICE")
REQUIRED_ASSETS = (
    "brand/icon.png",
    "frontend/lumio-panel.js",
    "frontend/lumio-room-card.js",
    "frontend/lumio-theme.yaml",
)


def main():
    metadata = json.loads(Path("hacs.json").read_text(encoding="utf-8"))
    if (
        metadata.get("zip_release") is not True
        or metadata.get("filename") != ASSET.name
    ):
        raise SystemExit(
            f"hacs.json must declare {ASSET.name} with zip_release enabled."
        )

    core = metadata.get("homeassistant")
    if (
        not isinstance(core, str)
        or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", core)
        or tuple(map(int, core.split("."))) < MINIMUM_CORE
    ):
        raise SystemExit("hacs.json homeassistant must be at least 2026.11.0.")

    if not (COMPONENT / "manifest.json").is_file():
        raise SystemExit(f"{ASSET.name} must contain manifest.json at its root.")
    for asset in REQUIRED_ASSETS:
        if not (COMPONENT / asset).is_file():
            raise SystemExit(f"{ASSET.name} must contain {asset}.")
    for name in ATTRIBUTION:
        if not Path(name).is_file():
            raise SystemExit(f"{ASSET.name} must contain {name}.")

    with ZipFile(ASSET, "w", compression=ZIP_DEFLATED) as package:
        for source in sorted(COMPONENT.rglob("*")):
            member = source.relative_to(COMPONENT)
            if (
                source.is_file()
                and "__pycache__" not in member.parts
                and source.suffix not in {".pyc", ".pyo"}
            ):
                package.write(source, member)
        for source in sorted(BLUEPRINTS.glob("*.yaml")):
            package.write(source, Path("blueprints") / source.name)
        for source in sorted(SENTENCES.glob("*/*.yaml")):
            package.write(source, source)
        for name in ATTRIBUTION:
            package.write(name, name)


if __name__ == "__main__":
    main()
