# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Add a Tuya account, or scan it again after a device was paired anew (C-067)."""

import asyncio
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.helpers.selector import (
    QrCodeSelector,
    QrCodeSelectorConfig,
    QrErrorCorrectionLevel,
)

from .entries import KIND, TUYA
from .tuya_account import (
    NoLibrary,
    Refused,
    account_id,
    async_code,
    async_devices,
    async_scanned,
)
from .tuya_house import Kept, async_found, async_keep, store_of
from .tuya_lan import VERSIONS
from .tuya_model import Record, is_hub, runs

_USER_CODE = "user_code"
_LOOK = 12.0  # seconds; devices call every five or so, newer ones when asked
_NAMED = 12  # device names in one line of the summary
# A code still waiting for the phone: another picture would end what was begun there.
_CODE_LASTS = 100.0


def _names(records: list[Record]) -> str:
    """Names for a line of text that Home Assistant reads as Markdown."""
    plain = [
        "".join(" " if c in "[]()<>*_`|#\\\n" else c for c in record["name"]).strip()
        for record in records[:_NAMED]
    ]
    more = ", …" if len(records) > _NAMED else ""
    return ", ".join(plain) + more if plain else "—"


class TuyaSteps(ConfigFlow):
    """User code, code to scan, and what was found."""

    _user_code = ""
    _code = ""
    _code_at = 0.0
    _session: dict[str, Any]
    _reading: asyncio.Task[Kept] | None = None
    _kept: Kept
    _trouble: str | None = None

    async def async_step_add(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Only homes that have a panel are asked what to add."""
        return self.async_show_menu(step_id="add", menu_options=["panel", TUYA])

    async def async_step_panel(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self.async_step_user({})

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        raise NotImplementedError

    async def _ask_code(self) -> None:
        self._code = await async_code(self.hass, self._user_code)
        self._code_at = self.hass.loop.time()

    async def async_step_tuya(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors, self._trouble = self._trouble, None
        if user_input is not None:
            self._user_code = user_input[_USER_CODE].strip()
            try:
                await self._ask_code()
            except NoLibrary:
                errors = "tuya_library"
            except Refused:
                errors = "tuya_refused"
            else:
                return await self.async_step_tuya_scan()
        return self.async_show_form(
            step_id=TUYA,
            data_schema=vol.Schema(
                {
                    vol.Required(
                        _USER_CODE, default=self._user_code or vol.UNDEFINED
                    ): str
                }
            ),
            errors={"base": errors} if errors else {},
        )

    async def async_step_tuya_scan(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            try:
                session = await async_scanned(self.hass, self._user_code, self._code)
                if session is not None:
                    self._session = session
                    return await self.async_step_tuya_read()
                errors["base"] = "tuya_not_scanned"
                if self.hass.loop.time() - self._code_at > _CODE_LASTS:
                    await self._ask_code()
            except NoLibrary, Refused:
                errors["base"] = "tuya_refused"
        picture = QrCodeSelector(
            QrCodeSelectorConfig(
                data=f"tuyaSmart--qrLogin?token={self._code}",
                scale=5,
                error_correction_level=QrErrorCorrectionLevel.QUARTILE,
            )
        )
        return self.async_show_form(
            step_id="tuya_scan",
            data_schema=vol.Schema({vol.Optional("qr"): picture}),
            errors=errors,
        )

    async def _read(self) -> Kept:
        """The devices of the account, and where they are at home."""
        records = await async_devices(self.hass, self._user_code, self._session)
        old = await store_of(self.hass, account_id(self._session)).async_load()
        ids = {record["id"] for record in records}
        where = {k: v for k, v in (old or Kept(devices=[], where={}))["where"].items()}
        wanted = {r["id"] for r in records if r["key"] and (runs(r) or is_hub(r))}
        found = await async_found(self.hass, wanted, _LOOK) if wanted else {}
        known = {**where, **found}
        return Kept(devices=records, where={k: v for k, v in known.items() if k in ids})

    async def async_step_tuya_read(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if self._reading is None:
            self._reading = self.hass.async_create_task(
                self._read(), "Lumio Tuya account", eager_start=False
            )
        if not self._reading.done():
            return self.async_show_progress(
                step_id="tuya_read",
                progress_action="tuya_read",
                progress_task=self._reading,
            )
        reading, self._reading = self._reading, None
        try:
            self._kept = reading.result()
        except NoLibrary, Refused:
            self._trouble = "tuya_refused"
            return self.async_show_progress_done(next_step_id=TUYA)
        return self.async_show_progress_done(next_step_id="tuya_found")

    async def async_step_tuya_found(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        account = account_id(self._session)
        known = await self.async_set_unique_id(account)
        if self.source == SOURCE_RECONFIGURE:
            self._abort_if_unique_id_mismatch(reason="tuya_other")
        records, where = self._kept["devices"], self._kept["where"]
        can = [record for record in records if runs(record)]
        if not can:
            return self.async_abort(reason="tuya_none")
        if user_input is not None:
            await async_keep(self.hass, account, self._kept)
            if known:
                return self.async_update_reload_and_abort(
                    known, reason="tuya_read_again"
                )
            return self.async_create_entry(title="Tuya", data={KIND: TUYA})
        ready = [
            r for r in can if where.get(r["id"], ["", ""])[1] in VERSIONS or r["cid"]
        ]
        missing = [r for r in can if r not in ready]
        others = [r for r in records if not runs(r) and not is_hub(r)]
        return self.async_show_form(
            step_id="tuya_found",
            data_schema=vol.Schema({}),
            description_placeholders={
                "ready": str(len(ready)),
                "ready_names": _names(ready),
                "missing": str(len(missing)),
                "missing_names": _names(missing),
                "others": str(len(others)),
                "others_names": _names(others),
            },
        )
