# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Register bundled assets and keep the Lumio theme file. Dashboards are the user's."""

import hashlib
import logging
import re
from pathlib import Path
from typing import Any

from homeassistant.components import (
    frontend,
    panel_custom,
    persistent_notification,
)
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.file import write_utf8_file_atomic
from homeassistant.util.hass_dict import HassKey

from .const import (
    ADD_DASHBOARD,
    DASHBOARD_HINT,
    DOMAIN,
    SCREEN_PAGE,
    STATIC_URL,
)

_LOGGER = logging.getLogger(__name__)
_URL = STATIC_URL
_SERVED: HassKey[bool] = HassKey(f"{DOMAIN}_static")
# Bump ?v= when a module or anything it imports changes; tests read this tuple.
# PLAN-084: the small strategy module comes first, so HA finds its element within its 5
# s wait.
MODULE_URLS = (
    f"{_URL}/lumio-strategy.js?v=19",
    f"{_URL}/lumio-panel.js?v=45",
    f"{_URL}/lumio-room-card.js?v=31",
    f"{_URL}/lumio-store.js?v=12",
)
_ASSETS = Path(__file__).with_name("frontend")

# Up to 0.5.16 Lumio created a dashboard at /lumio, hid it and showed this custom panel
# in the sidebar instead. New installs get neither; the store keeps what was created.
_DASHBOARD_STORE = f"{DOMAIN}.dashboard"
_PATH = "lumio"
_HOME = "lumio-home"
_HOME_MODULE = f"{_URL}/lumio-home.js?v=20"
_ADD_MODULE = f"{_URL}/lumio-add.js?v=2"
_SCREEN_MODULE = f"{_URL}/lumio-screen-page.js?v=1"

THEME_FILE = "lumio_panel.yaml"
_THEME_MARK = "# Written by the Lumio Panel integration"
_USER_THEME = re.compile(r"""^["']?Lumio["']?\s*:""", re.MULTILINE)


async def async_serve(hass: HomeAssistant) -> None:
    """Serve frontend/. A first pairing shows its pictures before Lumio is set up."""
    if hass.data.get(_SERVED):
        return
    hass.data[_SERVED] = True
    # BUG-1206-198: no month-long Cache-Control. HA puts it on every response of a
    # caching path, a 404 included (http/static.py CachingStaticResource), so a browser
    # kept a missing module after it came back; ?v= renames.
    await hass.http.async_register_static_paths(
        [StaticPathConfig(_URL, str(_ASSETS), cache_headers=False)]
    )


async def async_register(hass: HomeAssistant) -> None:
    await async_serve(hass)
    # The panel_custom dependency sets up the frontend before Lumio.
    for url in MODULE_URLS:
        frontend.add_extra_js_url(hass, url)
    # C-045: no title, so no sidebar entry; only the links Lumio shows open it.
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=ADD_DASHBOARD,
        webcomponent_name="lumio-add",
        module_url=_ADD_MODULE,
        config={"modules": list(MODULE_URLS)},
        require_admin=True,
    )
    # The device page of a panel links here (entity.py): its page on Lumio's dashboard,
    # or the same page by itself in a home without one. Hidden like the one above.
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=SCREEN_PAGE,
        webcomponent_name="lumio-screen-page",
        module_url=_SCREEN_MODULE,
        config={"modules": list(MODULE_URLS)},
        require_admin=True,
    )
    await _async_restore_home(hass)


async def _async_restore_home(hass: HomeAssistant) -> None:
    """Keep the sidebar entry of a dashboard an earlier release created and hid."""
    store: Store[dict[str, Any]] = Store(hass, 1, _DASHBOARD_STORE)
    settings = await store.async_load() or {}
    if (
        settings.get("owned_id")
        and settings.get("owned_sidebar") is False
        and settings.get("enabled", True)
        and frontend.async_panel_exists(hass, _PATH)
        and not frontend.async_panel_exists(hass, _HOME)
    ):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=_HOME,
            webcomponent_name="lumio-home",
            sidebar_title="Lumio",
            sidebar_icon="mdi:tablet-dashboard",
            module_url=_HOME_MODULE,
            config={"modules": list(MODULE_URLS), "dashboard": f"/{_PATH}"},
        )


async def async_hint_dashboard(hass: HomeAssistant) -> None:
    """Say once, at the first pairing, how to add the dashboard."""
    # A second panel, or anything in the store (our mark, or the dashboard an earlier
    # release created), means this home is not new to Lumio.
    store: Store[dict[str, Any]] = Store(hass, 1, _DASHBOARD_STORE)
    if (
        hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        or await store.async_load()
    ):
        return
    await store.async_save({"hinted": True})
    title, message = DASHBOARD_HINT[
        "vi" if (hass.config.language or "").startswith("vi") else "en"
    ]
    persistent_notification.async_create(hass, message, title, "lumio_dashboard_hint")


def _theme_text() -> str:
    source = (_ASSETS / "lumio-theme.yaml").read_text(encoding="utf-8")
    return (
        f"{_THEME_MARK}: it is rewritten on updates and deleted with the last "
        f"panel.\n{source}"
    )


def _config_mark(path: Path) -> str:
    return hashlib.sha256(path.read_bytes() if path.is_file() else b"").hexdigest()


def _sync_theme(folder: Path, wanted: str | None) -> bool:
    """Write or delete (None) Lumio's own theme file; True when the disk changed."""
    path = folder / THEME_FILE
    current = path.read_text(encoding="utf-8") if path.is_file() else None
    if current is not None and not current.startswith(_THEME_MARK):
        return False  # the user's file happens to have our name
    # A "Lumio" theme of the user's own wins: HA merges the folder by theme name.
    if wanted is not None and any(
        _USER_THEME.search(other.read_text(encoding="utf-8", errors="replace"))
        for other in folder.rglob("*.yaml")
        if other != path
    ):
        wanted = None
    if wanted == current:
        return False
    if wanted is None:
        path.unlink()
    else:
        folder.mkdir(exist_ok=True)
        write_utf8_file_atomic(str(path), wanted)
    return True


async def async_sync_theme(hass: HomeAssistant, *, remove: bool = False) -> None:
    """Keep themes/lumio_panel.yaml current, then let the frontend reload its themes."""
    folder = Path(hass.config.path("themes"))
    store: Store[dict[str, str]] = Store(hass, 1, f"{DOMAIN}.theme")
    wanted = None

    async def reload() -> None:
        await hass.services.async_call("frontend", "reload_themes", blocking=True)

    try:
        if remove:
            await store.async_remove()
        else:
            wanted = await hass.async_add_executor_job(_theme_text)
            refused = {
                "theme": wanted,
                "config": await hass.async_add_executor_job(
                    _config_mark, Path(hass.config.path("configuration.yaml"))
                ),
            }
            if await store.async_load() == refused:
                return
        if not await hass.async_add_executor_job(_sync_theme, folder, wanted):
            return
        try:
            await reload()
        except HomeAssistantError:
            if wanted is None:
                raise
            # `themes: !include_dir_named themes` takes each file for one theme's
            # variables. Ours then makes the whole frontend configuration invalid, and
            # HA would start in recovery mode: take the file away again.
            await hass.async_add_executor_job(_sync_theme, folder, None)
            await reload()
            # Fine without it, so this file is the problem: do not write it again until
            # the theme or configuration.yaml changes.
            await store.async_save(refused)
            _LOGGER.warning(
                "Home Assistant does not accept themes/%s with your `themes:` line, so "
                "it was removed; the Lumio dashboard uses its built-in colours",
                THEME_FILE,
            )
    except (OSError, ValueError, HomeAssistantError) as err:
        # Read-only folder or broken user YAML: the cards bring the colours themselves.
        _LOGGER.warning("Could not update the Lumio theme: %s", err)
