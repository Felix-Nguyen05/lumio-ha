# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Panel touches (card, scene, unlock, page) as one event entity for automations."""

from homeassistant.components.event import EventEntity
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    EVENT_CARD_TAPPED,
    EVENT_PAGE_CHANGED,
    EVENT_SCENE_ACTIVATED,
    EVENT_UNLOCK_HELD,
)
from .coordinator import LumioConfigEntry
from .device_trigger import CAP_EVENTS
from .entity import LumioEntity

PARALLEL_UPDATES = 0
_BUS_EVENTS = {
    EVENT_CARD_TAPPED: "card_tapped",
    EVENT_SCENE_ACTIVATED: "scene_activated",
    EVENT_UNLOCK_HELD: "unlock_held",
    EVENT_PAGE_CHANGED: "page_changed",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LumioConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    # shortcut: checked at setup only; a firmware that gains the cap shows the
    # entity after the next reload (OTA install reconnects and reloads the entry).
    if CAP_EVENTS in coordinator.hello.caps:
        async_add_entities([LumioPanelEvent(coordinator, "panel_event")])


class LumioPanelEvent(LumioEntity, EventEntity):
    _attr_event_types = list(_BUS_EVENTS.values())

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        for bus_event in _BUS_EVENTS:
            self.async_on_remove(
                self.hass.bus.async_listen(bus_event, self._handle_bus_event)
            )

    @callback
    def _handle_bus_event(self, event: Event) -> None:
        data = dict(event.data)
        if data.pop("device_id", None) != self.coordinator.client.device_id:
            return
        self._trigger_event(_BUS_EVENTS[str(event.event_type)], data)
        self.async_write_ha_state()
