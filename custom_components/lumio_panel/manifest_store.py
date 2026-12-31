# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Read Lumio firmware metadata from a local per-channel store."""

import json
import ntpath
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .const import CORE_CODES, FIRMWARE_CHANNELS, ROM_CHANNELS


def channel_path(root: Path, channel: str) -> Path:
    if channel not in FIRMWARE_CHANNELS:
        raise ValueError("invalid_channel")
    directory = root.resolve() / channel
    if directory.resolve() != directory:
        raise ValueError("redirected_firmware_path")
    return directory


def child_path(directory: Path, name: str) -> Path:
    """Validate the name before using it either for staging or serving."""
    if (
        not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z0-9._-]+", name)
        or ".." in name
        or name.endswith(".")
        or ntpath.isreserved(name)
    ):
        raise ValueError("invalid_firmware_name")
    # Anchor the trusted root first. Neither the channel nor the requested file
    # may redirect the caller to a different location via a symlink or junction.
    path = directory / name
    if path.resolve() != path:
        raise ValueError("redirected_firmware_path")
    return path


def _published_directory(root: Path, channel: str, source: str | None) -> Path:
    directory = channel_path(root, channel)
    if source is None:
        # Older callers specify only a channel. Never pick between two releases.
        published: list[Path] = []
        for repo in ("mirror", "private"):
            scoped = child_path(directory, repo)
            if child_path(scoped, ".current").is_file():
                published.append(scoped)
        if len(published) > 1:
            raise ValueError("ambiguous_firmware_source")
        return published[0] if published else directory
    if source not in ("mirror", "private"):
        raise ValueError("invalid_firmware_source")
    scoped = child_path(directory, source)
    if (
        source == "mirror"
        and not child_path(scoped, ".current").exists()
        and not child_path(directory, ".current").exists()
    ):
        # A manually provisioned flat cache is the original default source.
        # Previously downloaded generations lack provenance and need a refresh.
        return directory
    return scoped


def file_path(root: Path, channel: str, name: str, source: str | None = None) -> Path:
    """Resolve one published snapshot. Existing flat caches remain readable."""
    directory = _published_directory(root, channel, source)
    try:
        generation = child_path(directory, ".current").read_text(encoding="ascii")
    except FileNotFoundError:
        return child_path(directory, name)
    if not re.fullmatch(r"release-[a-f0-9]{32}", generation):
        raise ValueError("invalid_firmware_snapshot")
    return child_path(child_path(directory, generation), name)


def release_root(roots: Sequence[Path], channel: str, source: str | None) -> Path:
    """The first root with a release: a download hides what was copied in by hand.

    Manifest, signature and files all come from that one root.
    """
    for root in roots:
        if file_path(root, channel, "manifest.json", source).is_file():
            return root
    return roots[-1]


def _reject_json_constant(_: str) -> None:
    """The JSON specification excludes NaN and infinities."""
    raise ValueError("invalid_json_number")


def latest(
    root: Path, channel: str, source: str | None = None
) -> dict[str, Any] | None:
    """Read a schema-1 manifest. The panel verifies its signature separately."""
    return read_manifest(file_path(root, channel, "manifest.json", source))


def read_manifest(path: Path) -> dict[str, Any] | None:
    try:
        if not path.is_file():
            return None
        with path.open(encoding="utf-8") as stream:
            manifest = json.load(stream, parse_constant=_reject_json_constant)
    except OSError, ValueError, RecursionError:
        return None
    if not isinstance(manifest, dict):
        return None
    schema = manifest.get("schema")
    if type(schema) is not int or schema != 1:
        return None
    items = manifest.get("artifacts")
    if isinstance(items, list) and not all(valid_boards(item) for item in items):
        return None
    return manifest


def valid_boards(item: Any) -> bool:
    """C-041: Core refuses the whole manifest (BAD_MANIFEST) for one bad list."""
    if not isinstance(item, dict) or "boards" not in item:
        return True
    boards = item["boards"]
    return (
        item.get("kind") == "app"
        and isinstance(boards, list)
        and bool(boards)
        and all(f"rom-{board}" in ROM_CHANNELS for board in boards)
        and len(set(boards)) == len(boards)
    )


def package(manifest: dict[str, Any], pkg_id: str) -> dict[str, Any] | None:
    """Find the first package matching its Android package ID."""
    if "artifacts" in manifest:
        packages, key = manifest["artifacts"], "package"
    else:
        packages, key = manifest.get("packages"), "id"
    if isinstance(packages, list):
        for entry in packages:
            if isinstance(entry, dict) and entry.get(key) == pkg_id:
                return entry
    return None


def held_back(item: dict[str, Any]) -> bool:
    """Rollout 0: Core refuses it on every panel. No rollout means 100, as in Core."""
    return bool(item.get("rollout", 100) == 0)


def needs_newer_core(item: dict[str, Any], core_version: str | None) -> bool:
    """Core refuses the file. A Core we do not know decides itself."""
    needed = item.get("min_updater")
    if type(needed) is not int:
        needed = 0
    return needed > CORE_CODES.get(core_version or "", needed)


def valid_offline_voice(pack_id: object) -> bool:
    return isinstance(pack_id, str) and bool(
        re.fullmatch("lumio-voice-[a-z0-9-]{1,52}", pack_id)
    )


def voice_pack(item: object) -> bool:
    """A PLAN-044 voice pack row, as Core accepts it (no APK signer)."""
    return (
        isinstance(item, dict)
        and item.get("kind") == "voice"
        and valid_offline_voice(item.get("package"))
        and item.get("signer_cert_sha256") == ""
    )


def voice_packs(manifest: dict[str, Any] | None) -> list[dict[str, Any]]:
    manifest = manifest or {}
    items = manifest.get("artifacts")
    if manifest.get("channel") != "voice" or not isinstance(items, list):
        return []
    return [item for item in items if voice_pack(item)]


def rom_artifact(manifest: dict[str, Any]) -> dict[str, Any] | None:
    """Match Core's single ROM target by kind, independent of its package ID."""
    items = manifest.get("artifacts")
    channel = manifest.get("channel")
    if channel not in ROM_CHANNELS or not isinstance(items, list):
        return None
    targets = [
        item for item in items if isinstance(item, dict) and item.get("kind") == "rom"
    ]
    if len(targets) != 1:
        return None
    target = targets[0]
    # PLAN-074 B4: board is required and names the channel (rom-j3 → j3), as in
    # Core's Manifest.parseRom; Core then checks it against the device.
    if (
        all(
            isinstance(target.get(key), str) and target[key]
            for key in ("versionName", "model", "chip")
        )
        and isinstance(target.get("notes"), str)
        and channel == f"rom-{target.get('board')}"
    ):
        return target
    return None
