"""The homelab around Home Assistant: this computer, its containers, devices on file. Only reads."""

from __future__ import annotations

import ipaddress
import json
import os
import platform
import shutil
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from .core import t


def _run(*command) -> str | None:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def _memory() -> tuple[float, float] | None:
    """(free, total) in GB."""
    try:
        rows = dict(row.split(":", 1) for row in Path("/proc/meminfo").read_text().splitlines())
        free, total = (int(rows[key].split()[0]) / 1048576 for key in ("MemAvailable", "MemTotal"))
    except (OSError, KeyError, ValueError):
        return None
    return free, total


def containers() -> list[dict]:
    """What `docker ps` tells. Empty without Docker or without the right to ask."""
    told = _run("docker", "ps", "--all", "--format", "{{json .}}") if shutil.which("docker") else None
    rows = [json.loads(line) for line in (told or "").splitlines() if line.startswith("{")]
    return [{"name": r.get("Names"), "image": r.get("Image"), "state": r.get("State"), "status": r.get("Status")} for r in rows]


def facts() -> dict:
    disk = shutil.disk_usage(Path.home())
    memory = _memory()
    return {
        "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        "processors": os.cpu_count(),
        "disk_free_gb": round(disk.free / 1e9, 1),
        "disk_total_gb": round(disk.total / 1e9, 1),
        "memory_free_gb": memory and round(memory[0], 1),
        "memory_total_gb": memory and round(memory[1], 1),
        "load": [round(x, 2) for x in os.getloadavg()] if hasattr(os, "getloadavg") else None,
        "containers": containers(),
    }


def problems(item, manual) -> list[dict]:
    """The same kind of list as the checks of Home Assistant."""
    f, found = facts(), []
    if f["disk_free_gb"] < 5 or f["disk_free_gb"] / max(f["disk_total_gb"], 1) < 0.05:
        found.append(item("pc.disk", "warning", t(f"Máy này còn {f['disk_free_gb']} GB trống", f"This machine has {f['disk_free_gb']} GB left"), t("Nếu Home Assistant chạy trên máy này, nó sẽ dừng khi hết chỗ.", "If Home Assistant runs here, it stops when the disk is full."), manual(t("Dọn tệp tạm, ảnh Docker cũ, video cũ.", "Remove temporary files, old Docker images, old videos."))))
    if f["memory_free_gb"] is not None and f["memory_free_gb"] < 0.3:
        found.append(item("pc.memory", "warning", t("Máy này gần hết bộ nhớ", "This machine is nearly out of memory"), t("Hệ thống có thể tự tắt Home Assistant hoặc cơ sở dữ liệu.", "The system may kill Home Assistant or its database."), manual(t("Tắt bớt chương trình, hoặc thêm RAM.", "Close programs, or add memory."))))
    sick = [c for c in f["containers"] if c["state"] == "restarting" or "unhealthy" in (c["status"] or "")]
    if sick:
        found.append(item("pc.containers", "warning", t(f"{len(sick)} container đang lỗi", f"{len(sick)} containers are failing"), t("Chúng khởi động lại liên tục hoặc tự báo không khỏe.", "They keep restarting or report themselves unhealthy."), manual(t("Xem nhật ký từng container, trợ lý có thể đọc giúp bằng docker logs.", "Look at the log of each one; the assistant can read it with docker logs.")), [f"{c['name']}: {c['status']}" for c in sick]))
    stopped = [c for c in f["containers"] if c["state"] == "exited" and not (c["status"] or "").startswith("Exited (0)")]
    if stopped:
        found.append(item("pc.stopped", "info", t(f"{len(stopped)} container đã dừng vì lỗi", f"{len(stopped)} containers stopped with an error"), t("Nếu còn cần thì phải sửa và chạy lại.", "If you still need them, fix and start them."), manual(t("Cho trợ lý biết container nào còn dùng.", "Tell the assistant which ones you still use.")), [f"{c['name']}: {c['status']}" for c in stopped]))
    return found


def silent_devices(h) -> list[str]:
    """Private addresses in the device registry on which nothing answers."""
    places = {}
    for device in h.devices.values():
        parts = urlsplit(device.get("configuration_url") or "")
        try:
            private = ipaddress.ip_address(parts.hostname or "").is_private
            port = parts.port or (443 if parts.scheme == "https" else 80)
        except ValueError:
            continue
        if private and parts.scheme in ("http", "https"):
            places[(parts.hostname, port)] = device.get("name_by_user") or device.get("name")

    def knock(place):
        try:
            socket.create_connection(place, 3).close()
        except ConnectionRefusedError:
            return None  # it is there, only without a page
        except OSError:
            return f"{places[place]} ({place[0]})"
        return None

    with ThreadPoolExecutor(16) as pool:
        return sorted(row for row in pool.map(knock, places) if row)
