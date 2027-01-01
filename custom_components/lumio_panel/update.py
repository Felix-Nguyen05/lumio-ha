# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""App, Core and ROM OTA entities driven by Lumio Link state."""

import asyncio
import contextlib
import re
from datetime import datetime
from typing import TYPE_CHECKING, Any

from awesomeversion import AwesomeVersionCompareException
from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.restore_state import RestoredExtraData

from . import LumioData
from .const import (
    APP_ID,
    CORE_ID,
    DOMAIN,
    INSTALL_TIMEOUT,
    MIRROR_REPO,
    ROM_INSTALL_TIMEOUT,
    ROM_RELEASE_TAGS,
    START_TIMEOUT,
    UPDATE_ACTIVE,
)
from .coordinator import LumioConfigEntry
from .entity import LumioEntity, panel_time
from .manifest_store import held_back, needs_newer_core, package, rom_artifact

if TYPE_CHECKING:
    from .firmware import FirmwareStore

_RELEASES = f"https://github.com/{MIRROR_REPO}/releases/tag"
# Core 0.5.0 RomPolicy: the ROMs it can compare; anything else it refuses.
_ROM_INSTALLED = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(-dev)?")
_ROM_TARGET = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
# Core's ROM boot-loop codes: rescue reboots into recovery to restore the previous ROM.
_RESULTS = {
    "installed": "installed",
    "rolled_back": "rolled_back",
    "error:ROM_BOOT_LOOP": "rescue",
    "error:ROM_BOOT_LOOP_RESCUE_FAILED": "rescue_failed",
    # Core 0.5.0 RomPolicy: refuses an older ROM, or a ROM it cannot compare.
    "error:ROM_DOWNGRADE": "downgrade",
    "error:ROM_VERSION_UNKNOWN": "version_unknown",
    # Core 0.6.0: a ROM it took back before, and what recovery could not finish.
    "error:ROM_BLOCKED": "blocked",
    "error:ROM_RECOVERY_E1": "recovery_e1",
    "error:ROM_RECOVERY_E2": "recovery_e2",
    "error:ROM_RECOVERY_E3": "recovery_e3",
    "error:ROM_RECOVERY_E4": "recovery_e4",
    "error:ROM_RECOVERY_E5": "recovery_e5",
    # No fault: Core tries again by itself once the panel knows the time.
    "error:CLOCK_NOT_SET": "waiting_clock",
}
# Install failures with their own message instead of install_failed.
_FAILURE_KEYS = {
    "rolled_back": "update_rolled_back",
    "NEEDS_NEWER_UPDATER": "needs_cable",  # Core comes only with the ROM
    "ROM_BLOCKED": "rom_blocked",
    "ROM_RECOVERY_E1": "rom_recovery_e1",
    "ROM_RECOVERY_E2": "rom_recovery_e2",
    "ROM_RECOVERY_E3": "rom_recovery_e3",
    "ROM_RECOVERY_E4": "rom_recovery_e4",
    "ROM_RECOVERY_E5": "rom_recovery_e5",
    "CLOCK_NOT_SET": "clock_not_set",
    "ROM_DOWNGRADE": "rom_downgrade",
    "ROM_NOT_PUBLISHED": "rom_not_published",
    "ROM_VERSION_UNKNOWN": "rom_version_unknown",
    "not_started": "update_not_started",  # ours: Core did nothing with the command
}


PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_entities(
        LumioUpdateEntity(runtime, kind, identifier)
        for kind, identifier in (("app", APP_ID), ("core", CORE_ID), ("rom", None))
    )


class LumioUpdateEntity(LumioEntity, UpdateEntity):
    _attr_supported_features = (
        UpdateEntityFeature.INSTALL
        | UpdateEntityFeature.PROGRESS
        | UpdateEntityFeature.RELEASE_NOTES
    )

    def __init__(self, runtime: LumioData, kind: str, identifier: str | None) -> None:
        super().__init__(runtime.coordinator, kind)
        self.runtime = runtime
        self.kind = kind
        self.identifier = identifier
        self._timed_out = False
        self._owns_reported_update = False
        self._completion: asyncio.Future[str | None] | None = None
        if kind == "core":
            # Owner 2026-12-22: Core comes only with the ROM; shown, never installed.
            self._attr_supported_features = UpdateEntityFeature.PROGRESS

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self.coordinator.data.get("update_state") in UPDATE_ACTIVE:
            saved = await self.async_get_last_extra_data()
            if saved is not None:
                self._owns_reported_update = saved.as_dict().get("kind") == self.kind
        stores = self.runtime.rom_firmware.values() if self.kind == "rom" else ()
        for store in stores or (self.runtime.firmware,):
            self.async_on_remove(
                async_dispatcher_connect(self.hass, store.signal, self._store_changed)
            )
        self._tell_rom()

    @callback
    def _store_changed(self) -> None:
        self.async_write_ha_state()
        self._tell_rom()

    @callback
    def _tell_rom(self) -> None:
        """The panel hears once of a ROM this entity offers (C-022c)."""
        if self.kind == "rom" and not self.in_progress and self.state == STATE_ON:
            self.coordinator.async_tell_rom(self._artifact()["versionName"])

    @property
    def store(self) -> FirmwareStore | None:
        """The ROM channel follows the board the panel reports; none: no offer."""
        if self.kind != "rom":
            return self.runtime.firmware
        board = self.coordinator.data.get("board")
        return self.runtime.rom_firmware.get(f"rom-{board}")

    @property
    def available(self) -> bool:
        return super().available and self.store is not None

    @property
    def extra_restore_state_data(self) -> RestoredExtraData | None:
        if self.in_progress:
            return RestoredExtraData({"kind": self.kind})
        return None

    async def async_will_remove_from_hass(self) -> None:
        if self._completion is not None and not self._completion.done():
            self._completion.set_result("disconnected")
        await super().async_will_remove_from_hass()

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Last OTA outcome Core reported for this kind (PLAN-040 O-5, C-022b)."""
        phase = self.coordinator.data.get("update_state") or ""
        kind = self.coordinator.data.get("update_kind")
        if kind is None and phase.startswith(("error:ROM_", "error:CLOCK_")):
            kind = "rom"  # Link v1 omits the kind; only ROM reports these codes.
        last = (self.coordinator.data.get("update_last") or {}).get(self.kind)
        kept = last and (
            f"error:{last['code']}" if last["result"] == "error" else last["result"]
        )
        if kind != self.kind or not (phase in _RESULTS or phase.startswith("error:")):
            if not kept:
                return None
            phase = kept
        attributes = {
            "last_result": _RESULTS.get(phase, "error"),
            "last_error": phase.removeprefix("error:")
            if phase[:6] == "error:"
            else None,
        }
        if last and phase == kept:  # else it tells of the update before this one
            attributes |= {
                "last_from": last["from"] or None,
                "last_to": last["to"] or None,
                "last_time": panel_time(last["t"]),
            }
        return attributes

    @property
    def installed_version(self) -> str | None:
        # Panel 0.5.0 sends "" when ro.lumio.rom.version is missing (stock ROM);
        # older panels sent Build.DISPLAY. Core cannot compare either, so HA shows
        # "unknown" instead of offering an update Core would refuse.
        version: str | None = self.coordinator.data.get(f"{self.kind}_version")
        if self.kind == "rom" and not (version and _ROM_INSTALLED.fullmatch(version)):
            return None
        return version or None

    def _artifact(self) -> dict[str, Any]:
        store = self.store
        if store is None or self.kind == "core":
            return {}
        manifest = store.latest_manifest() or {}
        if self.kind == "rom":
            if not manifest and store.nothing_published:
                return {"versionName": self.installed_version}
            item = rom_artifact(manifest)
        else:
            assert self.identifier is not None  # only the ROM entity has none
            item = package(manifest, self.identifier)
        if item is None:
            return {}
        installed = self.installed_version
        # C-041: a board that is unknown is on no list, as in Core.
        board = self.coordinator.data.get("board")
        elsewhere = "boards" in item and board not in item["boards"]
        # Rollout 1-99: Core decides, by an ID of the panel that HA does not know.
        core = self.coordinator.data.get("core_version")
        if elsewhere or held_back(item) or needs_newer_core(item, core):
            return {"versionName": installed}
        with contextlib.suppress(AwesomeVersionCompareException, KeyError):
            # update.install only compares for equality: an older release must not
            # even be the latest version, or it could be installed from there.
            if installed and self.version_is_newer(installed, item["versionName"]):
                return {"versionName": installed}
        return item

    @property
    def latest_version(self) -> str | None:
        if self.kind == "core":
            return self.installed_version
        version: str | None = self._artifact().get("versionName")
        if version == self.installed_version:
            return version
        if self.kind == "rom" and version and not _ROM_TARGET.fullmatch(version):
            return None  # Core answers ROM_VERSION_UNKNOWN; do not offer it
        return self.installed_version if self.taken_back else version

    @property
    def taken_back(self) -> bool:
        """The panel went back from the very ROM on offer: Core answers ROM_BLOCKED."""
        # shortcut: by versionCode, the event has no SHA-256; a ROM built again under
        # the same number is offered only once the panel runs another ROM.
        back = self.coordinator.rom_rollback if self.kind == "rom" else None
        return back is not None and back["code"] == self._artifact().get(
            "versionCode", 0
        )

    @property
    def release_summary(self) -> str | None:
        return (self._artifact().get("notes") or "")[:255] or None

    async def async_release_notes(self) -> str | None:
        notes: str | None = self._artifact().get("notes")
        return notes

    @property
    def release_url(self) -> str | None:
        """What is new, on the page of the release; a manifest often has no notes."""
        item = self._artifact()
        if self.kind != "rom" or "board" not in item:
            return None
        board = item["board"]
        # The P1 (4G) has releases of its own, see ROM_RELEASE_TAGS.
        suffix = f"-p1-{board}" if f"rom-{board}" in ROM_RELEASE_TAGS else ""
        return f"{_RELEASES}/v{item['versionName']}{suffix}"

    @property
    def in_progress(self) -> bool:
        state = self.coordinator.data
        if state.get("update_state") in UPDATE_ACTIVE:
            if self._timed_out:
                return False
            kind: str | None = state.get("update_kind")
            if kind is not None:
                return kind == self.kind
            if self.runtime.active_update is None:
                return self._owns_reported_update
        return self.runtime.active_update == self.kind

    @property
    def update_percentage(self) -> int | None:
        if (
            self.in_progress
            and self.coordinator.data.get("update_state") in UPDATE_ACTIVE
        ):
            return self.coordinator.data.get("update_progress")
        return None

    @callback
    def _handle_coordinator_update(self) -> None:
        state = self.coordinator.data
        if state.get("update_state") not in UPDATE_ACTIVE:
            self._timed_out = False
            self._owns_reported_update = False
        elif state.get("update_kind") not in (None, self.kind):
            self._owns_reported_update = False
        super()._handle_coordinator_update()
        self._tell_rom()

    async def async_install(  # noqa: PLR0915 -- one waiter with its two callbacks
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        state = self.coordinator.data
        if not self.coordinator.available:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        if self.runtime.active_update or state.get("update_state") in UPDATE_ACTIVE:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="busy")
        target = version or (
            self._artifact()["versionName"]  # asked for all the same: Core decides
            if self.taken_back
            else self.latest_version
        )
        done: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()
        initial_revision = self.coordinator.client.update_state_revision
        started = late = False

        @callback
        def observe() -> None:
            nonlocal started
            if done.done() or not self.coordinator.available:
                return
            phase = self.coordinator.data.get("update_state", "")
            started = started or phase in UPDATE_ACTIVE
            if self.coordinator.client.update_state_revision != initial_revision and (
                phase == "rolled_back" or phase.startswith("error:")
            ):
                done.set_result(phase.removeprefix("error:"))
            elif self.installed_version == target and (
                self.kind != "rom" or phase == "installed"
            ):
                done.set_result(None)
            elif self.installed_version != target and (
                phase == "idle" if started else late
            ):
                # Core had nothing to install, or refused (the panel reports a refusal,
                # or the same error again, as no change at all).
                error = phase.startswith("error:")
                done.set_result(
                    phase.removeprefix("error:") if error else "not_started"
                )

        @callback
        def give_up_start(_now: datetime) -> None:
            nonlocal late
            late = True
            observe()

        unsubscribe = self.coordinator.async_add_listener(observe)
        cancel_start = async_call_later(self.hass, START_TIMEOUT, give_up_start)
        self.runtime.active_update = self.kind
        self._completion = done
        self._timed_out = False
        self.async_write_ha_state()
        try:
            async with asyncio.timeout(
                ROM_INSTALL_TIMEOUT if self.kind == "rom" else INSTALL_TIMEOUT
            ):
                await self.async_command(
                    "update_check", {"kind": self.kind, "version": target}
                )
                observe()
                failure = await done
                if failure == "disconnected":
                    raise HomeAssistantError(
                        translation_domain=DOMAIN, translation_key="disconnected"
                    )
                if failure in _FAILURE_KEYS:
                    raise HomeAssistantError(
                        translation_domain=DOMAIN,
                        translation_key=_FAILURE_KEYS[failure],
                    )
                if failure:
                    raise HomeAssistantError(
                        translation_domain=DOMAIN,
                        translation_key="install_failed",
                    )
        except TimeoutError:
            if self.kind == "rom":
                # Only the HA waiter expired. Link v1 may omit the ongoing OTA's kind.
                self._owns_reported_update = (
                    self.coordinator.data.get("update_state") in UPDATE_ACTIVE
                    and self.in_progress
                )
            else:
                self._timed_out = True
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="install_timeout"
            ) from None
        finally:
            unsubscribe()
            cancel_start()
            self.runtime.active_update = None
            self._completion = None
            self.async_write_ha_state()
