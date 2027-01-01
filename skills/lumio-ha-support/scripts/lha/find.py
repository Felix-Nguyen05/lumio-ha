"""Find Home Assistant in the home network."""

from __future__ import annotations

import ipaddress
import json
import socket
import struct
import time
from concurrent.futures import ThreadPoolExecutor

from .core import Problem, clean_url, request

_GROUP = ("224.0.0.251", 5353)
_SERVICE = "_home-assistant._tcp.local"
_GUESSES = ("http://homeassistant.local:8123", "http://homeassistant:8123", "http://localhost:8123")


def identify(url: str, timeout: float = 4, cert=None) -> dict | None:
    """Is there a Home Assistant at this address? Asks only its public pages."""
    try:
        status, page, _ = request(url, path="/manifest.json", timeout=timeout, cert=cert)
        if status != 200:
            return None
        page = page if isinstance(page, dict) else json.loads(page)
        words = f"{page.get('name')} {page.get('short_name')} {page.get('description')}"
        if "home assistant" not in words.lower():
            return None
        # A home that was never set up has nobody to log in yet, and answers 400 here.
        status, _, _ = request(url, path="/auth/providers", timeout=timeout, cert=cert)
    except (OSError, ValueError, AttributeError):
        return None
    return {"url": url, "set_up": status == 200}


def my_addresses() -> list[str]:
    """The addresses of this computer in private networks."""
    found = set()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))  # sends nothing, only picks the network card
            found.add(sock.getsockname()[0])
    except OSError:
        pass
    try:
        found.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    return sorted(
        ip for ip in found if ipaddress.ip_address(ip).is_private and not ip.startswith(("127.", "169.254."))
    )


def _name(data: bytes, at: int) -> tuple[str, int]:
    """A name in a DNS message and where the next field starts."""
    parts, end = [], None
    for _ in range(64):
        size = data[at]
        if size & 0xC0 == 0xC0:  # the rest of the name stands elsewhere
            end = at + 2 if end is None else end
            at = struct.unpack(">H", data[at : at + 2])[0] & 0x3FFF
            continue
        at += 1
        if not size:
            break
        parts.append(data[at : at + size].decode("utf-8", "replace"))
        at += size
    return ".".join(parts), at if end is None else end


def texts(data: bytes) -> dict:
    """The TXT fields of an mDNS answer about Home Assistant."""
    counts = struct.unpack(">6H", data[:12])
    at, found = 12, {}
    for _ in range(counts[2]):
        at = _name(data, at)[1] + 4
    for _ in range(sum(counts[3:])):
        name, at = _name(data, at)
        kind, _, _, size = struct.unpack(">HHIH", data[at : at + 10])
        at += 10
        spot = at
        while kind == 16 and _SERVICE in name and spot < at + size:
            row = data[spot + 1 : spot + 1 + data[spot]].decode("utf-8", "replace")
            key, _, value = row.partition("=")
            found[key] = value
            spot += 1 + data[spot]
        at += size
    return found


def question() -> bytes:
    """An mDNS question for Home Assistant, to be answered to the asker alone."""
    ask = struct.pack(">6H", 0, 0, 1, 0, 0, 0)
    for part in _SERVICE.split("."):
        ask += bytes([len(part)]) + part.encode()
    return ask + b"\0" + struct.pack(">HH", 12, 0x8001)


def by_mdns(seconds: float = 2.5) -> list[dict]:
    """Ask the network who is a Home Assistant, as its own phone app does."""
    socks, found = [], {}
    for ip in my_addresses() or [""]:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind((ip, 0))
            sock.setblocking(False)
            sock.sendto(question(), _GROUP)
            socks.append(sock)
        except OSError:
            sock.close()
    end = time.monotonic() + seconds
    while socks and time.monotonic() < end:
        for sock in socks:
            try:
                data, (ip, _) = sock.recvfrom(9000)
                told = texts(data)
            except (OSError, IndexError, struct.error):
                continue
            if told:
                found[ip] = {
                    "url": told.get("internal_url") or told.get("base_url") or f"http://{ip}:8123",
                    "name": told.get("location_name"),
                    "version": told.get("version"),
                    "ip": ip,
                }
        time.sleep(0.05)
    for sock in socks:
        sock.close()
    return list(found.values())


def _open(ip: str) -> str | None:
    try:
        socket.create_connection((ip, 8123), 0.7).close()
    except OSError:
        return None
    return ip


def _look(url: str) -> dict | None:
    try:
        return identify(clean_url(url))
    except Problem:
        return None


def _ip(url: str) -> str:
    try:
        return socket.gethostbyname(url.split("://")[1].split("/")[0].rsplit(":", 1)[0].strip("[]"))
    except OSError:
        return url


def find(scan: bool) -> list[dict]:
    """Known names and mDNS always; every address of the home network only with `scan`."""
    told = {}
    for row in by_mdns():
        told[row["url"]] = told[f"http://{row['ip']}:8123"] = row
    guesses = [*told, *_GUESSES]
    with ThreadPoolExecutor(64) as pool:
        if scan:
            nets = {ipaddress.ip_network(f"{ip}/24", strict=False) for ip in my_addresses()}
            hosts = [str(host) for net in nets for host in net.hosts()]
            guesses += [f"http://{ip}:8123" for ip in pool.map(_open, hosts) if ip]
        seen = [row for row in pool.map(_look, dict.fromkeys(guesses)) if row]
    result, known = [], set()
    for row in seen:  # the same home under two names: the first one stays
        ip = _ip(row["url"])
        if ip in known or (ip.startswith("127.") and known & set(my_addresses())):
            continue
        known.add(ip)
        more = told.get(row["url"], {})
        result.append({**row, "name": more.get("name"), "version": more.get("version")})
    return result
