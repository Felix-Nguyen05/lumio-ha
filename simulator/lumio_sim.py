# SPDX-License-Identifier: Apache-2.0
"""Standalone Lumio Link v1 panel simulator with an offline MQTT dump."""

import argparse
import asyncio
import base64
import hashlib
import hmac
import importlib.util
import json
import math
import os
import re
import secrets
import socket
import ssl
import sys
import time
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from tempfile import NamedTemporaryFile

import aiohttp
import ifaddr
from aiohttp import web
from cryptography import x509
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.x509.oid import NameOID
from zeroconf import IPVersion, ServiceInfo
from zeroconf.asyncio import AsyncZeroconf

MODEL = "Lumio Panel"
SERVICE = "_lumio-panel._tcp.local."
FRAME_LIMIT = 65536
PAIR_LIFETIME = 600
ATTEMPT_LIMIT = 5
PING_INTERVAL = 15
PONG_TIMEOUT = 10
MAX_BRIGHTNESS = 255
PACKAGES = {"app": "vn.lumio.panel", "core": "vn.lumio.updater"}
EVENTS = {
    "paired_with",
    "pin_failed",
    "update_installed",
    "update_rolled_back",
    "wifi_change",
    "wifi_applied",
    "wifi_reverted",
}
WS_CLOCK_SKEW = 30
CONTROL_COMMANDS = (
    "ha_credentials",
    "config",
    "sync_templates",
    "speak",
    "set_wifi",
    "settings_visible",
    "edit_visible",
    "set_pin",
    "reset_pin",
    "kiosk",
    "message",
)
WIFI_ANSWERS = ("accept", "decline", "timeout")
WIFI_RECONNECT = ("ok", "fail")
WIFI_CONFIRM_SECONDS = 30
WIFI_RECONNECT_SECONDS = 90
MQTT_DEMO_ID = "demo1234"
CAP_SAVER = "saver_config"
CAP_SAVER_CLOCK = "saver_clock"  # C-019 1.1
CAP_VOICE_TURN_ON = "voice_turn_on"  # C-045
CAP_LIVE = "live"  # C-076, also the key in voice_config
CAP_MAINTENANCE = "maintenance"  # C-046, the command and the state key
CAP_HOME = "ha_home"  # C-018: ha_credentials may carry the home's id (app 1.2.0)
MAINTENANCE_OFF = {"on": False, "reason": None, "until": None, "since": None}
CAP_CARD_TAP = "card_tap"  # C-053, also the state key
CAP_CALL = "calls"  # C-059, of the same app
CAP_CARD_LOOK = "card_look"  # C-073, also the state key
SELF_TEST = "self_test"  # C-062, a state key only
CAP_SCREENSHOT = "screenshot"  # C-063, of the same app
SCREENSHOT = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
)
# As the app sends it: kinds of card, what belongs to them, and single cards.
CARD_TAP = {
    "groups": [
        {"id": "switch", "open": True, "domains": ["switch", "input_boolean"]},
        {"id": "light", "open": True, "domains": ["light"]},
        {"id": "cover", "open": True, "domains": ["cover", "lock", "valve"]},
        {
            "id": "climate",
            "open": True,
            "domains": ["climate", "fan", "humidifier", "water_heater"],
        },
        {"id": "media", "open": True, "domains": ["media_player"]},
        {"id": "watch", "open": True, "domains": ["alarm_control_panel", "camera"]},
        {"id": "sensor", "open": True, "domains": ["sensor", "binary_sensor"]},
        {
            "id": "info",
            "open": True,
            "domains": [],
            "widgets": ["lumio_house", "energy_"],
        },
        {"id": "other", "open": True, "domains": ["input_number", "vacuum"]},
    ],
    "cards": {},
}
# C-073, some of the kinds the app sends.
CARD_LOOK = {
    "kinds": [
        {
            "domains": ["light"],
            "has": ["name"],
            "rows": ["brightness", "kelvin", "colour", "levels", "effect"],
        },
        {
            "domains": ["climate"],
            "has": ["name", "number"],
            "rows": ["target", "mode", "blow", "vane", "vane_side", "humidity"],
        },
        {
            "domains": ["switch", "input_boolean"],
            "has": ["name", "color", "picture"],
            "hide": ["picture", "note", "power"],
        },
        {
            "domains": ["sensor"],
            "has": ["name", "color", "decimals"],
            "hide": ["picture", "note", "chart"],
        },
        {"widgets": ["clock"], "has": [], "hide": ["date", "lunar", "scenes"]},
    ],
    "pictures": ["switch", "outlet", "lamp", "fan", "kettle"],
    "cards": {},
}


def _load_saver_config():
    # Same pure module the integration uses (C-019), loaded by path: no HA import.
    path = Path(__file__).resolve().parents[1] / "custom_components/lumio_panel"
    spec = importlib.util.spec_from_file_location(
        "lumio_sim_saver_config", path / "saver_config.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


saver_config = _load_saver_config()
CAP_ACCENT = "accent"
CAP_WALLPAPER = "wallpaper"  # LM-2612-0304, panel 0.5.6
WALLPAPER_TYPES = ("default", "color", "image", "album", "saver")
WALLPAPER_DEFAULT = {
    "type": "default",
    "color": "#1A1E25",
    "image": None,
    "images": [],
    "blur": 0,
    "dim": 0,
}
ACCENT_LIMIT = 100  # shade and tone range is -100..100
# C-020 base colours. The sim skips the OKLCH maths and rails: it reports the
# base colour for every shade/tone (the panel's Java does the real maths).
ACCENT_BASE = {
    "red": "#FF5A5F",
    "coral": "#FF7A66",
    "copper": "#D9935F",
    "orange": "#FF9A4D",
    "amber": "#FFB547",
    "lime": "#D4D64A",
    "sprout": "#A6DB5C",
    "green": "#6FCE78",
    "teal": "#3DD6A8",
    "sky": "#4CC9E8",
    "blue": "#6EBDFF",
    "indigo": "#8C9CFF",
    "violet": "#8777F9",
    "orchid": "#D77BEA",
    "rose": "#FF6FA3",
    "silver": "#D6DAE0",
}


def sim_accent(accent_id, shade=0, tone=0):
    second = "#FF8438" if accent_id == "amber" else ACCENT_BASE[accent_id]
    return {
        "id": accent_id,
        "shade": shade,
        "tone": tone,
        "color": ACCENT_BASE[accent_id],
        "second": second,
        "on_accent": "#1A1206",
    }


def discovery_addresses(host):
    if host != "0.0.0.0":
        return [socket.gethostbyname(host)]
    addresses = []
    for adapter in ifaddr.get_adapters():
        for address in adapter.ips:
            ip = address.ip
            if not address.is_IPv4 or ip.startswith("127.") or ip in addresses:
                continue
            # Windows may still enumerate addresses of disconnected adapters.
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                try:
                    probe.bind((ip, 0))
                except OSError:
                    continue
            addresses.append(ip)
    return addresses or ["127.0.0.1"]


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64url(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z0-9_-]+", value):
        raise ValueError("Invalid base64url")
    raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    if b64url(raw) != value:
        raise ValueError("Invalid base64url")
    return raw


class SignedSocket(web.WebSocketResponse):
    """Simulator reference profile for WS. Every application message is a JWS."""

    header = b64url(b'{"alg":"HS256"}')

    def __init__(self, key, client_nonce, nonce):
        super().__init__(max_msg_size=FRAME_LIMIT + 1, compress=False)
        self.key = key
        self.client_nonce, self.nonce = client_nonce, nonce
        self.sent = self.received = 0
        salt = unb64url(client_nonce) + unb64url(nonce)
        field_key = HKDF(hashes.SHA256(), 32, salt, b"Lumio Link v1 control").derive(
            key
        )
        self._field_cipher = AESGCM(field_key)

    def decrypt_field(self, cmd, field, envelope):
        if not isinstance(envelope, dict) or envelope.keys() != {"nonce", "ciphertext"}:
            raise ValueError("Invalid field envelope")
        nonce = unb64url(envelope["nonce"])
        if nonce != self.received.to_bytes(12, "big"):
            raise ValueError("Field nonce differs from frame sequence")
        data = self._field_cipher.decrypt(
            nonce, unb64url(envelope["ciphertext"]), f"{cmd}.{field}".encode("ascii")
        )
        return data.decode("utf-8")

    def signature(self, payload):
        data = f"{self.header}.{payload}".encode("ascii")
        return b64url(hmac.digest(self.key, data, "sha256"))

    async def send_json(self, data):
        claims = {
            "from": "panel",
            "nonce": self.nonce,
            "client_nonce": self.client_nonce,
            "iat": int(time.time()),
            "seq": self.sent + 1,
            "message": data,
        }
        payload = b64url(json.dumps(claims, separators=(",", ":")).encode())
        frame = json.dumps(
            dict(
                protected=self.header,
                payload=payload,
                signature=self.signature(payload),
            ),
            separators=(",", ":"),
        )
        if len(frame) > FRAME_LIMIT:
            await self.close(code=1009)
            return
        self.sent += 1
        await self.send_str(frame)

    def verify(self, frame):
        if set(frame) != {"protected", "payload", "signature"} or (
            frame["protected"] != self.header
        ):
            raise ValueError("Invalid signed envelope")
        payload = frame["payload"]
        raw = unb64url(payload)
        signature = frame["signature"]
        if (
            not isinstance(signature, str)
            or not signature.isascii()
            or (not hmac.compare_digest(self.signature(payload), signature))
        ):
            raise ValueError("Invalid signature")
        claims = json.loads(raw.decode("utf-8"))
        if not isinstance(claims, dict) or not (
            claims.get("from") == "client"
            and claims.get("client_nonce") == self.client_nonce
            and claims.get("nonce") == self.nonce
            and type(claims.get("seq")) is int
            and claims["seq"] == self.received + 1
            and type(claims.get("iat")) is int
            and abs(claims["iat"] - int(time.time())) <= WS_CLOCK_SKEW
            and isinstance(claims.get("message"), dict)
        ):
            raise ValueError("Invalid session, sequence, timestamp or message")
        self.received += 1
        return claims["message"]


def atomic_write(path, content):
    staged = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".sim-", delete=False) as tmp:
            staged = Path(tmp.name)
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
        staged.replace(path)
    finally:
        if staged:
            staged.unlink(missing_ok=True)


def tls_identity(folder, device_id, paired):
    key_path, cert_path = folder / ".sim-key.pem", folder / ".sim-cert.pem"
    if not cert_path.exists():
        if paired:
            raise ValueError("Missing pinned simulator certificate")
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, device_id)])
        now = datetime.now(UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1))
            .not_valid_after(now + timedelta(days=3650))
            .sign(key, hashes.SHA256())
        )
        atomic_write(
            key_path,
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
        )
        atomic_write(cert_path, cert.public_bytes(serialization.Encoding.PEM))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_path, key_path)
    der = ssl.PEM_cert_to_DER_cert(cert_path.read_text(encoding="ascii"))
    return context, hashlib.sha256(der).hexdigest()


def display(text):
    """Keep the panel display (including pairing codes) out of redirected logs."""
    if sys.stdout.isatty():
        print("".join(c if c.isprintable() else " " for c in text), flush=True)


class UpdateError(Exception):
    """A public OTA failure code, safe to send over the link."""


def valid_message(args):
    """C-050: {text, from, from_device?}."""
    needed = {"text", "from"}
    return needed <= args.keys() <= {*needed, "from_device"} and all(
        isinstance(value, str) and value.strip() for value in args.values()
    )


def firmware_target(entries, id_field, kind):
    key, value = ("kind", "rom") if kind == "rom" else (id_field, PACKAGES[kind])
    matches = [
        item for item in entries if isinstance(item, dict) and item.get(key) == value
    ]
    if not matches or (kind == "rom" and len(matches) != 1):
        raise UpdateError("PACKAGE")
    return matches[0]


def firmware_entry(manifest, channel, kind, requested):
    if (
        not isinstance(manifest, dict)
        or type(manifest.get("schema")) is not int
        or manifest["schema"] != 1
        or manifest.get("channel") != channel
        # PLAN-074 B4: ROM only from rom-<board> (Core's Manifest.parseRom).
        or (kind == "rom" and channel not in ("rom-j2", "rom-j3", "rom-e1", "rom-h1"))
    ):
        raise UpdateError("MANIFEST")
    # The release tool emits artifacts. The HA manifest contract also defines packages.
    if "artifacts" in manifest:
        entries, id_field = manifest["artifacts"], "package"
    else:
        entries, id_field = manifest.get("packages"), "id"
    if not isinstance(entries, list):
        raise UpdateError("MANIFEST")
    item = firmware_target(entries, id_field, kind)
    version, digest = item["versionName"], item["sha256"]
    if (
        not isinstance(version, str)
        or not version
        or (requested and requested != version)
    ):
        raise UpdateError("VERSION")
    name = item.get("file", item.get("url", ""))
    if isinstance(name, str):
        name = name.removeprefix(f"/api/lumio_panel/files/{channel}/")
    if (
        not isinstance(name, str)
        or not re.fullmatch(r"[A-Za-z0-9._-]+", name)
        or (".." in name or name == ".")
    ):
        raise UpdateError("PACKAGE")
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise UpdateError("BAD_SHA256")
    return name, version, digest


async def fetch_firmware(base, token, channel, kind, requested):
    prefix = f"{base.rstrip('/')}/api/lumio_panel"
    headers = {"Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession(
        headers=headers, timeout=aiohttp.ClientTimeout(total=120)
    ) as http:
        async with http.get(f"{prefix}/manifest/{channel}", allow_redirects=False) as r:
            if r.status != HTTPStatus.OK:
                raise UpdateError("MANIFEST")
            manifest = await r.json()
        name, version, digest = firmware_entry(manifest, channel, kind, requested)
        async with http.get(
            f"{prefix}/files/{channel}/{name}", allow_redirects=False
        ) as r:
            if r.status != HTTPStatus.OK:
                raise UpdateError("DOWNLOAD")
            actual = hashlib.sha256()
            async for chunk in r.content.iter_chunked(65536):
                actual.update(chunk)
        if actual.hexdigest() != digest:
            raise UpdateError("BAD_SHA256")
    return version


def in_range(value, low, high):
    return type(value) is int and low <= value <= high


def valid_config(state, args):
    validators = {
        "theme": state["themes"].__contains__,
        "layout": state["layouts"].__contains__,
        "screensaver_theme": state["screensaver_themes"].__contains__,
        "screensaver": lambda v: type(v) is bool,
        "sfx": lambda v: type(v) is bool,
        "idle_s": lambda v: in_range(v, 15, 3600),
        "volume": lambda v: in_range(v, 0, 100),
        # FB-D: Panel 0.5.6 reports these; tests add them to the state.
        "rail_mic": lambda v: type(v) is bool and "rail_mic" in state,
        "rail_motion": lambda v: type(v) is bool and "rail_motion" in state,
        # C-027: only a panel on a ROM with ro.lumio.rotation_flip=1 reports it.
        "flip_180": lambda v: type(v) is bool and "flip_180" in state,
        # A2: present only when a test adds the camera keys to the state.
        "camera": lambda v: type(v) is bool and "camera" in state,
        "camera_mode": lambda v: v in state.get("camera_modes", ()),
        "camera_light": lambda v: v in state.get("camera_lights", ()),
        "camera_light_level": lambda v: v in state.get("camera_light_levels", ()),
        "camera_fps": lambda v: in_range(v, 1, 5) and "camera_fps" in state,
    }
    return bool(args) and all(
        k in validators and validators[k](v) for k, v in args.items()
    )


def valid_wifi(args):
    ssid, security = args.get("ssid"), args.get("security")
    if (
        not isinstance(ssid, str)
        or not ssid
        or not args.keys() <= {"ssid", "security", "password", "hidden"}
    ):
        return False
    try:
        if not in_range(len(ssid.encode("utf-8")), 1, 32):
            return False
    except UnicodeEncodeError:
        return False
    if type(args.get("hidden", False)) is not bool:
        return False
    if security == "open":
        return "password" not in args
    password = args.get("password")
    return (
        security in ("wpa", "wep")
        and isinstance(password, str)
        and in_range(len(password), 8, 63)
    )


class SimPanel:
    """A single panel identity. Lifecycle, state pushes and events are async."""

    screenshot = SCREENSHOT

    def __init__(  # noqa: PLR0913 -- public simulator interface and test controls
        self,
        host="0.0.0.0",
        port=8766,
        name="Lumio Sim",
        device_id=None,
        advertise=True,
        *,
        state_dir=None,
        speed=1,
        fail_update=None,
        channel="beta",
        reset_pairing=False,
        print_qr_link=False,
        tls=True,
        no_control=False,
        wifi_answer="accept",
        wifi_reconnect="ok",
    ):
        if not math.isfinite(speed) or speed <= 0 or channel not in ("stable", "beta"):
            raise ValueError("Invalid simulator speed or OTA channel")
        if fail_update not in (None, "rolled_back", "BAD_SHA256"):
            raise ValueError("Unknown simulated OTA failure")
        if wifi_answer not in WIFI_ANSWERS or wifi_reconnect not in WIFI_RECONNECT:
            raise ValueError("Unknown simulated WiFi outcome")
        self.host, self.port, self.name = host, port, name
        self.device_id, self.advertise = device_id, advertise
        self.folder = Path(state_dir or Path(__file__).resolve().parent)
        self.speed, self.fail_update, self.channel = speed, fail_update, channel
        self.reset_pairing = reset_pairing
        self.print_qr_link = print_qr_link
        self.ha_credentials = None
        self.voice_config = None  # the last one Home Assistant sent (C-045)
        self.ha_home = True  # False: an app before 1.2.0, which refuses "home"
        self.can_reboot = True  # False: an app before 1.2.2 (C-075)
        self.can_live = True  # False: an app before Gemini Live (C-076)
        self._started = None  # when it last restarted; None: long ago
        self.templates = None
        self._ha_name = "Home Assistant"
        self._qr_secret = self._pair_timer = None
        self.tls = tls
        self.no_control = no_control
        self.hello_extra = {}  # extension fields, e.g. layout_version (tests)
        self.wifi_answer, self.wifi_reconnect = wifi_answer, wifi_reconnect
        self._wifi_task = self._wifi_timer = self._kiosk_task = None
        self._wifi_previous = self._wifi_event = self._pin_hash = None
        self._wifi_stale = set()
        self._ws_key = None
        self._digest = None
        self._code, self._expires, self._attempts = None, 0, 0
        self._clients, self._authenticated = set(), set()
        self._runner = self._site = self._zc = self._service = self._update = None
        self._offline_until = 0
        self.state = dict(
            screen="on",
            brightness=180,
            motion=False,
            battery=90,
            charging=True,
            wifi_rssi=-52,
            ip=host,
            boot_time=None,
            app_version="0.1.0",
            core_version="0.1.0",
            rom_version="0.4.0",
            board="j3",  # PLAN-074 B4: V1s Ver 2; its ROM channel is rom-j3
            update_state="idle",
            update_kind=None,
            update_progress=None,
        )
        if not no_control:
            self.state.update(
                theme="lumio",
                themes=["lumio", "lumio_dark"],
                screensaver=True,
                screensaver_theme="clock",
                screensaver_themes=["clock", "minimal", "glass"],
                saver_config=saver_config.default_config(),
                screensaver_clock="digital",
                screensaver_clocks=list(saver_config.CLOCK_STYLES),
                accent=sim_accent("amber"),
                wallpaper=dict(WALLPAPER_DEFAULT),
                idle_s=60,
                layout="grid",
                layouts=["grid", "rooms"],
                volume=50,
                sfx=True,
                settings_visible=True,
                edit_visible=True,
                pin_set=False,
                pin_reset_pending=False,
                kiosk="locked",
                wifi_ssid="Lumio Sim",
            )

    def mqtt_messages(self):
        """Project panel state into the two retained MQTT dump messages."""
        identifier = f"lumio_{self.device_id}"
        base = f"lumio/{self.device_id}"
        state_topic = f"{base}/state"
        select_options = {
            "theme": ("Theme", "themes"),
            "layout": ("Layout", "layouts"),
            "screensaver_theme": ("Screensaver style", "screensaver_themes"),
        }
        numbers = {
            "volume": ("Volume", 0, 100, "%"),
            "idle_s": ("Idle timeout", 15, 3600, "s"),
        }
        components = {
            "temperature": dict(
                platform="sensor",
                name="Device temperature",
                value_template="{{ value_json.temperature_c }}",
                device_class="temperature",
                state_class="measurement",
                unit_of_measurement="°C",
            ),
            "brightness": dict(
                platform="sensor",
                name="Screen brightness",
                value_template="{{ value_json.brightness }}",
            ),
            "motion": dict(
                platform="binary_sensor",
                name="Motion",
                value_template="{{ 'ON' if value_json.motion else 'OFF' }}",
                device_class="motion",
                payload_on="ON",
                payload_off="OFF",
            ),
            "screen": dict(
                platform="sensor",
                name="Screen state",
                value_template="{{ value_json.screen }}",
                device_class="enum",
                options=["on", "screensaver", "off"],
            ),
            "backlight": dict(
                platform="light",
                name="Backlight",
                schema="json",
                brightness=True,
                brightness_scale=MAX_BRIGHTNESS,
                flash=False,
                transition=False,
                supported_color_modes=["brightness"],
            ),
            "wake": dict(platform="button", name="Wake", payload_press="PRESS"),
            "restart_app": dict(
                platform="button",
                name="Restart app",
                payload_press="PRESS",
                device_class="restart",
            ),
            "notify": dict(platform="notify", name="Display notification"),
            "screensaver": dict(
                platform="switch",
                name="Screensaver",
                value_template="{{ 'ON' if value_json.screensaver else 'OFF' }}",
                payload_on="ON",
                payload_off="OFF",
            ),
        }
        for key, (name, options) in select_options.items():
            components[key] = dict(
                platform="select",
                name=name,
                value_template=f"{{{{ value_json.{key} }}}}",
                options=list(self.state[options]),
            )
        for key, (name, minimum, maximum, unit) in numbers.items():
            components[key] = dict(
                platform="number",
                name=name,
                value_template=f"{{{{ value_json.{key} }}}}",
                min=minimum,
                max=maximum,
                step=1,
                unit_of_measurement=unit,
            )
        for key, component in components.items():
            platform = component["platform"]
            component["unique_id"] = f"{identifier}_{key}"
            if platform not in ("button", "notify"):
                component["state_topic"] = state_topic
            if platform not in ("sensor", "binary_sensor"):
                component.update(command_topic=f"{base}/{key}/set", retain=False)
            if platform in ("light", "select", "number", "switch"):
                component["optimistic"] = False

        version = self.state["app_version"]
        discovery = {
            "device": dict(
                identifiers=[identifier],
                name=self.name,
                manufacturer="Lumio",
                model=MODEL,
                sw_version=version,
            ),
            "origin": dict(name=MODEL, sw_version=version),
            "availability": [
                dict(
                    topic=f"{base}/availability",
                    payload_available="online",
                    payload_not_available="offline",
                )
            ],
            "qos": 1,
            "components": components,
        }
        state_keys = (
            "brightness",
            "motion",
            "screen",
            *select_options,
            *numbers,
            "screensaver",
        )
        state = {key: self.state[key] for key in state_keys}
        state.update(
            temperature_c=None,
            state="OFF" if state["screen"] == "off" else "ON",
        )
        return [
            dict(
                topic=f"homeassistant/device/{identifier}/config",
                qos=1,
                retain=True,
                payload=discovery,
            ),
            dict(topic=state_topic, qos=1, retain=True, payload=state),
        ]

    @property
    def pair_code(self):
        return self._code if time.monotonic() < self._expires else None

    @property
    def qr_secret(self):
        return self._qr_secret if time.monotonic() < self._expires else None

    def _close_pairing(self):
        if self._pair_timer:
            self._pair_timer.cancel()
            self._pair_timer = None
        self._code = self._qr_secret = None

    def _open_pairing(self):
        old = self._code
        self._close_pairing()
        while (code := f"{secrets.randbelow(1000000):06d}") == old:
            pass
        self._code, self._attempts = code, 0
        self._expires = time.monotonic() + PAIR_LIFETIME
        self._qr_secret = secrets.token_urlsafe(16)
        self._pair_timer = asyncio.get_running_loop().call_later(
            PAIR_LIFETIME, self._open_pairing
        )
        display(f"Lumio | Pair / Ghép nối: {code}")
        if self.print_qr_link:
            display(
                "https://my.home-assistant.io/redirect/config_flow_start/"
                f"?domain=lumio_panel&lumio_id={self.device_id}"
                f"&lumio_secret={self._qr_secret}"
            )

    def _save(self, digest):
        data = {"id": self.device_id, "token_hash": digest}
        if not self.tls:
            data.update(
                transport="ws", ws_key_hash=hashlib.sha256(self._ws_key).hexdigest()
            )
        atomic_write(self.folder / ".sim-state.json", json.dumps(data).encode())
        self._digest = digest

    def _identity(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / ".sim-state.json"
        data = json.loads(path.read_bytes()) if path.exists() else {}
        if data and data.get("transport", "wss") != ("wss" if self.tls else "ws"):
            raise ValueError("State directory belongs to another transport")
        saved_id = data.get("id")
        if self.device_id and saved_id and saved_id != self.device_id:
            raise ValueError("State directory belongs to another device ID")
        self.device_id = self.device_id or saved_id or secrets.token_hex(8)
        if not re.fullmatch("[a-z0-9]{8,32}", self.device_id):
            raise ValueError("Invalid device ID")
        digest = data.get("token_hash") if not self.reset_pairing else None
        if digest is not None and not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid simulator pairing state")
        ssl_context = None
        if self.tls:
            ssl_context, self._fingerprint = tls_identity(
                self.folder, self.device_id, digest
            )
        else:
            self._ws_key = self._provision_ws(data)
            digest = hashlib.sha256(self._ws_key).hexdigest()
        self._save(digest)
        self.reset_pairing = False
        return ssl_context

    def _provision_ws(self, data):
        try:
            key = unb64url(os.environ.get("LUMIO_SIM_WS_TOKEN"))
            if len(key) != hashlib.sha256().digest_size:
                raise ValueError
        except ValueError:
            raise ValueError("WS requires a 32-byte out-of-band panel token") from None
        digest = hashlib.sha256(key).hexdigest()
        if (
            data
            and data["ws_key_hash"] == digest
            and (not data.get("token_hash") or self.reset_pairing)
        ):
            raise ValueError("Provide a new WS token to replace the revoked pairing")
        if (
            data.get("token_hash")
            and data["token_hash"] != digest
            and not self.reset_pairing
        ):
            raise ValueError("WS token differs from the provisioned pairing")
        return key

    async def start(self):
        if self._runner:
            return
        context = self._identity()
        addresses = await asyncio.to_thread(discovery_addresses, self.host)
        self.state.update(ip=addresses[0], boot_time=datetime.now(UTC).isoformat())
        app = web.Application()
        app.router.add_get("/link", self._link)
        self._runner = web.AppRunner(app, access_log=None)
        try:
            await self._runner.setup()
            self._site = web.TCPSite(
                self._runner, self.host, self.port, ssl_context=context
            )
            await self._site.start()
            self.port = self._runner.addresses[0][1]
            if self.advertise:
                self._zc = AsyncZeroconf(
                    ip_version=IPVersion.V4Only, interfaces=addresses
                )
                self._addresses = addresses
                service = self._service_info()
                broadcast = await self._zc.async_register_service(service)
                self._service = service
                await broadcast
            if not self._digest:
                self._open_pairing()
        except BaseException:
            await self.stop()
            raise

    def _service_info(self):
        props = dict(
            id=self.device_id,
            name=self.name,
            model=MODEL,
            ver=self.state["app_version"],
            api="1",
            tls=str(int(self.tls)),
            paired=str(int(self._digest is not None)),
        )
        return ServiceInfo(
            SERVICE,
            f"{self.device_id}.{SERVICE}",
            port=self.port,
            properties=props,
            parsed_addresses=self._addresses,
            server=f"{self.device_id}.local.",
        )

    async def _refresh_service(self):
        if self._service:
            self._service = self._service_info()
            await self._zc.async_update_service(self._service)

    async def _disconnect(self):
        self._authenticated.clear()
        await asyncio.gather(*(ws.close() for ws in tuple(self._clients)))

    async def stop(self):
        if self._site and self._site in self._runner.sites:
            await self._site.stop()
        self._site = None
        for task in (self._wifi_task, self._kiosk_task):
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        self._wifi_task = self._kiosk_task = None
        if self._wifi_timer:
            self._finish_wifi(applied=False)
        self._wifi_event = None
        if self.state.get("kiosk") == "temporary_exit":
            self.state["kiosk"] = "locked"
        if self._update:
            self._update.cancel()
            await asyncio.gather(self._update, return_exceptions=True)
            if self._update.cancelled():
                self.state.update(
                    update_state="idle", update_kind=None, update_progress=None
                )
            self._update = None
        if self._zc:
            try:
                if self._service:
                    goodbye = await self._zc.async_unregister_service(self._service)
                    await goodbye
            finally:
                await self._zc.async_close()
                self._service = self._zc = None
        if self._runner:
            await self._disconnect()
            await self._runner.cleanup()
            self._runner = None
        self._close_pairing()
        self.ha_credentials = None
        self._ws_key = None

    async def _broadcast(self, msg):
        for ws in tuple(self._authenticated):
            if ws in self._authenticated:
                try:
                    await ws.send_json(msg)
                except ConnectionError, RuntimeError:
                    self._authenticated.discard(ws)

    async def set_state(self, **kw):
        delta = {k: v for k, v in kw.items() if k in self.state and self.state[k] != v}
        if delta:
            self.state.update(delta)
            await self._broadcast({"type": "state", "data": delta})
            if "app_version" in delta:
                await self._refresh_service()

    async def emit_event(self, name, data):
        if name not in EVENTS:
            raise ValueError("Unknown panel event")
        await self._broadcast({"type": "event", "event": name, "data": data})

    async def _confirm_wifi(self, ssid):
        delay = WIFI_CONFIRM_SECONDS if self.wifi_answer == "timeout" else 1
        await asyncio.sleep(delay / self.speed)
        if self.wifi_answer != "accept":
            status = "declined" if self.wifi_answer == "decline" else "timeout"
            await self.emit_event("wifi_change", {"status": status})
            return

        old_clients = tuple(self._clients)
        self._wifi_stale.update(old_clients)
        self._wifi_previous = self.state["wifi_ssid"]
        self.state["wifi_ssid"] = ssid
        loop = asyncio.get_running_loop()
        self._wifi_timer = loop.call_later(
            WIFI_RECONNECT_SECONDS / self.speed, self._finish_wifi, False
        )
        await self.emit_event("wifi_change", {"status": "confirmed"})
        await asyncio.gather(*(ws.close() for ws in old_clients))

    def _finish_wifi(self, applied):
        self._wifi_timer.cancel()
        self._wifi_timer = None
        if applied:
            self._wifi_event = ("wifi_applied", {"ssid": self.state["wifi_ssid"]})
        else:
            self.state["wifi_ssid"] = self._wifi_previous
            self._wifi_event = ("wifi_reverted", {"ssid_old": self._wifi_previous})
        self._wifi_previous = None

    async def _relock(self, minutes):
        await asyncio.sleep(minutes * 60 / self.speed)
        await self.set_state(kiosk="locked")

    async def _pair(self, ws, nonce, msg):
        kind = msg.get("secret_kind", "code")
        secret = self.qr_secret if kind == "qr" else self.pair_code
        if self._digest or not secret:
            error = "pairing_closed"
        else:
            expected = hmac.digest(
                secret.encode(), nonce + self._fingerprint.encode(), "sha256"
            ).hex()
            proof = msg.get("proof")
            if (
                kind in ("code", "qr")
                and isinstance(proof, str)
                and proof.isascii()
                and hmac.compare_digest(expected, proof)
            ):
                token = secrets.token_urlsafe(32)
                self._save(hashlib.sha256(token.encode()).hexdigest())
                self._close_pairing()
                name = msg.get("client")
                self._ha_name = (
                    name[:128] if isinstance(name, str) else "Home Assistant"
                )
                await ws.send_json({"type": "paired", "token": token})
                await self._refresh_service()
                return
            self._attempts += 1
            error = "invalid_code"
            if self._attempts >= ATTEMPT_LIMIT:
                self._open_pairing()
                error = "too_many_attempts"
        await ws.send_json({"type": "error", "code": error})

    async def _auth(self, ws, msg):
        token = msg.get("token")
        if isinstance(ws, SignedSocket):
            valid = set(msg) == {"type"}
        else:
            valid = (
                self._digest is not None
                and isinstance(token, str)
                and token.isascii()
                and hmac.compare_digest(
                    self._digest, hashlib.sha256(token.encode()).hexdigest()
                )
            )
        if self._digest and valid:
            if ws in self._wifi_stale:
                await ws.close()
                return
            await ws.send_json({"type": "auth_ok"})
            if not self._digest or ws.closed or ws in self._wifi_stale:
                return
            if self._wifi_timer:
                in_time = asyncio.get_running_loop().time() < self._wifi_timer.when()
                self._finish_wifi(applied=in_time and self.wifi_reconnect == "ok")
            self._authenticated.add(ws)
            await ws.send_json({"type": "state", "full": True, "data": self.state})
            if self._wifi_event:
                name, data = self._wifi_event
                self._wifi_event = None
                try:
                    await ws.send_json({"type": "event", "event": name, "data": data})
                except ConnectionError, RuntimeError:
                    self._wifi_event = (name, data)
        else:
            self._authenticated.discard(ws)
            await ws.send_json({"type": "auth_invalid"})

    async def _link(self, request):
        if time.monotonic() < self._offline_until:
            raise web.HTTPServiceUnavailable
        if self._wifi_timer and self.wifi_reconnect == "fail":
            raise web.HTTPServiceUnavailable
        nonce = secrets.token_bytes(16)
        if self.tls:
            ws = web.WebSocketResponse(max_msg_size=FRAME_LIMIT + 1, compress=False)
        else:
            if not self._digest:
                raise web.HTTPForbidden
            client_nonce = request.headers.get("X-Lumio-Nonce")
            try:
                if len(unb64url(client_nonce)) != len(nonce):
                    raise ValueError
            except ValueError:
                raise web.HTTPBadRequest from None
            ws = SignedSocket(self._ws_key, client_nonce, b64url(nonce))
        await ws.prepare(request)
        self._clients.add(ws)
        try:
            await ws.send_json(
                dict(
                    type="hello",
                    api=1,
                    id=self.device_id,
                    name=self.name,
                    model=MODEL,
                    sw_version=self.state["app_version"],
                    nonce=b64url(nonce),
                    paired=bool(self._digest),
                    **({} if self.no_control else {"caps": self._caps()}),
                    **self.hello_extra,
                )
            )
            await self._receive(ws, nonce)
        finally:
            self._clients.discard(ws)
            self._authenticated.discard(ws)
            self._wifi_stale.discard(ws)
        return ws

    @staticmethod
    def _read_frame(ws, text):
        msg = json.loads(text)
        if not isinstance(msg, dict):
            raise ValueError("Expected a JSON object")
        return ws.verify(msg) if isinstance(ws, SignedSocket) else msg

    async def _receive(self, ws, nonce):
        loop = asyncio.get_running_loop()
        deadline, awaiting_pong, last_id = loop.time() + PING_INTERVAL, False, None
        while not ws.closed:
            if loop.time() >= deadline:
                if awaiting_pong:
                    await ws.close()
                    break
                await ws.send_json({"type": "ping"})
                deadline, awaiting_pong = loop.time() + PONG_TIMEOUT, True
            try:
                async with asyncio.timeout_at(deadline):
                    frame = await ws.receive()
            except TimeoutError:
                continue
            if frame.type != aiohttp.WSMsgType.TEXT:
                await ws.close()
                break
            try:
                msg = self._read_frame(ws, frame.data)
            except ValueError, RecursionError:
                await ws.close(code=1007 if self.tls else 1008)
                break
            kind = msg.get("type")
            if kind == "pong" and awaiting_pong:
                deadline, awaiting_pong = loop.time() + PING_INTERVAL, False
            elif kind == "ping":
                await ws.send_json({"type": "pong"})
            elif kind == "pair":
                await self._pair(ws, nonce, msg)
            elif kind == "auth":
                await self._auth(ws, msg)
            elif kind == "command":
                last_id = await self._command(ws, msg, last_id)
            del frame, msg

    def _caps(self):
        saver = [CAP_SAVER] if "saver_config" in self.state else []
        if saver and "screensaver_clocks" in self.state:
            saver.append(CAP_SAVER_CLOCK)
        accent = [CAP_ACCENT] if "accent" in self.state else []
        wallpaper = [CAP_WALLPAPER] if "wallpaper" in self.state else []
        channel = ["set_channel"] if "update_channel" in self.state else []  # C-022
        # C-045: the room and the assistant's switch came with the same app.
        voice = ["voice_config", CAP_VOICE_TURN_ON] if "area_id" in self.state else []
        voice += [CAP_LIVE] if voice and self.can_live else []
        maintenance = [CAP_MAINTENANCE] if CAP_MAINTENANCE in self.state else []
        home = [CAP_HOME] if self.ha_home else []
        home += ["reboot"] if self.can_reboot else []
        tap = [CAP_CARD_TAP, CAP_CALL] if CAP_CARD_TAP in self.state else []
        optional = [*saver, *accent, *wallpaper, *channel, *voice, *maintenance, *home]
        optional += tap
        optional += [CAP_CARD_LOOK] if CAP_CARD_LOOK in self.state else []
        optional += [CAP_SCREENSHOT] if SELF_TEST in self.state else []
        return [*CONTROL_COMMANDS, *optional]

    def _wallpaper_error(self, args):
        if "wallpaper" not in self.state:
            return "unknown_command"
        return None if self._wallpaper_merge(args) else "invalid_args"

    def _wallpaper_merge(self, args):
        """The merged wallpaper for set_wallpaper, or None (invalid_args)."""
        patch = args.get("config") if args.keys() == {"config"} else None
        if not isinstance(patch, dict) or patch.keys() - WALLPAPER_DEFAULT.keys():
            return None
        merged = {**self.state["wallpaper"], **patch}
        images = merged["images"]
        ok = (
            merged["type"] in WALLPAPER_TYPES
            and isinstance(merged["color"], str)
            and re.fullmatch(r"#[0-9A-Fa-f]{6}", merged["color"]) is not None
            and isinstance(images, list)
            and len(images) <= 24  # noqa: PLR2004
            and len(set(map(str, images))) == len(images)
            and all(
                isinstance(i, str) and re.fullmatch(r"h-[0-9a-f]{16}\.jpg", i)
                for i in [*images, *([merged["image"]] if merged["image"] else [])]
            )
            and all(
                type(merged[k]) is int and 0 <= merged[k] <= m
                for k, m in (("blur", 20), ("dim", 80))
            )
            and not (merged["type"] == "image" and merged["image"] is None)
            and not (merged["type"] == "album" and not images)
        )
        if not ok:
            return None
        merged["color"] = merged["color"].upper()
        return merged

    def _card_tap_error(self, args):
        if CAP_CARD_TAP not in self.state:
            return "unknown_command"
        return None if self._card_tap_merge(args) else "invalid_args"

    def _card_tap_merge(self, args):
        """C-053: the state after set_card_tap, or None (invalid_args)."""
        groups, cards = args.get("groups", {}), args.get("cards", {})
        kinds = {kind["id"]: dict(kind) for kind in self.state[CAP_CARD_TAP]["groups"]}
        if (
            not args
            or args.keys() - {"groups", "cards"}
            or not all(isinstance(part, dict) and part for part in args.values())
            or groups.keys() - kinds.keys()
            or not all(type(opens) is bool for opens in groups.values())
        ):
            return None
        for group, opens in groups.items():
            kinds[group]["open"] = opens
        own = dict(self.state[CAP_CARD_TAP]["cards"])
        for tile, opens in cards.items():
            card = tile.split("@")[0]
            kind = next(
                (
                    kind
                    for kind in kinds.values()
                    if card.split(".")[0] in kind["domains"]
                    or any(
                        card.startswith(w) if w.endswith("_") else card == w
                        for w in kind.get("widgets", [])
                    )
                ),
                None,
            )
            if kind is None or (opens is not None and type(opens) is not bool):
                return None
            # The same as its kind is no choice of its own.
            own.pop(card, None)
            if opens not in (None, kind["open"]):
                own[card] = opens
        return {"groups": list(kinds.values()), "cards": own}

    def _card_look_error(self, args):
        if CAP_CARD_LOOK not in self.state:
            return "unknown_command"
        return "invalid_args" if self._card_look_merge(args) is None else None

    def _look_kind(self, card):
        """What this card can be asked for, or None."""
        for kind in self.state[CAP_CARD_LOOK]["kinds"]:
            if card.split(".")[0] in kind.get("domains", kind.get("widgets")):
                return kind
        return None

    def _look_merge(self, kind, look, args):
        """One card's look after a change; None when it cannot be asked for that."""
        now = dict(look)
        for key, value in args.items():
            if key in ("rows", "hide"):
                if key not in kind or set(value or []) - set(kind[key]):
                    return None
            elif key not in kind["has"]:
                return None
            now.pop(key, None)
            if value not in (None, [], "", "room"):
                now[key] = value
        return now

    def _card_look_merge(self, args):
        """C-073: the state after set_card_look, or None (invalid_args)."""
        cards = dict(self.state[CAP_CARD_LOOK]["cards"])
        for card, args_of in args["cards"].items():
            kind = self._look_kind(card)
            if kind is None:
                return None
            look = self._look_merge(kind, cards.pop(card, {}), args_of or {})
            if look is None:
                return None
            if look and args_of is not None:
                cards[card] = look
        return {**self.state[CAP_CARD_LOOK], "cards": cards}

    def _draw_card_error(self, args):
        if CAP_CARD_LOOK not in self.state:
            return "unknown_command"
        kind = self._look_kind(args["id"])
        if kind is None or self._look_merge(kind, {}, args.get("look", {})) is None:
            return "invalid_args"
        return None

    def _drawing(self, args):
        """The app draws the card; this one only tells what would be on it."""
        kind, look = self._look_kind(args["id"]), args.get("look", {})
        size = {"w": args["w"] * 274 - 19, "h": args["h"] * 230 - 19}
        answer = {**size, "has": [h for h in kind["has"] if h != "name"]}
        if "name" in kind["has"]:
            answer["name"] = args["id"]
        if "rows" in kind:
            meant = look.get("rows") or kind["rows"][:2]
            shown = meant[:2] if args["h"] > 1 else []
            places = {
                row: [16, size["h"] - 87 * (len(shown) - i) - 4, size["w"] - 32, 75]
                for i, row in enumerate(shown)
            }
            answer["rows"] = {
                "all": kind["rows"],
                "shown": shown,
                "meant": meant,
                "places": places,
            }
        if "hide" in kind:
            shown = [part for part in kind["hide"] if part not in look.get("hide", [])]
            answer["parts"] = {"all": kind["hide"], "shown": shown}
        answer["glows"] = True
        answer["jpeg"] = base64.b64encode(self.screenshot).decode()
        return answer

    def _accent_error(self, args):
        if "accent" not in self.state:
            return "unknown_command"
        valid = (
            args.keys() <= {"id", "shade", "tone"}
            and args.get("id") in ACCENT_BASE
            and all(
                type(args[k]) is int and -ACCENT_LIMIT <= args[k] <= ACCENT_LIMIT
                for k in ("shade", "tone")
                if k in args
            )
        )
        return None if valid else "invalid_args"

    async def _apply_accent(self, ws, number, args):
        accent = sim_accent(args["id"], args.get("shade", 0), args.get("tone", 0))
        await ws.send_json(
            dict(type="result", id=number, ok=True, data={"accent": accent})
        )
        await self.set_state(accent=accent)

    def _saver_patch(self, args):
        """(new config, changed) for set_saver_config, or raise SaverError."""
        if not isinstance(args, dict) or args.keys() != {"config"}:
            raise saver_config.SaverError
        return saver_config.apply_patch(
            self.state["saver_config"],
            args["config"],
            self.state["screensaver_themes"],
            clock="screensaver_clocks" in self.state,  # a 0.4.x panel has no clock
        )

    def _saver_error(self):
        # Only "is there a saver?" here; patch errors come from _apply_saver.
        return None if "saver_config" in self.state else "unknown_command"

    async def _apply_saver(self, ws, number, args):
        try:
            config, _ = self._saver_patch(args)
        except saver_config.SaverError as err:
            await ws.send_json(dict(type="result", id=number, ok=False, error=err.code))
            return
        data = {"revision": config["revision"]}
        await ws.send_json(dict(type="result", id=number, ok=True, data=data))
        if "screensaver_clocks" in self.state:
            clock = saver_config.clock_style(config)
            await self.set_state(saver_config=config, screensaver_clock=clock)
        else:
            await self.set_state(saver_config=config)

    def _control_error(self, cmd, args):
        if cmd == "set_wifi":
            if not valid_wifi(args):
                return "invalid_args"
            if self._wifi_timer or (self._wifi_task and not self._wifi_task.done()):
                return "busy"
            return None
        if cmd == "speak":
            message = args.get("message")
            valid = (
                args.keys() <= {"message", "lang"}
                and isinstance(message, str)
                and message.strip()
                and in_range(len(message), 1, 500)
                and args.get("lang", "vi") in ("vi", "en")
            )
            return "unsupported" if valid else "invalid_args"
        if cmd == "ha_credentials":
            # Like the app: a key it does not know is refused, a bad "home" is not.
            valid = (
                args.keys() - ({"home"} if self.ha_home else set()) == {"url", "token"}
                and isinstance(args["url"], str)
                and args["url"].startswith(("http://", "https://"))
                and isinstance(args["token"], str)
                and bool(args["token"])
            )
        elif cmd == "config":
            valid = valid_config(self.state, args)
        elif cmd == "sync_templates":
            valid = args.keys() == {"templates"} and isinstance(args["templates"], list)
        elif cmd in ("settings_visible", "edit_visible"):
            valid = args.keys() == {"visible"} and type(args["visible"]) is bool
        elif cmd == "set_pin":
            valid = (
                args.keys() == {"pin"}
                and isinstance(args["pin"], str)
                and re.fullmatch("[0-9]{4,8}", args["pin"])
            )
        elif cmd in ("reset_pin", "message"):
            valid = valid_message(args) if cmd == "message" else not args
        else:  # kiosk
            valid = (
                args.keys() <= {"enabled", "minutes"}
                and type(args.get("enabled")) is bool
                and in_range(args.get("minutes", 10), 1, 60)
            )
            if valid and self.state["kiosk"] == "unavailable":
                return "unsupported"
        return None if valid else "invalid_args"

    def _screenshot_error(self, args):
        if SELF_TEST not in self.state:
            return "unknown_command"
        if args:
            return "invalid_args"
        return "screen_off" if self.state["screen"] == "off" else None

    def _answer(self, cmd):
        if cmd != CAP_SCREENSHOT:
            return {}
        picture = base64.b64encode(self.screenshot).decode()
        return {"data": {"jpeg": picture, "masked": False}}

    def _reboot_error(self, args):
        """C-075: refused in the first five minutes after a restart."""
        if not self.can_reboot:
            return "unknown_command"
        if args:
            return "invalid_args"
        new = self._started and time.monotonic() - self._started < 300 / self.speed
        return "just_started" if new else None

    def _command_error(self, cmd, args):
        if not isinstance(args, dict):
            return "invalid_args"
        if cmd in CONTROL_COMMANDS:
            return (
                "unknown_command" if self.no_control else self._control_error(cmd, args)
            )
        if cmd in (
            "set_saver_config",
            "set_accent",
            "set_wallpaper",
            "set_card_tap",
            "set_card_look",
            "draw_card",
            CAP_SCREENSHOT,
            "reboot",
        ):
            return {
                CAP_SCREENSHOT: self._screenshot_error,
                "reboot": self._reboot_error,
                "set_card_tap": self._card_tap_error,
                "set_card_look": self._card_look_error,
                "draw_card": self._draw_card_error,
                "set_accent": self._accent_error,
                "set_wallpaper": self._wallpaper_error,
            }.get(cmd, lambda _args: self._saver_error())(args)
        valid = True
        if cmd == "screen":
            level = args.get("brightness", self.state["brightness"])
            valid = (
                type(args.get("on")) is bool
                and type(level) is int
                and 0 <= level <= MAX_BRIGHTNESS
            )
        elif cmd == "notify":
            valid = all(
                isinstance(v, str) for v in (args.get("message"), args.get("title", ""))
            )
        elif cmd == "update_check":
            valid = args.get("kind") in ("app", "core", "rom") and isinstance(
                args.get("version", ""), str
            )
            if self._update and not self._update.done():
                return "busy"
        elif cmd == "set_channel" and "update_channel" in self.state:
            valid = args in ({"channel": "stable"}, {"channel": "beta"})
        elif cmd == "voice_config" and "area_id" in self.state:
            valid = type(args.get("configured")) is bool
        elif cmd == CAP_MAINTENANCE and CAP_MAINTENANCE in self.state:
            on = args.get("enabled")
            reason, until = args.get("reason", "-"), args.get("until", 1)
            valid = (
                type(on) is bool
                and args.keys()
                <= ({"enabled", "reason", "until"} if on else {"enabled"})
                and isinstance(reason, str)
                and in_range(len(reason.strip()), 1, 120)
                and type(until) is int
                and until > 0
            )
        elif cmd not in ("wake", "restart_app", "unpair"):
            return "unknown_command"
        return None if valid else "invalid_args"

    async def _command(self, ws, msg, last_id):
        number, cmd, args = msg.get("id"), msg.get("cmd"), msg.get("args")
        if ws not in self._authenticated or ws in self._wifi_stale:
            await ws.send_json(
                dict(
                    type="result",
                    id=number if type(number) is int else None,
                    ok=False,
                    error="not_authenticated",
                )
            )
            # PLAN-019 security rule: any command before auth_ok closes the socket.
            await ws.close(code=1008)
            return last_id
        if type(number) is not int or (last_id is not None and number <= last_id):
            await ws.send_json(
                dict(
                    type="result",
                    id=None if type(number) is not int else number,
                    ok=False,
                    error="invalid_id",
                )
            )
            return last_id
        error = self._validate_command(ws, cmd, args)
        if error:
            await ws.send_json(dict(type="result", id=number, ok=False, error=error))
            return number
        if cmd == "set_saver_config":
            await self._apply_saver(ws, number, args)
        elif cmd == "set_accent":
            await self._apply_accent(ws, number, args)
        elif cmd == "set_wallpaper":
            wallpaper = self._wallpaper_merge(args)
            await ws.send_json(
                dict(type="result", id=number, ok=True, data={"wallpaper": wallpaper})
            )
            await self.set_state(wallpaper=wallpaper)
        elif cmd == CAP_MAINTENANCE:
            await ws.send_json(dict(type="result", id=number, ok=True))
            await self._apply_maintenance(args)
        elif cmd == "set_card_tap":
            await self.set_state(card_tap=self._card_tap_merge(args))
            await ws.send_json(dict(type="result", id=number, ok=True))
        elif cmd == "set_card_look":
            await self.set_state(card_look=self._card_look_merge(args))
            await ws.send_json(dict(type="result", id=number, ok=True))
        elif cmd == "draw_card":
            data = self._drawing(args)
            await ws.send_json(dict(type="result", id=number, ok=True, data=data))
        else:
            await self._execute_command(ws, number, cmd, args)
        return number

    def _validate_command(self, ws, cmd, args):
        if (
            isinstance(ws, SignedSocket)
            and not self.no_control
            and isinstance(args, dict)
        ):
            if cmd == "ha_credentials":
                field = "token"
            elif cmd == "set_pin":
                field = "pin"
            elif cmd == "set_wifi":
                field = "password"
            else:
                return self._command_error(cmd, args)
            if field in args:
                try:
                    args[field] = ws.decrypt_field(cmd, field, args[field])
                except ValueError, InvalidTag:
                    return "insecure_transport"
        return self._command_error(cmd, args)

    def _store_before_ack(self, cmd, args):
        # Apply before the ack: HA may read the panel right after it (BUG-1202-12).
        if cmd == "ha_credentials":
            self.ha_credentials = args.copy()
        elif cmd == "sync_templates":
            self.templates = args["templates"]
        elif cmd == "voice_config":
            self.voice_config = args

    async def _execute_command(self, ws, number, cmd, args):
        if cmd == "unpair":
            self._save(None)
            self.ha_credentials = None
            self._authenticated.clear()
        if cmd == "update_check":
            self._update = asyncio.create_task(
                self._ota(args["kind"], args.get("version"))
            )
        if cmd == "set_wifi":
            args.pop("password", None)
            self._wifi_task = asyncio.create_task(self._confirm_wifi(args["ssid"]))
        self._store_before_ack(cmd, args)
        await ws.send_json(dict(type="result", id=number, ok=True, **self._answer(cmd)))
        if cmd in CONTROL_COMMANDS:
            await self._apply_control(cmd, args)
        elif cmd == "screen":
            await self.set_state(
                screen="on" if args["on"] else "off",
                brightness=args.get("brightness", self.state["brightness"]),
            )
        elif cmd == "wake":
            await self.set_state(screen="on")
        elif cmd == "set_channel":
            await self.set_state(update_channel=args["channel"])
        elif cmd == "notify":
            display(f"{args.get('title', MODEL)} | {args['message']}")
        elif cmd == "unpair":
            if self.tls:
                self._open_pairing()
            await self._disconnect()
            await self._refresh_service()
        elif cmd in ("reboot", "restart_app"):
            if cmd == "reboot":
                self._started = time.monotonic()
                self._offline_until = time.monotonic() + 5 / self.speed
                self.state["boot_time"] = datetime.now(UTC).isoformat()
            await self._disconnect()

    async def _apply_maintenance(self, args):
        old, now = self.state[CAP_MAINTENANCE], MAINTENANCE_OFF
        if args["enabled"]:
            now = {
                "on": True,
                "reason": args.get("reason"),
                "until": args.get("until"),
                "since": old["since"] if old["on"] else int(time.time()),
            }
        await self.set_state(maintenance=now)

    async def _apply_control(self, cmd, args):
        if cmd == "ha_credentials":
            display("Lumio | API credentials received / Đã nhận quyền API")
            await self.emit_event("paired_with", {"ha_name": self._ha_name})
        elif cmd == "config":
            if "camera_mode" in args:
                args = {**args, "camera": args["camera_mode"] != "off"}
            elif args.get("camera") is False:
                args = {**args, "camera_mode": "off"}
            elif args.get("camera") and self.state.get("camera_mode") == "off":
                args = {**args, "camera_mode": "motion"}
            await self.set_state(**args)
        elif cmd in ("settings_visible", "edit_visible"):
            await self.set_state(**{cmd: args["visible"]})
        elif cmd == "set_pin":
            self._pin_hash = hashlib.sha256(args["pin"].encode("ascii")).digest()
            await self.set_state(pin_set=True, pin_reset_pending=False)
        elif cmd == "reset_pin":
            await self.set_state(pin_reset_pending=True)
        elif cmd == "message":
            display(f"{args['from']} | {args['text']}")
        elif cmd == "kiosk":
            if self._kiosk_task:
                self._kiosk_task.cancel()
                self._kiosk_task = None
            if not args["enabled"]:
                self._kiosk_task = asyncio.create_task(
                    self._relock(args.get("minutes", 10))
                )
            await self.set_state(
                kiosk="locked" if args["enabled"] else "temporary_exit"
            )

    async def _ota(self, kind, requested):
        delay = 1 / self.speed
        try:
            await self.set_state(
                update_state="checking", update_progress=None, update_kind=kind
            )
            await asyncio.sleep(2 * delay)
            await self.set_state(update_state="downloading", update_progress=0)
            base, token = os.getenv("LUMIO_SIM_HA_URL"), os.getenv("LUMIO_SIM_HA_TOKEN")
            if bool(base) != bool(token):
                raise UpdateError("HA_CONFIG")
            if base:
                version = await fetch_firmware(
                    base,
                    token,
                    f"rom-{self.state['board']}" if kind == "rom" else self.channel,
                    kind,
                    requested,
                )
            else:
                version = requested or next_version(self.state[f"{kind}_version"])
            for progress in range(10, 101, 10):
                await asyncio.sleep(delay)
                await self.set_state(update_progress=progress)
            await self.set_state(update_state="verifying")
            await asyncio.sleep(3 * delay)
            if self.fail_update not in (None, "rolled_back"):
                raise UpdateError(self.fail_update)
            await self.set_state(update_state="installing")
            await asyncio.sleep(5 * delay)
            event = {"kind": kind, "version": version}
            if self.fail_update == "rolled_back":
                await self.set_state(
                    update_state="rolled_back", update_progress=None, update_kind=None
                )
                await self.emit_event("update_rolled_back", event)
            else:
                await self.set_state(
                    update_state="installed",
                    update_kind=None,
                    update_progress=100,
                    **{f"{kind}_version": version},
                )
                await self.emit_event("update_installed", event)
        except UpdateError as exc:
            await self.set_state(
                update_state=f"error:{exc}", update_progress=None, update_kind=None
            )
        except aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError:
            await self.set_state(
                update_state="error:HA_DOWNLOAD", update_progress=None, update_kind=None
            )


def next_version(current):
    prefix, _, tail = current.rpartition(".")
    return (
        f"{prefix}.{int(tail) + 1}" if prefix and tail.isdecimal() else current + ".1"
    )


async def run(args):
    panel = SimPanel(
        host=args.host or ("0.0.0.0" if args.tls else "127.0.0.1"),
        port=args.port,
        name=args.name,
        advertise=not args.no_mdns,
        reset_pairing=args.reset_pairing,
        print_qr_link=args.print_qr_link,
        state_dir=args.state_dir,
        fail_update=args.fail_update,
        channel=args.channel,
        tls=bool(args.tls),
        no_control=args.no_control,
        wifi_answer=args.wifi_answer,
        wifi_reconnect=args.wifi_reconnect,
        speed=args.speed,
    )
    await panel.start()
    try:
        scheme = "wss" if panel.tls else "ws"
        print(f"Lumio Link | {scheme}://{panel.host}:{panel.port}/link", flush=True)
        await asyncio.Event().wait()
    finally:
        await panel.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host", help="IPv4 bind address (default: 0.0.0.0 for WSS, 127.0.0.1 for WS)"
    )
    parser.add_argument(
        "--tls",
        type=int,
        choices=(0, 1),
        default=1,
        help="1: WSS (default), 0: signed WS (set --host to the LAN IPv4 for LAN use)",
    )
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--name", default="Lumio Sim")
    parser.add_argument(
        "--mqtt-dump",
        action="store_true",
        help="Print MQTT device discovery and state as JSON, then exit",
    )
    parser.add_argument("--no-mdns", action="store_true")
    parser.add_argument(
        "--no-control", action="store_true", help="Simulate a v1-only panel"
    )
    parser.add_argument("--wifi-answer", choices=WIFI_ANSWERS, default="accept")
    parser.add_argument("--wifi-reconnect", choices=WIFI_RECONNECT, default="ok")
    parser.add_argument(
        "--speed", type=float, default=1, help="Simulated timer speed multiplier"
    )
    parser.add_argument("--reset-pairing", action="store_true")
    parser.add_argument(
        "--print-qr-link", action="store_true", help="Show My HA link on TTY"
    )
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--channel", choices=["beta", "stable"], default="beta")
    parser.add_argument("--fail-update", choices=["rolled_back", "BAD_SHA256"])
    args = parser.parse_args()
    if args.mqtt_dump:
        if args.no_control:
            parser.error("--mqtt-dump requires the full panel profile")
        panel = SimPanel(name=args.name, device_id=MQTT_DEMO_ID)
        print(json.dumps(panel.mqtt_messages(), indent=2))
    else:
        with suppress(KeyboardInterrupt):
            asyncio.run(run(args))
