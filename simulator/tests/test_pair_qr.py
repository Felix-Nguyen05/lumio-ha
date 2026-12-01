# SPDX-License-Identifier: Apache-2.0
"""QR pairing window and proof, without a Home Assistant runtime."""

import hashlib
import hmac
import secrets
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

from .test_control import v1


async def test_qr_window(monkeypatch):
    panel = v1.sim.SimPanel(device_id="qrwindow", print_qr_link=True)
    panel._fingerprint = hashlib.sha256(b"simulated certificate").hexdigest()
    monkeypatch.setattr(
        panel, "_save", lambda digest: setattr(panel, "_digest", digest)
    )
    screen = []
    monkeypatch.setattr(v1.sim, "display", screen.append)
    panel._open_pairing()
    secret = panel.qr_secret
    link = urlsplit(screen[-1])
    assert (link.scheme, link.hostname, link.path) == (
        "https",
        "my.home-assistant.io",
        "/redirect/config_flow_start/",
    )
    assert parse_qs(link.query) == {
        "domain": ["lumio_panel"],
        "lumio_id": [panel.device_id],
        "lumio_secret": [secret],
    }
    assert len(v1.decode(secret)) == v1.NONCE_BYTES
    nonce = secrets.token_bytes(v1.NONCE_BYTES)
    mac = hmac.digest(secret.encode(), nonce + panel._fingerprint.encode(), "sha256")
    msg = {"type": "pair", "secret_kind": "qr", "proof": mac.hex()}
    ws = AsyncMock()
    with monkeypatch.context() as mock:
        mock.setattr(panel, "_expires", 0)
        await panel._pair(ws, nonce, msg)
        assert ws.send_json.await_args.args[0]["type"] == "error"
    panel._open_pairing()
    await panel._pair(ws, nonce, msg)
    assert ws.send_json.await_args.args[0]["type"] == "error"
    msg["proof"] = hmac.digest(
        panel.qr_secret.encode(), nonce + panel._fingerprint.encode(), "sha256"
    ).hex()
    await panel._pair(ws, nonce, msg)
    assert ws.send_json.await_args.args[0]["type"] == "paired"
    assert panel.pair_code is None and panel.qr_secret is None
