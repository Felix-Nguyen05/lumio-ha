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
    ROM_INSTALL_TIMEOUT,
    START_TIMEOUT,
)
from .coordinator import LumioConfigEntry
from .entity import LumioEntity
from .manifest_store import package, rom_artifact

if TYPE_CHECKING:
    from .firmware import FirmwareStore

_ACTIVE = {"checking", "downloading", "verifying", "installing"}
# Core 0.5.0 RomPolicy: the ROMs it can compare; anything else it refuses.
_ROM_INSTALLED = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(-dev)?")
_ROM_TARGET = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
MIN_ROM_BATTERY = 30
# Core's ROM boot-loop codes: rescue reboots into recovery to restore the previous ROM.
_RESULTS = {
    "installed": "installed",
    "rolled_back": "rolled_back",
    "error:ROM_BOOT_LOOP": "rescue",
    "error:ROM_BOOT_LOOP_RESCUE_FAILED": "rescue_failed",
    # Core 0.5.0 RomPolicy: refuses an older ROM, or a ROM it cannot compare.
    "error:ROM_DOWNGRADE": "downgrade",
    "error:ROM_VERSION_UNKNOWN": "version_unknown",
}
# Install failures with their own message instead of install_failed ({code}).
_FAILURE_KEYS = {
    "ROM_DOWNGRADE": "rom_downgrade",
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
        if self.coordinator.data.get("update_state") in _ACTIVE:
            saved = await self.async_get_last_extra_data()
            if saved is not None:
                self._owns_reported_update = saved.as_dict().get("kind") == self.kind
        stores = self.runtime.rom_firmware.values() if self.kind == "rom" else ()
        for store in stores or (self.runtime.firmware,):
            self.async_on_remove(
                async_dispatcher_connect(
                    self.hass, store.signal, self.async_write_ha_state
                )
            )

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
        """Last OTA outcome Core reported for this kind (PLAN-040 O-5)."""
        phase = self.coordinator.data.get("update_state") or ""
        kind = self.coordinator.data.get("update_kind")
        if kind is None and phase.startswith("error:ROM_"):
            kind = "rom"  # Link v1 omits the kind; only ROM reports these codes.
        if kind != self.kind or not (phase in _RESULTS or phase.startswith("error:")):
            return None
        return {
            "last_result": _RESULTS.get(phase, "error"),
            "last_error": phase.removeprefix("error:")
            if phase[:6] == "error:"
            else None,
        }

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
        if self.kind == "core":
            return {}
        store = self.store
        if store is None or not store.published:
            return {}  # a closed channel offers nothing, whatever is on the network
        manifest = store.latest_manifest() or {}
        if self.kind == "rom":
            item = rom_artifact(manifest)
        else:
            assert self.identifier is not None  # only the ROM entity has none
            item = package(manifest, self.identifier)
        if item is None:
            return {}
        installed = self.installed_version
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
        if self.kind == "rom" and version and not _ROM_TARGET.fullmatch(version):
            return None  # Core answers ROM_VERSION_UNKNOWN; do not offer it
        return version

    @property
    def release_summary(self) -> str | None:
        return (self._artifact().get("notes") or "")[:255] or None

    async def async_release_notes(self) -> str | None:
        notes: str | None = self._artifact().get("notes")
        return notes

    @property
    def in_progress(self) -> bool:
        state = self.coordinator.data
        if state.get("update_state") in _ACTIVE:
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
        if self.in_progress and self.coordinator.data.get("update_state") in _ACTIVE:
            return self.coordinator.data.get("update_progress")
        return None

    @callback
    def _handle_coordinator_update(self) -> None:
        state = self.coordinator.data
        if state.get("update_state") not in _ACTIVE:
            self._timed_out = False
            self._owns_reported_update = False
        elif state.get("update_kind") not in (None, self.kind):
            self._owns_reported_update = False
        super()._handle_coordinator_update()

    async def async_install(  # noqa: PLR0915 -- one waiter with its two callbacks
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        state = self.coordinator.data
        if not self.coordinator.available:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        if self.runtime.active_update or state.get("update_state") in _ACTIVE:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="busy")
        # C-013: wall_dummy/no_battery panels run on mains and send battery = null,
        # so the battery rule would block them forever. Older panels omit the key.
        if self.kind == "rom" and state.get("power_mode", "battery") == "battery":
            battery = state.get("battery")
            if state.get("charging") is not True and (
                battery is None or battery < MIN_ROM_BATTERY
            ):
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="rom_low_battery"
                )
        target = version or self.latest_version
        done: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()
        initial_revision = self.coordinator.client.update_state_revision
        started = late = False

        @callback
        def observe() -> None:
            nonlocal started
            if done.done() or not self.coordinator.available:
                return
            phase = self.coordinator.data.get("update_state", "")
            started = started or phase in _ACTIVE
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
                        translation_placeholders={"code": failure},
                    )
        except TimeoutError:
            if self.kind == "rom":
                # Only the HA waiter expired. Link v1 may omit the ongoing OTA's kind.
                self._owns_reported_update = (
                    self.coordinator.data.get("update_state") in _ACTIVE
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
