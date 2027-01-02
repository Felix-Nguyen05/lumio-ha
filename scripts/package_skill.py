"""Refresh the support skill's message tables and pack it for download.

python3 scripts/package_skill.py          write the tables, the archives, their JSON
python3 scripts/package_skill.py --check  fail when they are older than the sources

Installed skills read the JSON from the main branch once a day and offer that version,
so raise VERSION in scripts/lha/__init__.py and add it to the skill's CHANGELOG.md.
The archives and the JSON are kept in the public repository only: run this there after
every export, its checks fail otherwise.
"""

import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/lumio_panel"
SKILL = ROOT / "skills/lumio-ha-support"
# The website and every installed skill link to these files on the main branch: never
# rename them. FIRST is for new installs: its folder is called lumio, which makes /lumio
# work. ARCHIVE has the same files under the first name; updates read that one.
FIRST = ROOT / "skills/lumio.zip"
ARCHIVE = ROOT / "skills/lumio-ha-support.zip"
LATEST = ROOT / "skills/lumio-ha-support.json"

TOP = """# {title}

Mở tệp này khi: {when} Tệp dài: tìm bằng mã hoặc vài chữ trong câu, đừng đọc hết.

Lấy từ tiện ích {version}.
Chữ trong ngoặc nhọn là chỗ Home Assistant điền tên màn, số bản.
Tiện ích từ 0.9.0 trở về trước gọi màn là "panel" trong các câu này.
"""


def clean(text: str) -> str:
    """One table cell: no pictures, no links, no line breaks."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", text).replace("|", "/").strip()


def whole(issue: dict) -> tuple[str, str]:
    """The title and the text of a repair, which may live in its fix flow."""
    step = next(iter(issue.get("fix_flow", {}).get("step", {}).values()), {})
    text = issue.get("description") or step.get("description") or ""
    return clean(issue["title"]), clean(text)


def tables() -> dict[str, str]:
    """The two reference files that repeat the integration's own messages."""
    vi, en = (
        json.loads((COMPONENT / f"translations/{x}.json").read_text(encoding="utf-8"))
        for x in ("vi", "en")
    )
    manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))

    def page(title: str, when: str, rows: list[str]) -> str:
        top = TOP.replace("{title}", title).replace("{when}", when)
        top = top.replace("{version}", manifest["version"])
        return "\n".join([top, *rows]).rstrip() + "\n"

    repairs = []
    for key, issue in vi["issues"].items():
        title, text = whole(issue)
        english = whole(en["issues"][key])[0]
        repairs.append(f"## {title} · {key}\n\n{english}\n\n{text}\n")

    errors = []
    for heading, groups in (
        ("Báo lỗi khi bấm nút hoặc chạy hành động", [("exceptions",)]),
        ("Báo lỗi khi ghép màn", [("config", "error"), ("config", "abort")]),
        ("Báo lỗi trong Cấu hình của màn", [("options", "error")]),
    ):
        errors.append(f"## {heading}\n\n| Mã | Tiếng Việt | English |\n|---|---|---|")
        for group in groups:
            texts, other = vi, en
            for name in group:
                texts, other = texts[name], other[name]
            for key, value in texts.items():
                cells = [
                    clean(x["message"] if isinstance(x, dict) else x)
                    for x in (value, other.get(key, value))
                ]
                errors.append(f"| `{key}` | {cells[0]} | {cells[1]} |")
        errors.append("")

    return {
        "references/bang-sua-chua-lumio.md": page(
            "Mục của Lumio trong Sửa chữa (Repairs)",
            "Home Assistant hiện một mục sửa chữa của Lumio Panel.",
            repairs,
        ),
        "references/bang-loi-lumio.md": page(
            "Câu báo lỗi của Lumio",
            "khách chép lại một dòng báo lỗi của Lumio, "
            "hoặc nhật ký có mã lỗi lumio_panel.",
            errors,
        ),
    }


def contents(folder: str) -> dict[str, bytes]:
    """What an archive holds: one folder, and nothing else. The skill has its name."""
    files = {
        f"{folder}/{path.relative_to(SKILL).as_posix()}": path.read_bytes()
        for path in sorted(SKILL.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }
    entry = f"{folder}/SKILL.md"
    old, new = (f"---\nname: {x}\n".encode() for x in (SKILL.name, folder))
    if not files[entry].startswith(old):
        raise SystemExit(f"SKILL.md must start with name: {SKILL.name}")
    files[entry] = files[entry].replace(old, new, 1)
    return files


def latest() -> str:
    """What installed skills read: the version, the archive's checksum, what is new."""
    source = (SKILL / "scripts/lha/__init__.py").read_text(encoding="utf-8")
    version = re.search(r'^VERSION = "([0-9.]+)"$', source, re.M)[1]
    log = (SKILL / "CHANGELOG.md").read_text(encoding="utf-8")
    news = {}
    for name, text in re.findall(
        r"^## ([0-9.]+) · \S+\n(.*?)(?=^## |\Z)", log, re.M | re.S
    ):
        vi, _, en = text.partition("\nEnglish\n")
        news[name] = {
            key: re.findall(r"^- (.+)$", part, re.M)
            for key, part in (("vi", vi), ("en", en))
        }
    if next(iter(news), None) != version or not all(news[version].values()):
        raise SystemExit(f"CHANGELOG.md must start with {version}, in both languages.")
    checksum = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    data = {"version": version, "sha256": checksum, "news": news}
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def published() -> dict:
    return json.loads(LATEST.read_text(encoding="utf-8")) if LATEST.is_file() else {}


def main() -> None:
    made, before = tables(), published()
    if "--check" in sys.argv[1:]:
        old = [
            name
            for name, text in made.items()
            if (SKILL / name).read_text(encoding="utf-8") != text
        ]
        for path in (FIRST, ARCHIVE):
            packed = {}
            if path.is_file():
                with ZipFile(path) as archive:
                    packed = {name: archive.read(name) for name in archive.namelist()}
            if packed != contents(path.stem):
                old.append(path.name)
        if not old and (
            not LATEST.is_file() or LATEST.read_text(encoding="utf-8") != latest()
        ):
            old.append(LATEST.name)
        if old:
            raise SystemExit(
                f"Out of date: {', '.join(old)}. Run python3 scripts/package_skill.py"
            )
        return

    for name, text in made.items():
        (SKILL / name).write_text(text, encoding="utf-8", newline="\n")
    for path in (FIRST, ARCHIVE):
        with ZipFile(path, "w") as archive:
            for name, data in contents(path.stem).items():
                entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))  # same files, same archive
                entry.external_attr = 0o644 << 16
                archive.writestr(entry, data, ZIP_DEFLATED, 9)
    LATEST.write_text(latest(), encoding="utf-8", newline="\n")
    now = published()
    if before.get("version") == now["version"] and before["sha256"] != now["sha256"]:
        print(f"Changed, but still {now['version']}: customers are not offered it.")


if __name__ == "__main__":
    main()
