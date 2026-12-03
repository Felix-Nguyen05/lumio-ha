# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Set up Lumio Panel entries. Wire protocol helpers can also be used without HA."""

import shutil
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Type-only: standalone protocol consumers import this package without HA.
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

    from .client import LumioLinkClient
    from .coordinator import LumioConfigEntry, LumioCoordinator
    from .firmware import FirmwareStore

from .const import DOMAIN

# Standalone protocol consumers import this package without Home Assistant.
try:
    from homeassistant.helpers import config_validation as cv
except ImportError:  # pragma: no cover
    pass
else:
    CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = (
    "light",
    "sensor",
    "binary_sensor",
    "button",
    "notify",
    "update",
    "select",
    "switch",
    "number",
    "media_player",
    "camera",
    "event",
)


@dataclass(slots=True)
class LumioData:
    client: LumioLinkClient
    coordinator: LumioCoordinator
    firmware: FirmwareStore
    rom_firmware: FirmwareStore
    active_update: str | None = None
    voice_firmware: FirmwareStore | None = None  # PLAN-044: voice packs for Core


_BUNDLED_BLUEPRINTS = Path(__file__).parent / "blueprints"
# B19 Vietnamese Assist sentences; HA reads them from /config/custom_sentences/vi.
_BUNDLED_SENTENCES = Path(__file__).parent / "custom_sentences" / "vi"


def _install_blueprints(target: Path, bundled: Path | None = None) -> list[str]:
    """Copy release-bundled YAML files (blueprints, sentences) the user lacks."""
    # shortcut: never overwrites, so edited or older copies stay; add a version
    # check when a bundled file needs a breaking update.
    bundled = bundled or _BUNDLED_BLUEPRINTS
    if not bundled.is_dir():
        return []
    installed: list[str] = []
    for source in sorted(bundled.glob("*.yaml")):
        destination = target / source.name
        if not destination.exists():
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            installed.append(source.name)
    return installed


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    voice = await hass.async_add_import_executor_job(
        import_module, ".voice", __package__
    )
    voice.async_register_websocket(hass)
    await hass.async_add_executor_job(
        _install_blueprints, Path(hass.config.path("blueprints/automation", DOMAIN))
    )
    # A first copy takes effect after the next HA restart (Assist loads it then).
    await hass.async_add_executor_job(
        _install_blueprints,
        Path(hass.config.path("custom_sentences", "vi")),
        _BUNDLED_SENTENCES,
    )
    http = await hass.async_add_import_executor_job(import_module, ".http", __package__)
    http.register(hass)
    services = await hass.async_add_import_executor_job(
        import_module, ".services", __package__
    )
    await services.async_setup_services(hass)
    frontend = await hass.async_add_import_executor_job(
        import_module, ".frontend_setup", __package__
    )
    await frontend.async_register(hass)
    analytics = await hass.async_add_import_executor_job(
        import_module, ".analytics", __package__
    )
    await analytics.async_setup(hass)
    return True


async def _runtime(hass: HomeAssistant) -> ModuleType:
    # Keep HA imports out of standalone client/protocol consumers and off HA's loop.
    return await hass.async_add_import_executor_job(
        import_module, ".coordinator", __package__
    )


async def async_setup_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    from homeassistant.exceptions import ConfigEntryAuthFailed  # noqa: PLC0415

    if entry.data.get("panel_revoked"):
        # B23: access was revoked from HA; only a new pairing (reauth) restores it.
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="panel_revoked"
        )
    runtime = await _runtime(hass)
    client = runtime.entry_client(hass, entry)
    coordinator = runtime.LumioCoordinator(hass, entry, client)
    try:
        await coordinator.start()
        ota = await hass.async_add_import_executor_job(
            import_module, ".firmware", __package__
        )
        entry.runtime_data = LumioData(
            client,
            coordinator,
            ota.start(hass, entry),
            ota.start(hass, entry, "rom"),
            voice_firmware=ota.start(hass, entry, "voice"),
        )
        frontend = await hass.async_add_import_executor_job(
            import_module, ".frontend_setup", __package__
        )
        await frontend.async_ensure_dashboard(hass)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        hass.data[f"{DOMAIN}_analytics"].attach(entry)
        energy = await hass.async_add_import_executor_job(
            import_module, ".energy", __package__
        )
        energy.attach(hass, entry)
        ota.watch_voice_packs(hass, entry)
        screensaver = await hass.async_add_import_executor_job(
            import_module, ".screensaver", __package__
        )
        screensaver.async_track_cleanup(hass, entry)  # PLAN-052 C-019 §4
        if "voice" in entry.data:
            voice = await hass.async_add_import_executor_job(
                import_module, ".voice", __package__
            )
            voice.async_schedule_warmup(hass, entry)
            voice_defaults = await hass.async_add_import_executor_job(
                import_module, ".voice_defaults", __package__
            )
            # B06: after start and on every STT/TTS entity change (no reload needed).
            entry.async_on_unload(voice_defaults.async_track_local_voice(hass))
    except BaseException:
        await client.close()
        raise
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.client.close()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    # HA unloads an entry before removal. Use a fresh, pinned session to revoke it.
    runtime = await _runtime(hass)
    await runtime.unpair(hass, entry)
    if entry.unique_id:
        screensaver = await hass.async_add_import_executor_job(
            import_module, ".screensaver", __package__
        )
        await hass.async_add_executor_job(
            screensaver.remove_panel, screensaver.store_root(hass), entry.unique_id
        )
