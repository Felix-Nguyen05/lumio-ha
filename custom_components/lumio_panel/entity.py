# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Common identity and availability for Lumio entities."""

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.core import Context, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .client import LinkCommandError
from .const import DOMAIN, MANUFACTURER, SCREEN_PAGE
from .coordinator import LumioConfigEntry, LumioCoordinator
from .credentials import async_check_caller


def panel_time(seconds: int) -> datetime | None:
    """C-022b: 0 when the panel did not know the time."""
    try:
        return dt_util.utc_from_timestamp(seconds) if seconds else None
    except OverflowError, OSError, ValueError:
        return None


class LumioEntity(CoordinatorEntity[LumioCoordinator]):
    _attr_has_entity_name = True
    _caller: Context | None = None

    def __init__(self, coordinator: LumioCoordinator, key: str) -> None:
        super().__init__(coordinator)
        hello = coordinator.hello
        self._attr_unique_id = f"{hello.id}_{key}"
        self._attr_translation_key = key
        self._control = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hello.id)},
            name=hello.name,
            manufacturer=MANUFACTURER,
            model=hello.model,
            sw_version=hello.sw_version,
            configuration_url=f"homeassistant://{SCREEN_PAGE}/{hello.id}",
        )

    @callback
    def async_set_context(self, context: Context) -> None:
        """Home Assistant sets this right before each action on the entity."""
        super().async_set_context(context)
        self._caller = context

    async def async_check_caller(self, control: str | None = None) -> None:
        """Every action goes through here, by async_command or on its own."""
        await async_check_caller(
            self.hass,
            self._caller,
            self.coordinator.config_entry,
            control or self._control,
        )

    async def async_command(
        self,
        command: str,
        args: dict[str, Any],
        *,
        control: str | None = None,
        errors: Mapping[str, str] | None = None,
        **kwargs: Any,
    ) -> Any:
        """Dispatch a Link command and report failures through HA translations.

        `control` names the ACCESS row when it is not the entity's own; `errors` the
        words for what this command alone can answer.
        """
        await self.async_check_caller(control)
        try:
            return await self.coordinator.client.command(command, args, **kwargs)
        except LinkCommandError as err:
            code = (errors or {}).get(err.code) or (
                err.code
                if err.code
                in {
                    "unsupported",
                    "invalid_args",
                    "disconnected",
                    "timeout",
                    "stale_revision",
                    "screen_off",
                }
                else "command_failed"
            )
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key=code
            ) from None


class LumioControlEntity(LumioEntity):
    """An optional control or diagnostic backed by advertised panel state."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: LumioCoordinator,
        key: str,
        capability: str | None,
        state_key: str,
    ) -> None:
        super().__init__(coordinator, key)
        self.capability = capability
        self.state_key = state_key

    @staticmethod
    def has_panel_state(data: Mapping[str, Any], state_key: str) -> bool:
        return state_key in data

    @property
    def available(self) -> bool:
        return (
            super().available
            and (
                self.capability is None
                or self.capability in self.coordinator.hello.caps
            )
            and self.has_panel_state(self.coordinator.data, self.state_key)
        )

    @property
    def panel_value(self) -> Any:
        return self.coordinator.data.get(self.state_key)

    async def async_configure(self, value: Any) -> None:
        await self.async_command("config", {self.state_key: value})


def discover_cap(
    entry: LumioConfigEntry, capability: str, add: Callable[[], None]
) -> None:
    """Call `add` once, now or when an updated app first says it can do this."""
    coordinator, done = entry.runtime_data.coordinator, False

    @callback
    def look() -> None:
        nonlocal done
        if not done and capability in coordinator.hello.caps:
            done = True
            add()

    look()
    if not done:
        entry.async_on_unload(coordinator.async_add_listener(look))


def discover_controls(
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    entity_type: type[LumioControlEntity],
    definitions: Mapping[str, tuple[str | None, str]],
) -> None:
    """Discover once per key, including after a firmware upgrade or reconnect."""
    coordinator = entry.runtime_data.coordinator
    missing = dict(definitions)

    @callback
    def discover() -> None:
        entities: list[LumioControlEntity] = []
        for key, (cap, state_key) in tuple(missing.items()):
            if (
                cap is None or cap in coordinator.hello.caps
            ) and entity_type.has_panel_state(coordinator.data, state_key):
                entities.append(entity_type(coordinator, key, cap, state_key))
                del missing[key]
        if entities:
            async_add_entities(entities)

    discover()
    if missing:
        entry.async_on_unload(coordinator.async_add_listener(discover))


def follow_state(
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    domain: str,
    state_key: str,
    definitions: Mapping[str, Callable[[], LumioEntity]],
) -> None:
    """Entities that exist only while the panel gives this state.

    None takes them away: somebody switched the thing off at the panel. Switched on
    again they get their old entity ids and names back from the registry.
    """
    coordinator, made = entry.runtime_data.coordinator, False
    registry = er.async_get(coordinator.hass)

    @callback
    def look() -> None:
        nonlocal made
        if state_key not in coordinator.data:
            return
        if coordinator.data[state_key] is not None:
            if not made:
                made = True
                async_add_entities([make() for make in definitions.values()])
            return
        made = False
        for key in definitions:
            unique_id = f"{coordinator.hello.id}_{key}"
            if gone := registry.async_get_entity_id(domain, DOMAIN, unique_id):
                registry.async_remove(gone)

    look()
    entry.async_on_unload(coordinator.async_add_listener(look))
