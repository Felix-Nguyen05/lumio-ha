# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""HA-owned ARGB presets, shared across panels supporting sync_templates."""

import asyncio
import json
import logging
from typing import Any, cast

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers.storage import Store

from .client import LinkCommandError, LumioLinkClient
from .const import DOMAIN
from .credentials import async_check_caller
from .protocol import Hello, valid_template

STORE_KEY = f"{DOMAIN}.argb_templates"
# Leave room for the command, claims and base64 expansion in a 64 KiB signed frame.
_MAX_SNAPSHOT_BYTES = 47 * 1024
_RETRY_SECONDS = 15
_LOGGER = logging.getLogger(__name__)


def _template(value: Any) -> dict[str, Any]:
    if not valid_template(value):
        raise vol.Invalid("Invalid ARGB template")
    return {
        **value,
        "effect": value.get("effect"),
        "colors": [rgb.copy() for rgb in value["colors"]],
    }


def _id(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise vol.Invalid("Expected a non-empty template ID")
    return value


class TemplateCatalog:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store[list[dict[str, Any]]] = Store(
            hass, 1, STORE_KEY, atomic_writes=True
        )
        self.rows: list[dict[str, Any]] = []
        self._lock = asyncio.Lock()
        self._clients: dict[LumioLinkClient, asyncio.Task[None] | None] = {}

    async def async_setup(self) -> None:
        self.rows = await self.store.async_load() or []
        for name, schema in (
            ("save_template", _template),
            ("delete_template", {vol.Required("id"): _id}),
            ("reorder_templates", {vol.Required("ids"): [_id]}),
        ):
            self.hass.services.async_register(
                DOMAIN, name, self._handle, schema=vol.Schema(schema)
            )

    async def _handle(self, call: ServiceCall) -> None:
        if call.context.user_id:
            user = await self.hass.auth.async_get_user(call.context.user_id)
            if user is None or not user.permissions.access_all_entities(POLICY_CONTROL):
                raise Unauthorized(context=call.context)
        await async_check_caller(self.hass, call.context, None, call.service)
        async with self._lock:
            data = call.data
            if call.service == "reorder_templates":
                by_id = {row["id"]: row for row in self.rows}
                ids = data["ids"]
                if len(ids) != len(by_id) or set(ids) != by_id.keys():
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="template_order"
                    )
                rows = [by_id[key] for key in ids]
            else:
                rows = [row for row in self.rows if row["id"] != data["id"]]
                if call.service == "save_template":
                    rows.insert(data["order"], dict(data))
            rows = [{**row, "order": i} for i, row in enumerate(rows)]
            if rows != self.rows:
                if len(json.dumps(rows, separators=(",", ":"))) > _MAX_SNAPSHOT_BYTES:
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="template_size"
                    )
                await self.store.async_save(rows)
                self.rows = rows
            for client in self._clients:
                self._schedule(client)

    def connection_changed(self, client: LumioLinkClient, connected: bool) -> None:
        if connected:
            if "sync_templates" in cast(Hello, client.hello).caps:
                self._clients[client] = None
                self._schedule(client)
        elif task := self._clients.pop(client, None):
            task.cancel()

    def _schedule(self, client: LumioLinkClient) -> None:
        task = self._clients[client]
        if task is None or task.done():
            self._clients[client] = self.hass.async_create_task(self._push(client))

    async def _push(self, client: LumioLinkClient) -> None:
        # One in-flight snapshot per connection. Coalesce edits made during the ACK.
        while True:
            rows = self.rows
            try:
                await client.command("sync_templates", {"templates": rows})
            except LinkCommandError as err:
                if err.code in {"timeout", "busy"}:
                    self._clients[client] = self.hass.async_create_background_task(
                        self._retry(client), "Retry Lumio ARGB templates"
                    )
                    return
                _LOGGER.warning("Panel did not acknowledge the ARGB template snapshot")
            if rows is self.rows:
                return

    async def _retry(self, client: LumioLinkClient) -> None:

        await asyncio.sleep(_RETRY_SECONDS)
        self._clients[client] = None
        self._schedule(client)
