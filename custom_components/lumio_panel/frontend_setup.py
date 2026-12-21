# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Register bundled assets and provision the shared Lumio dashboard."""

import asyncio
import logging
from pathlib import Path
from typing import Any, cast

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http.server import StaticPathConfig
from homeassistant.components.lovelace.const import (
    CONF_ALLOW_SINGLE_WORD,
    LOVELACE_DATA,
    ConfigNotFound,
)
from homeassistant.components.lovelace.dashboard import DashboardsCollection
from homeassistant.const import (
    EVENT_THEMES_UPDATED,
    MAJOR_VERSION,
    MINOR_VERSION,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.singleton import singleton
from homeassistant.helpers.storage import Store
from homeassistant.util.yaml import load_yaml_dict

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
_KEY = f"{DOMAIN}.dashboard"
_URL = "/lumio_panel_static"
# Bump ?v= when a module or anything it imports changes; tests read this tuple.
# PLAN-084: the small strategy module comes first, so HA finds its element within its 5
# s wait.
MODULE_URLS = (
    f"{_URL}/lumio-strategy.js?v=1",
    f"{_URL}/lumio-panel.js?v=27",
    f"{_URL}/lumio-room-card.js?v=18",
)
_PATH = "lumio"
# PLAN-084 T2: the sidebar's "Lumio" entry is a custom panel. HA imports its module when
# it is opened, also in a tab opened before Lumio was set up (extra modules load only
# with the page); it loads Lumio, then shows /lumio.
_HOME = "lumio-home"
_HOME_MODULE = f"{_URL}/lumio-home.js?v=2"
# Stored layout of the sidebar: 2 = the owned dashboard hides and the custom panel holds
# the entry.
_LAYOUT = 2
_STRATEGY = {"strategy": {"type": "custom:lumio"}}
_METADATA = {"title": "Lumio", "icon": "mdi:tablet-dashboard", "url_path": _PATH}


@singleton(_KEY)
async def async_register(
    hass: HomeAssistant,
) -> tuple[asyncio.Lock, Store[dict[str, Any]]]:
    assets = Path(__file__).with_name("frontend")
    palette = await hass.async_add_executor_job(
        load_yaml_dict, str(assets / "lumio-theme.yaml")
    )
    # BUG-1206-198: no month-long Cache-Control. HA puts it on every response of a
    # caching path, a 404 included (http/static.py CachingStaticResource), so a browser
    # kept a missing module after it came back; ?v= renames.
    await hass.http.async_register_static_paths(
        [StaticPathConfig(_URL, str(assets), cache_headers=False)]
    )

    @callback
    def add_theme(_event: Event | None = None) -> None:
        # Core replaces this mapping on frontend.reload_themes.
        themes = hass.data.get(frontend.DATA_THEMES)
        if themes is not None and "Lumio" not in themes:
            themes["Lumio"] = palette["Lumio"]
            hass.bus.async_fire(EVENT_THEMES_UPDATED)

    websocket_api.async_register_command(hass, _websocket_dashboard)

    # The panel_custom dependency sets up the frontend before Lumio.
    for url in MODULE_URLS:
        frontend.add_extra_js_url(hass, url)
    hass.bus.async_listen(EVENT_THEMES_UPDATED, add_theme)
    add_theme()
    return asyncio.Lock(), Store(hass, 1, _KEY)


@websocket_api.websocket_command({"type": f"{DOMAIN}/dashboard"})
@websocket_api.async_response
async def _websocket_dashboard(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """PLAN-084 S4: tell the strategy whether the Lumio dashboard option is on."""
    connection.send_result(msg["id"], {"enabled": await async_dashboard_enabled(hass)})


def _collection(hass: HomeAssistant) -> DashboardsCollection:
    # Core 2026.9 exposes the live collection on its bound list handler.
    # Guard the interface at runtime; a second collection would race HA's store.
    registered = hass.data.get(websocket_api.DOMAIN, {}).get("lovelace/dashboards/list")
    handler = registered[0] if registered else None
    collection = getattr(getattr(handler, "__self__", None), "storage_collection", None)
    if (MAJOR_VERSION, MINOR_VERSION) < (2026, 9) or not isinstance(
        collection, DashboardsCollection
    ):
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="dashboard_unavailable"
        )
    return collection


async def async_dashboard_enabled(hass: HomeAssistant) -> bool:
    store: Store[dict[str, Any]]
    _, store = hass.data[_KEY]
    return cast(bool, (await store.async_load() or {}).get("enabled", True))


async def async_ensure_dashboard(
    hass: HomeAssistant, *, enabled: bool | None = None
) -> None:
    """Provision once per HA or restore a missing dashboard on request."""
    lock: asyncio.Lock
    store: Store[dict[str, Any]]
    lock, store = hass.data[_KEY]
    async with lock:
        settings = await store.async_load() or {}
        if (
            enabled is None
            and settings.get("initialized")
            and not settings.get("pending_id")
            and settings.get("layout") == _LAYOUT
        ):
            await _async_sync_home(hass, settings)
            return
        requested = settings.get("enabled", True) if enabled is None else enabled
        try:
            await _configure_dashboard(hass, store, settings, requested)
        except HomeAssistantError:
            if enabled is not None:
                raise
            _LOGGER.warning(
                "Lumio dashboard setup unavailable; retry from integration options"
            )
            return
        settings = {
            **settings,
            "enabled": requested,
            "initialized": True,
            "layout": _LAYOUT,
        }
        await store.async_save(settings)
        await _async_sync_home(hass, settings)


async def _async_sync_home(hass: HomeAssistant, settings: dict[str, Any]) -> None:
    """Show the sidebar panel only for a dashboard Lumio still owns and hides."""
    dashboard = hass.data[LOVELACE_DATA].dashboards.get(_PATH)
    item = (dashboard.config or {}) if dashboard else {}
    wanted = bool(
        settings.get("enabled", True)
        and settings.get("owned_id")
        and settings["owned_id"] == item.get("id")
        and settings.get("owned_sidebar") is False
        and item.get("show_in_sidebar", True) is False
    )
    shown = frontend.async_panel_exists(hass, _HOME)
    if wanted and not shown:
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=_HOME,
            webcomponent_name="lumio-home",
            sidebar_title=_METADATA["title"],
            sidebar_icon=_METADATA["icon"],
            module_url=_HOME_MODULE,
            config={"modules": list(MODULE_URLS), "dashboard": f"/{_PATH}"},
        )
    elif shown and not wanted:
        frontend.async_remove_panel(hass, _HOME)


async def _configure_dashboard(
    hass: HomeAssistant,
    store: Store[dict[str, Any]],
    settings: dict[str, Any],
    enabled: bool,
) -> None:
    collection = _collection(hass)
    dashboards = hass.data[LOVELACE_DATA].dashboards
    dashboard = dashboards.get(_PATH)
    if dashboard is None:
        if not enabled:
            return
        if frontend.async_panel_exists(hass, _PATH):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="dashboard_unavailable"
            )
        item = await collection.async_create_item(
            {**_METADATA, CONF_ALLOW_SINGLE_WORD: True}
        )
        dashboard = dashboards[_PATH]
        settings["pending_id"] = item["id"]
        await store.async_save(settings.copy())

    item = dashboard.config or {}
    if item.get("id") and item["id"] == settings.get("pending_id"):
        if (
            all(item.get(k) == v for k, v in _METADATA.items())
            and not item.get("require_admin")
            and item.get("show_in_sidebar", True)
        ):
            try:
                content = await dashboard.async_load(False)
            except ConfigNotFound:
                await dashboard.async_save(_STRATEGY)
                content = _STRATEGY
            if content == _STRATEGY:
                settings["owned_id"] = item["id"]
                settings["owned_sidebar"] = True
        del settings["pending_id"]
    # Leave both content and sidebar metadata of user-owned/edited dashboards alone.
    if not settings.get("owned_id") or settings["owned_id"] != item.get("id"):
        return
    sidebar = item.get("show_in_sidebar", True)
    if (
        any(item.get(k) != v for k, v in _METADATA.items())
        or item.get("require_admin")
        or sidebar != settings.get("owned_sidebar", settings.get("enabled", True))
    ):
        settings.pop("owned_id")
        return
    if not sidebar:
        return
    # PLAN-084: the owned dashboard leaves the sidebar to the custom panel (on) or to
    # nothing (off).
    try:
        content = await dashboard.async_load(False)
    except ConfigNotFound:
        return
    if content == _STRATEGY:
        await collection.async_update_item(item["id"], {"show_in_sidebar": False})
        settings["owned_sidebar"] = False
