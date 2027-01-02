# SPDX-License-Identifier: Apache-2.0
"""Control extension exercised over the same loopback clients as v1."""

import asyncio
import hashlib
import json
import secrets
import sys
from contextlib import asynccontextmanager
from importlib import import_module
from pathlib import Path

import aiohttp
import pytest
import pytest_socket
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
v1 = import_module("test_simulator")
CAPS = {
    "ha_credentials",
    "ha_home",
    "config",
    "message",
    "reboot",
    "sync_templates",
    "speak",
    "set_wifi",
    "settings_visible",
    "set_pin",
    "reset_pin",
    "kiosk",
    "edit_visible",
    "saver_config",
    "saver_clock",
    "accent",
    "wallpaper",
}


@pytest.fixture
async def make(tmp_path, socket_enabled):
    pytest_socket.socket_allow_hosts(["127.0.0.1"], allow_unix_socket=True)
    panels = []

    async def create(**options):
        panel = v1.sim.SimPanel(
            host="127.0.0.1",
            port=0,
            advertise=False,
            state_dir=tmp_path / str(len(panels)),
            speed=100,
            **options,
        )
        await panel.start()
        panels.append(panel)
        return panel

    yield create
    for panel in panels:
        await panel.stop()


@asynccontextmanager
async def session(panel):
    async with v1.connect(panel, panel.folder) as (ws, hello, fp):
        token = (await v1.pair(ws, hello, fp, panel.pair_code))["token"]
        yield ws, token, hello, await v1.login(ws, token)


async def test_hello_caps_and_config_delta(make):
    panel = await make()
    async with session(panel) as (ws, _, hello, state):
        assert hello["api"] == 1 and set(hello["caps"]) == CAPS
        assert state["themes"] == ["lumio", "lumio_dark"]
        assert state["layouts"] == ["grid", "rooms"]
        changes = dict(
            theme="lumio_dark",
            layout="rooms",
            volume=0,
            idle_s=3600,
            screensaver=not state["screensaver"],
            screensaver_theme=state["screensaver_themes"][1],
        )
        assert (await v1.command(ws, 1, "config", **changes))["ok"]
        assert await ws.receive_json() == {"type": "state", "data": changes}
        assert (await v1.command(ws, 2, "unknown"))["error"] == "unknown_command"


async def test_credentials_require_auth_and_emit_only_name(make):
    panel = await make()
    args = {"url": "http://127.0.0.1", "token": secrets.token_urlsafe()}
    async with v1.connect(panel, panel.folder) as (ws, _, _):
        result = await v1.command(ws, 1, "ha_credentials", **args)
        assert result["error"] == "not_authenticated"
        assert panel.ha_credentials is None
    async with session(panel) as (ws, _, _, _):
        assert (await v1.command(ws, 1, "ha_credentials", **args))["ok"]
        assert await ws.receive_json() == {
            "type": "event",
            "event": "paired_with",
            "data": {"ha_name": "Home Assistant"},
        }
        assert (await v1.command(ws, 2, "unpair"))["ok"]
        assert panel.ha_credentials is None


async def test_credentials_may_carry_the_home(make):
    """C-018: an app from 1.2.0 takes "home"; an older one refuses the key."""
    panel = await make()
    args = {"url": "http://127.0.0.1", "token": secrets.token_urlsafe()}
    async with session(panel) as (ws, _, hello, _):
        assert "ha_home" in hello["caps"]
        assert (await v1.command(ws, 1, "ha_credentials", home="a" * 32, **args))["ok"]
        assert panel.ha_credentials["home"] == "a" * 32
        await ws.receive_json()  # paired_with
        result = await v1.command(ws, 2, "ha_credentials", house="x", **args)
        assert result["error"] == "invalid_args"
    old = await make()
    old.ha_home = False
    async with session(old) as (ws, _, hello, _):
        assert "ha_home" not in hello["caps"]
        result = await v1.command(ws, 1, "ha_credentials", home="a" * 32, **args)
        assert result["error"] == "invalid_args"
        assert (await v1.command(ws, 2, "ha_credentials", **args))["ok"]


async def test_no_control(make):
    panel = await make(no_control=True)
    async with session(panel) as (ws, _, hello, state):
        assert "caps" not in hello and "theme" not in state
        assert (await v1.command(ws, 1, "config", volume=0))[
            "error"
        ] == "unknown_command"
        assert (await v1.command(ws, 2, "wake"))["ok"]


async def test_reject_before_auth(make):
    panel = await make()
    async with v1.connect(panel, panel.folder) as (ws, _, _):
        assert (await v1.command(ws, 1, "config", volume=0))[
            "error"
        ] == "not_authenticated"
        assert (await ws.receive()).type == aiohttp.WSMsgType.CLOSE
    async with session(panel):
        pass
    async with v1.connect(panel, panel.folder) as (ws, _, _):
        assert (await v1.command(ws, 1, "screen", on=False))[
            "error"
        ] == "not_authenticated"
        assert (await ws.receive()).type == aiohttp.WSMsgType.CLOSE
        assert panel.state["screen"] == "on"


async def test_invalid_args_are_atomic(make):
    panel = await make()
    async with session(panel) as (ws, _, _, original):
        invalid = [
            ("config", {}),
            ("config", {"theme": "lumio_dark", "volume": True}),
            ("config", {"theme": []}),
            ("config", {"other": 1}),
            ("config", {"idle_s": 14}),
            ("config", {"volume": 101}),
            ("set_pin", {"pin": "１２３４"}),
            ("reset_pin", {"pin": None}),
            ("settings_visible", {"visible": 1}),
            ("kiosk", {"enabled": False, "minutes": 61}),
            ("speak", {"message": "a" * 501}),
            ("speak", {"message": "a", "lang": "fr"}),
            ("set_wifi", {"security": "wpa", "ssid": "a"}),
            ("set_wifi", {"security": "open", "ssid": "é" * 17}),
            ("set_wifi", {"security": "open", "ssid": "x", "hidden": 0}),
        ]
        for i, (cmd, args) in enumerate(invalid, 1):
            assert (await v1.command(ws, i, cmd, **args))["error"] == "invalid_args"
            assert panel.state == original
        assert (
            await v1.command(
                ws, len(invalid) + 1, "speak", message="Xin chào", lang="vi"
            )
        )["error"] == "unsupported"


async def test_pin_visibility_and_temporary_kiosk(make):
    panel = await make()
    pin = str(100000 + secrets.randbelow(900000))
    async with session(panel) as (ws, _, _, _):
        for number, (cmd, args, delta) in enumerate(
            [
                ("settings_visible", {"visible": False}, {"settings_visible": False}),
                ("set_pin", {"pin": pin}, {"pin_set": True}),
                ("reset_pin", {}, {"pin_reset_pending": True}),
                ("set_pin", {"pin": pin}, {"pin_reset_pending": False}),
                (
                    "kiosk",
                    {"enabled": False, "minutes": 1},
                    {"kiosk": "temporary_exit"},
                ),
            ],
            1,
        ):
            assert (await v1.command(ws, number, cmd, **args))["ok"]
            assert (await ws.receive_json())["data"] == delta
        assert panel._pin_hash == hashlib.sha256(pin.encode()).digest()
        assert (await ws.receive_json())["data"] == {"kiosk": "locked"}
        assert pin not in (panel.folder / ".sim-state.json").read_text()


@pytest.mark.parametrize(
    "answer,status", [("decline", "declined"), ("timeout", "timeout")]
)
async def test_wifi_no_change_and_busy(make, answer, status):
    panel = await make(wifi_answer=answer)
    async with session(panel) as (ws, _, _, initial):
        args = {"ssid": "Guest", "security": "open"}
        start = asyncio.get_running_loop().time()
        # Pipeline both frames before the simulated user answers.
        for i in (1, 2):
            await ws.send_json(dict(type="command", id=i, cmd="set_wifi", args=args))
        assert (await ws.receive_json())["ok"]
        assert (await ws.receive_json())["error"] == "busy"
        assert await ws.receive_json() == {
            "type": "event",
            "event": "wifi_change",
            "data": {"status": status},
        }
        assert panel.state["wifi_ssid"] == initial["wifi_ssid"]
        if answer == "timeout":
            assert asyncio.get_running_loop().time() - start >= 30 / panel.speed


@pytest.mark.parametrize("outcome", ["applied", "unreachable", "no_auth"])
async def test_wifi_result_after_new_auth(make, capsys, caplog, outcome, monkeypatch):
    panel = await make(wifi_reconnect="fail" if outcome == "unreachable" else "ok")
    password = secrets.token_hex(12)
    async with session(panel) as (ws, token, _, initial):
        # Capture interactive output after pairing, including any accidental disclosure.
        monkeypatch.setattr(v1.sim, "display", print)
        assert (
            await v1.command(
                ws, 1, "set_wifi", ssid="Guest", security="wpa", password=password
            )
        )["ok"]
        assert (await ws.receive_json()) == {
            "type": "event",
            "event": "wifi_change",
            "data": {"status": "confirmed"},
        }
        assert (await ws.receive()).type == aiohttp.WSMsgType.CLOSE
        assert panel.state["wifi_ssid"] == "Guest"
    if outcome == "unreachable":
        with pytest.raises(aiohttp.WSServerHandshakeError) as exc:
            async with v1.connect(panel, panel.folder):
                pytest.fail("simulated unreachable network accepted a connection")
        assert exc.value.status == 503  # noqa: PLR2004
    if outcome == "no_auth":
        async with v1.connect(panel, panel.folder) as (ws, _, _):
            await ws.send_json({"type": "auth", "token": "invalid"})
            assert (await ws.receive_json())["type"] == "auth_invalid"
    if outcome != "applied":
        await asyncio.sleep(95 / panel.speed)
        assert panel.state["wifi_ssid"] == initial["wifi_ssid"]
    async with v1.connect(panel, panel.folder) as (ws, _, _):
        state = await v1.login(ws, token)
        event = await ws.receive_json()
        if outcome == "applied":
            assert state["wifi_ssid"] == "Guest"
            assert event["event"] == "wifi_applied" and event["data"] == {
                "ssid": "Guest"
            }
        else:
            assert state["wifi_ssid"] == initial["wifi_ssid"]
            assert event["event"] == "wifi_reverted"
            assert event["data"] == {"ssid_old": initial["wifi_ssid"]}
        assert password not in json.dumps([state, event])
    output = capsys.readouterr()
    assert password not in output.out + output.err + caplog.text
    assert password not in (panel.folder / ".sim-state.json").read_text()


def wrapped(token, claims, seq, field, plaintext):
    salt = v1.decode(claims["client_nonce"]) + v1.decode(claims["nonce"])
    key = HKDF(hashes.SHA256(), 32, salt, b"Lumio Link v1 control").derive(token)
    iv = seq.to_bytes(12, "big")
    ciphertext = AESGCM(key).encrypt(iv, plaintext.encode(), field.encode())
    return {"nonce": v1.encoded(iv), "ciphertext": v1.encoded(ciphertext)}


async def test_field_cipher_reference_vector():
    socket = v1.sim.SignedSocket(
        bytes(range(32)),
        v1.encoded(bytes(range(32, 48))),
        v1.encoded(bytes(range(48, 64))),
    )
    socket.received = 3
    envelope = {
        "nonce": "AAAAAAAAAAAAAAAD",
        "ciphertext": "HRfo_E5V4YouvjEOzu-0Hcj-yn4",
    }
    assert socket.decrypt_field("set_pin", "pin", envelope) == "test"
    with pytest.raises(v1.sim.InvalidTag):
        socket.decrypt_field("set_wifi", "password", envelope)
    socket.received += 1
    with pytest.raises(ValueError):
        socket.decrypt_field("set_pin", "pin", envelope)


async def test_signed_ws_sensitive_fields(make, monkeypatch):
    key = secrets.token_bytes(32)
    monkeypatch.setenv("LUMIO_SIM_WS_TOKEN", v1.encoded(key))
    panel = await make(tls=False, wifi_answer="decline")
    async with v1.signed_client(panel, key) as (ws, frame, receive):
        auth = frame(1, {"type": "auth"})
        claims = json.loads(v1.decode(auth["payload"]))
        await ws.send_json(auth)
        await receive()
        await receive()
        pin = str(100000 + secrets.randbelow(900000))
        password = secrets.token_hex(12)
        wifi = {"ssid": "Guest", "security": "wpa"}
        token = secrets.token_urlsafe()
        api = {"url": "http://127.0.0.1", "token": token}
        for seq, cmd, args in [
            (2, "set_wifi", {**wifi, "password": password}),
            (3, "set_pin", {"pin": pin}),
            (4, "set_pin", {"pin": {"nonce": "!", "ciphertext": "?"}}),
            (5, "ha_credentials", api),
        ]:
            await ws.send_json(
                frame(seq, dict(type="command", id=seq, cmd=cmd, args=args))
            )
            assert (await receive())["error"] == "insecure_transport"
        for seq, cmd, field, value in [
            (6, "set_pin", "pin", pin),
            (7, "set_wifi", "password", password),
        ]:
            envelope = wrapped(key, claims, seq, f"{cmd}.{field}", value)
            args = {field: envelope} if cmd == "set_pin" else {**wifi, field: envelope}
            await ws.send_json(
                frame(seq, dict(type="command", id=seq, cmd=cmd, args=args))
            )
            assert (await receive())["ok"]
            await receive()
