"""The cable between this computer and a Lumio panel: Google's ADB program and the few things said through it.

Nothing here writes a ROM or a partition, wipes data, installs or removes an app. Those commands are
simply not in this file. Changing the firmware is the work of LumioFlasher."""

from __future__ import annotations

import hashlib
import io
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from .core import HOME, Problem, load, save, t
from .update import _UNREACHABLE, _get

PLACE = HOME / "adb"  # Google's program, when this tool brought it
STORE = "https://dl.google.com/android/repository/"  # the folder Android Studio itself downloads from
TERMS = "https://developer.android.com/studio/terms"
DRIVER = "https://developer.android.com/studio/run/win-usb"
STATE = "cable.json"
PORT = 5037
_EXE = "adb.exe" if os.name == "nt" else "adb"
_QUIET = {"creationflags": 0x08000000} if os.name == "nt" else {}  # no black window on Windows
_HOST = {"Windows": "windows", "Darwin": "macosx", "Linux": "linux"}


def _key() -> Path:
    return Path.home() / ".android" / "adbkey"


# ---- the program ----


def program() -> Path | None:
    """ADB on this computer: ours, or the one the customer already has."""
    sdk = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"), Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Android/Sdk", Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk", "/usr/lib/android-sdk"]
    places = [PLACE / "platform-tools" / _EXE, *(Path(folder) / "platform-tools" / _EXE for folder in sdk if folder)]
    if path := shutil.which("adb"):
        if Path(path).resolve().parent != Path.cwd().resolve():  # Windows looks in the current folder first
            places.insert(1, Path(path).resolve())
    return next((p for p in places if p.is_file()), None)


def on_offer() -> dict:
    """What Google has now: version, size and checksum, as Google states them."""
    system = platform.system()
    if system not in _HOST or system == "Linux" and platform.machine().lower() not in ("x86_64", "amd64"):
        raise Problem("no_adb_here", t("Google không có ADB cho loại máy tính này. Trên Raspberry Pi, Debian, Ubuntu: nhờ khách chạy sudo apt install adb rồi làm lại.", "Google has no ADB for this kind of computer. On a Raspberry Pi, Debian or Ubuntu: ask the customer to run sudo apt install adb, then try again."))
    try:
        root = ET.fromstring(_get(f"{STORE}repository2-3.xml", 30))
        pack = next(p for p in root.iter("remotePackage") if p.get("path") == "platform-tools" and p.find("channelRef").get("ref") == "channel-0")
        row = next(a for a in pack.iter("archive") if a.findtext("host-os") == _HOST[system]).find("complete")
        offer = {"version": ".".join(pack.findtext(f"revision/{part}") for part in ("major", "minor", "micro")), "size": int(row.findtext("size")), "sha1": row.findtext("checksum"), "url": STORE + row.findtext("url")}
        if not re.fullmatch(r"platform-tools[\w.-]+\.zip", row.findtext("url")) or not re.fullmatch(r"[0-9a-f]{40}", offer["sha1"]):
            raise ValueError("odd entry")
    except (*_UNREACHABLE, ET.ParseError, StopIteration, AttributeError) as err:
        raise Problem("no_download", t("Chưa hỏi được Google về bộ ADB. Kiểm Internet của máy tính này rồi thử lại.", "Could not ask Google about ADB. Check the Internet of this computer and try again."), detail=str(err)[:120]) from err
    return offer


def install(offer: dict) -> Path:
    """Into a folder of this tool only. No administrator, nothing in PATH."""
    new = PLACE.with_name("adb-new")
    shutil.rmtree(new, ignore_errors=True)
    try:
        data = _get(offer["url"], 120)
        if len(data) != offer["size"] or hashlib.sha1(data).hexdigest() != offer["sha1"]:  # noqa: S324 - the sum Google publishes
            raise ValueError("checksum")
        with zipfile.ZipFile(io.BytesIO(data)) as pack:
            rows = [row for row in pack.infolist() if not row.is_dir()]
            if sum(row.file_size for row in rows) > 300_000_000:
                raise ValueError("too large")
            for row in rows:
                parts = row.filename.split("/")
                if parts[0] != "platform-tools" or any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts) or (row.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError(f"bad name {row.filename!r}")
                path = new.joinpath(*parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(pack.read(row))
                path.chmod(0o755 if (row.external_attr >> 16) & 0o100 else 0o644)
        subprocess.run([str(new / "platform-tools" / _EXE), "version"], capture_output=True, timeout=30, check=True, **_QUIET)
    except (*_UNREACHABLE, zipfile.BadZipFile, subprocess.SubprocessError) as err:
        shutil.rmtree(new, ignore_errors=True)
        raise Problem("bad_download", t("Bộ ADB tải về chưa dùng được nên tôi đã bỏ đi. Thử lại sau ít phút, hoặc xem phần mềm diệt virus có chặn không.", "The ADB download is not usable, so I dropped it. Try again in a few minutes, or see whether an antivirus program blocked it."), detail=str(err)[:120]) from err
    shutil.rmtree(PLACE, ignore_errors=True)
    new.rename(PLACE)
    return program()


def remove() -> list:
    """What this tool brought goes away again. Returns what went."""
    state, gone = load(STATE) or {}, []
    if (PLACE / "platform-tools" / _EXE).exists():
        if state.get("server"):
            _call([str(PLACE / "platform-tools" / _EXE), "kill-server"], 15)
            time.sleep(1)
        shutil.rmtree(PLACE, ignore_errors=True)
        if PLACE.exists():  # Windows keeps the file of a running program
            raise Problem("still_used", t("Chưa gỡ hết được vì bộ ADB đang chạy. Đóng chương trình đang nối với màn rồi thử lại.", "ADB is still running, so it could not be removed completely. Close the program that talks to the panel and try again."))
        gone.append("adb")
    if state.get("made_key"):  # the panel asks for its PIN again
        for path in (_key(), _key().with_name("adbkey.pub")):
            path.unlink(missing_ok=True)
        gone.append("key")
    save(STATE, {})
    return gone


def _call(command: list, seconds: float, given: bytes | None = None, out: int = subprocess.PIPE) -> bytes:
    try:
        return subprocess.run(command, input=given, stdout=out, stderr=subprocess.STDOUT, timeout=seconds, check=False, **({"stdin": subprocess.DEVNULL} if given is None else {}), **_QUIET).stdout
    except subprocess.TimeoutExpired as err:
        raise Problem("cable_slow", t("Màn không trả lời kịp qua cáp. Rút ra cắm lại rồi thử lần nữa.", "The panel did not answer in time over the cable. Unplug it, plug it in again and retry.")) from err
    except OSError as err:
        raise Problem("adb_broken", t("Bộ ADB trên máy tính này không chạy được. Xem phần mềm diệt virus có chặn không, rồi thử lại.", "ADB does not run on this computer. See whether an antivirus program blocks it, then try again."), detail=str(err)[:120]) from err


def serving() -> bool:
    """An ADB server runs already: Android Studio, LumioFlasher or an earlier try."""
    try:
        socket.create_connection(("127.0.0.1", PORT), 0.5).close()
    except OSError:
        return False
    return True


# ---- is something plugged in ----


def plugged() -> str | None:
    """What the computer itself says: "ready", "driver" (Windows has none for it), "no", or None when it cannot tell."""
    system = platform.system()
    if system == "Linux":
        root = Path("/sys/bus/usb/devices")
        if not root.is_dir():
            return None
        for face in root.glob("*:*"):
            try:
                kind = [(face / f"bInterface{name}").read_text().strip().lower() for name in ("Class", "SubClass", "Protocol")]
            except OSError:
                continue
            if kind == ["ff", "42", "01"]:
                return "ready"
        return "no"
    if system == "Windows":
        shell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / r"System32\WindowsPowerShell\v1.0\powershell.exe"
        ask = "Get-PnpDevice -PresentOnly | Where-Object { $_.CompatibleID -match 'Class_FF&SubClass_42&Prot_01' } | ForEach-Object { 'adb=' + $_.Status }"
        command = [str(shell), "-NoProfile", "-NonInteractive", "-Command", ask]
    elif system == "Darwin":
        command = ["/usr/sbin/ioreg", "-r", "-c", "IOUSBHostInterface", "-l", "-w0"]
    else:
        return None
    try:
        told = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=40, check=False, **_QUIET)
    except (OSError, subprocess.SubprocessError):
        return None
    if told.returncode:
        return None
    if system == "Darwin":
        return "ready" if re.search(r'"bInterfaceSubClass" = 66\b', told.stdout) else "no"
    rows = re.findall(r"adb=(\w+)", told.stdout)
    return "no" if not rows else "ready" if "OK" in rows else "driver"


# ---- the panel ----


class Cable:
    """One Lumio panel at the other end."""

    def __init__(self):
        self.exe, self.serial = program(), None
        if not self.exe:
            raise Problem("no_adb", t("Máy tính này chưa có bộ ADB.", "This computer has no ADB yet."))

    def __enter__(self):
        state = load(STATE) or {}
        if not serving():
            if not _key().exists():
                state["made_key"] = True
            save(STATE, {**state, "server": True})
            # Never with a pipe: on Windows the server would hold it open and this call would not end.
            _call([str(self.exe), "start-server"], 40, out=subprocess.DEVNULL)
        elif state.get("server"):
            save(STATE, {**state, "server": False})  # somebody else's by now
            state["server"] = False
        return self

    def __exit__(self, *_):
        state = load(STATE) or {}
        if state.get("server"):  # leave nothing running that was not running before
            try:
                _call([str(self.exe), "kill-server"], 15)
            except Problem:
                pass
            save(STATE, {**state, "server": False})

    def rows(self) -> list:
        """[(serial, state)] of everything on a cable, phones too."""
        told = _call([str(self.exe), "devices"], 30).decode("utf-8", "replace")
        return [(row.split()[0], "no permissions" if "no permissions" in row else row.split()[1]) for row in told.split("List of devices attached", 1)[-1].splitlines() if len(row.split()) > 1 and not row.startswith("*")]

    def _lumio(self, serial: str) -> bool:
        return bool(_call([str(self.exe), "-s", serial, "exec-out", "getprop ro.lumio.rom.version"], 20).strip())

    def find(self, tell, seconds: float = 300) -> None:
        """Wait for the panel, and for its owner to enter the PIN on it. tell(key) says what is missing."""
        end, said, asked = time.monotonic() + seconds, None, time.monotonic()
        early = time.monotonic() + 20
        while True:
            rows = self.rows()
            ready = [serial for serial, state in rows if state == "device" and self._lumio(serial)]
            ready = [serial for serial in ready if ":" not in serial] or ready  # address:port is a panel over Wi-Fi, often the same one
            if len(ready) > 1:
                raise Problem("two_panels", t("Đang cắm hai màn Lumio. Hãy rút bớt, để lại đúng một màn cần xem.", "Two Lumio panels are plugged in. Unplug one and keep the one to look at."))
            if ready:
                self.serial = ready[0]
                return
            states = {state for _, state in rows}
            now = "pin" if "unauthorized" in states else "rights" if "no permissions" in states else "wait" if states & {"offline", "authorizing", "connecting"} else "other" if states else None
            if now is None and time.monotonic() > early:
                now = {"ready": "held", "driver": "driver"}.get(plugged(), "cable")
            if time.monotonic() - asked > {"pin": 75, "wait": 15}.get(now, seconds):  # the question on the panel closes after a minute
                _call([str(self.exe), "reconnect", "offline"], 20)
                asked = time.monotonic()
            if now and now != said:
                tell(now)
                said, asked = now, time.monotonic()
            if now in ("rights", "driver", "other", "held") and time.monotonic() > early or time.monotonic() > end:
                raise Problem(f"cable_{now or 'cable'}", *_missing(now))
            time.sleep(2)

    def run(self, script: str, seconds: float = 40) -> str:
        """A command on the panel. Android 6 gives no exit code, so the answer is read."""
        return _call([str(self.exe), "-s", self.serial, "exec-out", script], seconds).decode("utf-8", "replace").replace("\r\n", "\n")

    def whisper(self, script: str, seconds: float = 30) -> None:
        """The same, but not on the command line of this computer, where others could read it."""
        mark = "/data/local/tmp/lumio-done"
        self.run(f"rm -f {mark}", 20)
        # In braces: the panel reads all of it before the first command could eat the rest as its input.
        _call([str(self.exe), "-s", self.serial, "exec-in", "sh"], seconds, f"{{ {script}\necho 1 > {mark}; }} </dev/null >/dev/null 2>&1\n".encode("ascii"))
        end = time.monotonic() + seconds
        while "1" not in self.run(f"cat {mark} 2>/dev/null && rm -f {mark}", 20):
            if time.monotonic() > end:
                raise Problem("cable_slow", t("Màn không làm xong kịp. Rút cáp ra cắm lại rồi thử lần nữa.", "The panel did not finish in time. Unplug the cable, plug it in again and retry."))
            time.sleep(0.5)

    def picture(self) -> bytes | None:
        data = _call([str(self.exe), "-s", self.serial, "exec-out", "screencap -p"], 60)
        start = data.find(b"\x89PNG")
        return data[start:] if start >= 0 and len(data) > 8000 else None  # smaller: one single colour, the screen is off or hides a PIN

    def push(self, path: Path, target: str) -> None:
        told = _call([str(self.exe), "-s", self.serial, "push", str(path), target], 120).decode("utf-8", "replace")
        size = self.run(f"ls -l {target}", 20)
        if str(path.stat().st_size) not in size.split():
            raise Problem("not_copied", t(f"Không chép được {path.name} sang màn.", f"{path.name} could not be copied to the panel."), detail=told[-160:])

    def reboot(self) -> bool:
        """Restart and wait until it is up. True: it came back in time."""
        _call([str(self.exe), "-s", self.serial, "reboot"], 30)
        time.sleep(15)
        end = time.monotonic() + 300
        while time.monotonic() < end:
            state = dict(self.rows()).get(self.serial)
            if state == "device" and "1" in self.run("getprop sys.boot_completed", 20):
                return True
            if state == "offline":  # half a connection from before the restart
                _call([str(self.exe), "reconnect", "offline"], 20)
            time.sleep(4)
        return False


def _missing(now: str | None) -> tuple:
    return {
        "pin": (t("Màn chưa cho máy tính này vào: cần nhập PIN Cài đặt ngay trên màn. Màn báo chưa có PIN thì làm xong cài đặt lần đầu, hoặc đặt PIN trong Cài đặt của màn, rồi cắm lại cáp.", "The panel did not let this computer in: its Settings PIN has to be entered on the panel. If the panel says it has no PIN, finish its first setup or set a PIN in its Settings, then plug the cable in again."),),
        "rights": (t("Linux chưa cho tài khoản này dùng cổng USB của màn. Nhờ khách chạy: sudo apt install android-sdk-platform-tools-common && sudo usermod -aG plugdev $USER, rồi đăng xuất, đăng nhập lại và cắm lại cáp.", "Linux does not let this account use the panel's USB port. Ask the customer to run: sudo apt install android-sdk-platform-tools-common && sudo usermod -aG plugdev $USER, then sign out and in again and replug the cable."),),
        "driver": (t(f"Windows thấy màn nhưng chưa có trình điều khiển. Mở Cài đặt › Windows Update › Tùy chọn nâng cao › Bản cập nhật tùy chọn, cài mục trình điều khiển nếu có, rồi cắm lại. Không có thì làm theo trang của Google: {DRIVER}", f"Windows sees the panel but has no driver for it. Open Settings › Windows Update › Advanced options › Optional updates, install the driver if one is listed, then plug in again. If there is none, follow Google's page: {DRIVER}"),),
        "other": (t("Thiết bị đang cắm không phải màn chạy ROM Lumio, nên tôi không đụng vào. Hãy cắm màn Lumio.", "What is plugged in does not run the Lumio firmware, so I leave it alone. Plug in the Lumio panel."),),
        "held": (t("Máy tính thấy màn nhưng một chương trình khác đang giữ cáp. Đóng LumioFlasher, Android Studio, trang web đang nối thiết bị, rồi cắm lại.", "The computer sees the panel but another program holds the cable. Close LumioFlasher, Android Studio or a web page connected to it, then plug in again."),),
    }.get(now, (t("Máy tính chưa thấy màn. Dùng cáp USB-C truyền được dữ liệu (nhiều cáp sạc không truyền), cắm thẳng vào máy tính, màn đang bật và đã vào tới màn chính.", "The computer does not see the panel. Use a USB-C cable that carries data (many charging cables do not), plug it straight into the computer, and have the panel on and past its start screen."),))


def where_am_i() -> None:
    """The cable has to end at this very computer."""
    if "WSL_DISTRO_NAME" in os.environ:
        raise Problem("wsl", t("Trợ lý đang chạy trong WSL, chỗ đó không thấy cổng USB. Hãy mở trợ lý ngay trên Windows rồi gọi lại.", "The assistant runs inside WSL, which does not see the USB ports. Start the assistant in Windows itself and ask again."))
    if sys.platform.startswith("linux") and Path("/.dockerenv").exists() and not Path("/dev/bus/usb").exists():
        raise Problem("container", t("Trợ lý đang chạy trong hộp riêng, không thấy cổng USB. Hãy dùng trợ lý ngay trên máy tính có cắm cáp.", "The assistant runs inside a container without USB. Use an assistant on the computer the cable is plugged into."))
