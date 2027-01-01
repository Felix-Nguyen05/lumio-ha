# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""The room and the name of a panel, asked once: here or on the panel.

"Turn off all the lights" means the room of the panel, so Home Assistant has to know it.
What was chosen in the panel's own first setup used to stay on the panel (C-045).
"""

from collections import Counter
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN
from .entries import panel_entries

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

STATE, NAME = "area_id", "panel_name"  # in the panel's state
# In entry data: the panel's answers that were last looked at.
_TAKEN, _NAMED = "panel_area", "panel_name"
_OLD_NAME = "Lumio Panel"  # every panel said this before C-045


@callback
def device_of(hass: HomeAssistant, entry: LumioConfigEntry) -> dr.DeviceEntry | None:
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.unique_id), entry.entry_id
    )


@callback
def room(hass: HomeAssistant, entry: LumioConfigEntry) -> ar.AreaEntry | None:
    device = device_of(hass, entry)
    if device is None or device.area_id is None:
        return None
    return ar.async_get(hass).async_get_area(device.area_id)


@callback
def labels(hass: HomeAssistant) -> dict[str, dict[str, str | None]]:
    """Entry id -> how to name the panel: as the owner did, and never two alike."""
    names = {}
    for entry in panel_entries(hass, include_ignore=False):
        device, area = device_of(hass, entry), room(hass, entry)
        name = (device and (device.name_by_user or device.name)) or entry.title
        names[entry] = (name, area.name if area else None)
    alike = Counter(names.values())
    return {
        entry.entry_id: {
            "label": name
            if alike[name, area] == 1
            else f"{name} ({str(entry.unique_id)[-4:]})",
            "area": area,
        }
        for entry, (name, area) in names.items()
    }


@callback
def full_names(hass: HomeAssistant) -> dict[str, str]:
    """The same in one text, with the room where the name does not say it."""
    return {
        entry_id: f"{name} · {area}"
        if area and area.casefold() not in str(name).casefold()
        else str(name)
        for entry_id, (name, area) in (
            (entry_id, (found["label"], found["area"]))
            for entry_id, found in labels(hass).items()
        )
    }


def _plain(text: str) -> str:
    """Without "room", which one says and the other writes, or the other way round."""
    words = " ".join(text.casefold().split())
    return words.removeprefix("phòng ").removesuffix(" room")


@callback
def is_meant(
    hass: HomeAssistant, entry: LumioConfigEntry, name: str, said: str
) -> bool:
    """What was said is the name of the panel, or of its room."""
    names = {name}
    if area := room(hass, entry):
        names |= {area.name, *(a for a in area.aliases if isinstance(a, str))}
    return _plain(said) in map(_plain, names)


@callback
def suggested(hass: HomeAssistant, entry: LumioConfigEntry) -> str | None:
    """The room it has, else the one a panel named after a room hangs in."""
    if found := room(hass, entry):
        return found.id
    named = ar.async_get(hass).async_get_area_by_name(entry.title)
    return named.id if named else None


@callback
def async_set(hass: HomeAssistant, entry: LumioConfigEntry, area_id: str) -> None:
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.unique_id)}
    )
    dr.async_get(hass).async_update_device(device.id, area_id=area_id)


@callback
def async_take(
    hass: HomeAssistant, entry: LumioConfigEntry, state: dict[str, Any]
) -> None:
    """Use the room and the name chosen on the panel, once for each answer."""
    area_id, name = state.get(STATE), state.get(NAME)
    new_room = area_id is not None and entry.data.get(_TAKEN) != area_id
    known = entry.data.get(_NAMED)
    new_name = name is not None and name != known
    if not new_room and not new_name:
        return
    device = device_of(hass, entry)
    if device is None:  # the first state comes before the entities; the next one does
        return
    devices, data, title = dr.async_get(hass), dict(entry.data), entry.title
    if new_room:  # a room set in Home Assistant wins
        if device.area_id is None and ar.async_get(hass).async_get_area(area_id):
            devices.async_update_device(device.id, area_id=area_id)
        data[_TAKEN] = area_id
    if new_name:  # so does a name typed there
        devices.async_update_device(device.id, name=name)
        if title == (known or _OLD_NAME):
            title = name
        data[_NAMED] = name
    hass.config_entries.async_update_entry(entry, data=data, title=title)
