# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel switch entities discovered from the authenticated state."""

import time
from collections.abc import Mapping
from importlib import import_module
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntry
from homeassistant.const import STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .analytics import CRASH, DATA_KEY, USAGE
from .const import CAP_ANALYTICS, DOMAIN, POLICY_VERSION
from .coordinator import LumioConfigEntry
from .entity import LumioControlEntity, LumioEntity, discover_cap, discover_controls
from .entries import is_tuya
from .protocol import CAP_LIVE
from .services import CAP_SIMPLE_MODE, simple_mode_signal

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    if is_tuya(entry):
        entry.runtime_data.async_add("switch", async_add_entities)
        return
    discover_controls(
        entry,
        async_add_entities,
        LumioSwitch,
        {key: ("config", key) for key in ("screensaver", "sfx", "camera")},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioRailSwitch,
        {key: ("config", key) for key in ("rail_mic", "rail_motion", "flip_180")},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioAnalyticsSwitch,
        {"share_analytics": (CAP_ANALYTICS, "analytics")},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioCrashReportSwitch,
        {"share_crash_reports": (CAP_ANALYTICS, "analytics")},
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioVisibilitySwitch,
        {
            "show_settings": ("settings_visible", "settings_visible"),
            "allow_edit": ("edit_visible", "edit_visible"),
        },
    )
    discover_controls(
        entry,
        async_add_entities,
        LumioMaintenanceSwitch,
        {"maintenance": ("maintenance", "maintenance")},
    )
    coordinator = entry.runtime_data.coordinator
    if CAP_SIMPLE_MODE in coordinator.hello.caps:
        async_add_entities([LumioSimpleModeSwitch(coordinator, CAP_SIMPLE_MODE)])
    discover_cap(
        entry,
        CAP_LIVE,
        lambda: async_add_entities([LumioLiveSwitch(coordinator, "live")]),
    )


class LumioSimpleModeSwitch(LumioEntity, SwitchEntity, RestoreEntity):
    """PLAN-050 B11 (C-012): the panel does not report the mode, so keep HA's last."""

    _attr_assumed_state = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_is_on = False

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._attr_is_on = last.state == STATE_ON
        # lumio_panel.set_simple_mode reports what it sent through this signal.
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                simple_mode_signal(self.coordinator.config_entry.entry_id),
                self._sent,
            )
        )

    @callback
    def _sent(self, enabled: bool) -> None:
        self._attr_is_on = enabled
        self.async_write_ha_state()

    async def _set(self, enabled: bool) -> None:
        await self.async_command(CAP_SIMPLE_MODE, {"enabled": enabled})
        self._sent(enabled)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class LumioLiveSwitch(LumioEntity, SwitchEntity):
    """C-076: talk live with Gemini, or ask the assistant one question at a time.

    The setting is Home Assistant's own, the same one the panel and its page change.
    """

    _attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._changed
            )
        )

    @callback
    def _changed(self, _change: Any, entry: ConfigEntry) -> None:
        if entry is self.coordinator.config_entry:
            self.async_write_ha_state()

    @property
    def _live(self) -> Mapping[str, Any] | None:
        voice: Mapping[str, Any] = self.coordinator.config_entry.data.get("voice") or {}
        return {"on": False, **(voice.get("live") or {})} if voice else None

    @property
    def available(self) -> bool:
        return self._live is not None  # also while the panel is away: it follows later

    @property
    def is_on(self) -> bool:
        return bool(self._live and self._live["on"])

    async def _set(self, on: bool) -> None:
        await self.async_check_caller()
        # voice.py brings in Home Assistant's voice pipeline: not before it is needed.
        voice = await self.hass.async_add_import_executor_job(
            import_module, ".voice", __package__
        )
        if on and not (self._live or {}).get("agreed"):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="live_first_time"
            )
        await voice.async_set_live(self.hass, self.coordinator.config_entry, {"on": on})

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class LumioVisibilitySwitch(LumioControlEntity, SwitchEntity):
    """Show Settings / allow layout editing on the panel; it reports the state back.

    Panels without the command never get the switch; the matching service fails
    with `unsupported` instead.
    """

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        on: bool | None = self.panel_value
        return on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_command(self.state_key, {"visible": True})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_command(self.state_key, {"visible": False})


class LumioMaintenanceSwitch(LumioControlEntity, SwitchEntity):
    """C-046: the panel shows "Under maintenance" and takes no other touches.

    Its PIN ends it too, so what counts is what the panel reports. The action
    lumio_panel.set_maintenance also gives a reason and an expected end.
    """

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        return (self.panel_value or {}).get("on") is True

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self.panel_value or {}
        return {
            "reason": state.get("reason"),
            **{
                key: dt_util.utc_from_timestamp(state[key]) if state.get(key) else None
                for key in ("until", "since")
            },
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        if not self.is_on:  # sent again it would drop the reason
            await self.async_command("maintenance", {"enabled": True})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_command("maintenance", {"enabled": False})


class LumioSwitch(LumioControlEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        on: bool | None = self.panel_value
        return on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_configure(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_configure(False)


class LumioRailSwitch(LumioSwitch):
    """Panel display options, created only when the panel reports the key.

    LM-2612-0306: the rail's microphone button / motion dot (C-025).
    LM-2612-0303: turn the screen 180°, only on a ROM that supports it (C-027).
    """

    _attr_entity_category = EntityCategory.CONFIG


class LumioAnalyticsSwitch(LumioControlEntity, SwitchEntity):
    """PLAN-048 Q5: HA may turn sharing off, or back on for a policy once accepted.

    This box is periodic usage stats (`consent`/`rev`); PLAN-050 B02 adds the
    crash-report box below.
    """

    _kind = USAGE
    _on_key = "consent"
    _rev_key = "rev"

    @property
    def is_on(self) -> bool:
        state = self.panel_value or {}
        return state.get(self._on_key) is True and state.get("policy") == POLICY_VERSION

    async def _set(self, consent: bool) -> None:
        analytics = self.hass.data[DATA_KEY]
        device_id = self.coordinator.client.device_id
        state = self.panel_value or {}
        rev = max(int(time.time() * 1000), state.get(self._rev_key, 0) + 1)
        args: dict[str, Any] = {
            "consent": consent,
            "rev": rev,
            "policy": POLICY_VERSION,
        }
        if self._kind == CRASH:
            args["kind"] = CRASH  # Omitted for usage: older panels reject the key.
        await self.async_command("set_analytics", args)
        if self._kind == CRASH:
            mirror = {**state, "crash": consent, "crash_rev": rev}
        else:
            mirror = {"consent": consent, "rev": rev, "policy": POLICY_VERSION}
        analytics.sync_state(device_id, {"policy": POLICY_VERSION, **mirror})

    async def async_turn_on(self, **kwargs: Any) -> None:
        device_id = self.coordinator.client.device_id
        if not self.hass.data[DATA_KEY].can_enable(device_id, self._kind):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="analytics_consent_on_panel"
            )
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class LumioCrashReportSwitch(LumioAnalyticsSwitch):
    """PLAN-050 B02: the separate "send each crash report" box."""

    _kind = CRASH
    _on_key = "crash"
    _rev_key = "crash_rev"

    @staticmethod
    def has_panel_state(data: Mapping[str, Any], state_key: str) -> bool:
        # Only panels that report the crash box (newer apps) get this switch.
        return "crash" in (data.get(state_key) or {})
