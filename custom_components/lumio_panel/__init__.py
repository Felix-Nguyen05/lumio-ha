# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Set up Lumio Panel entries. Wire protocol helpers can also be used without HA."""

import contextlib
import hashlib
import logging
import os
import shutil
from dataclasses import dataclass
from functools import partial
from importlib import import_module
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Type-only: standalone protocol consumers import this package without HA.
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceEntry
    from homeassistant.helpers.typing import ConfigType

    from .client import LumioLinkClient
    from .coordinator import LumioConfigEntry, LumioCoordinator
    from .firmware import FirmwareStore

from . import inverter
from .const import (
    DOMAIN,
    ROLLBACK_ISSUE,
    ROM_CHANNELS,
    ROM_SPACE_ISSUE,
    UNUSED_LAYOUT,
)
from .entries import is_tuya, panel_entries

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
    "image",
)


def _platforms() -> tuple[str, ...]:
    """Timer lists (C-065) came with Home Assistant 2026.12."""
    from homeassistant.const import Platform  # noqa: PLC0415

    return (*PLATFORMS, *(p for p in ("timer_list",) if p in Platform))


@dataclass(slots=True)
class LumioData:
    client: LumioLinkClient
    coordinator: LumioCoordinator
    firmware: FirmwareStore
    rom_firmware: dict[str, FirmwareStore]  # by channel, ROM_CHANNELS
    active_update: str | None = None
    voice_firmware: FirmwareStore | None = None  # PLAN-044: voice packs for Core
    platforms: tuple[str, ...] = ()  # as set up; voice.py adds the assistant's


_LOGGER = logging.getLogger(__name__)

_BUNDLED_BLUEPRINTS = Path(__file__).parent / "blueprints"
# SHA-256 of every blueprint and sentence file a lumio-ha tag shipped
# (v0.3.7-v0.5.4) plus this release's: a copy still matching one is ours,
# unedited, so it is replaced. Add the new hash whenever one changes
# (test_bundled_blueprints).
_RELEASED_SHA256 = frozenset(
    {
        "5623a929f8db506a7e88c13577aca5992c67c61f7c030c3437e3ea5b80e1f5d5",
        "279ec1c4c86b3980caebab5e781037761890af2ad6459c52a2c8ff181a887f51",
        "75d72d805a2c71c3dcc4714a647a95b3fbc9293edcb0c8dc7d2c828300acb085",
        "c86db8c629cf9a70a0e287a7c8d6d06ba63ca70b6ede3f503a3912cf03156777",
        "2a34a99d52b37c5bbf317f6a15c7d2fad59d47f8f6b56e8a50b9f617eb2b40e8",
        "6e75321dd1e2591883abb05810c4fcd0715f9a08bdff1febbd379ce1820879e2",
        "609e2de10921500b22fbd61ae340285ebcfad7ba6509956239f2bc8cc690916e",
        "ec76471b4053ddc575a527280f44b238f03352a53cd578396e69ec18390e6578",
        "be66905ba1195b01e32cc37cce8cd0f48f315586e9aadad4750b2df992be4b00",
        "166142c7cebacf36859c4b4453c16fcb00210d7c99488e6de9f8c36aa895b4dc",
        "edc56828f92367e65457fbc3f2f0f61d4a5f94feee3c9ab1bc4cb8f1f29afe8b",
        "673b497194ad9bf4712045b75201abfbf0905ab23e8d2247cbfeee0326d45718",
        "cfdef6ebeee54c5ca92572291bc7ad36b8425c976ebc6f91f21240f9ad788347",
        "6922047bb9947f5d25488b7abf428d9aedea58f03a19141e5632baf4f473ed9e",
        "444d86132a40662b46675051628b10df4f02f936e51172dc2360371d12038530",
        "8b31798fea1cdde53fa42e185912738ad97e069c4b4672240a7e0a149de6282e",
        "e5b5388498f7e5b5e942549a545e88bc54ad9d9ecc39ede03b80b41c4b11d34c",
        "ec33c2ecdee9e95a94ebacf478c94aa4885b6789b62698ce5de8c54baa304970",
        "d93a53f0d4fcf11ca4b24cd52e06bce1276b1758829eef1651c46f851a0e9c07",
        "dfe61771288c89dd06ff15deefa109a2057c9295533f196da99322a933f1d716",
        "befbcdac9bd8d5a8e26ff7c60151e4c353dff203f36ce907ec3710c718ad4fc5",
    }
)
# B19 Assist sentences; HA reads them from /config/custom_sentences/<language>.
_BUNDLED_SENTENCES = Path(__file__).parent / "custom_sentences"
_SENTENCES = ("vi", "en")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _install_blueprints(target: Path, bundled: Path | None = None) -> dict[str, str]:
    """Copy release-bundled YAML files (blueprints, sentences) the user lacks.

    A copy an older release left unedited is replaced; an edited one is kept.
    Returns name -> "new", "replaced" or "edited" for each file that differs.
    """
    bundled = bundled or _BUNDLED_BLUEPRINTS
    if not bundled.is_dir():
        return {}
    result: dict[str, str] = {}
    for source in sorted(bundled.glob("*.yaml")):
        destination = target / source.name
        temporary = target / f".{source.name}.tmp"  # not *.yaml: never loaded
        try:
            action = "new"
            if destination.exists():
                current = _sha256(destination)
                if current == _sha256(source):
                    continue
                if current not in _RELEASED_SHA256:
                    result[source.name] = "edited"
                    continue
                action = "replaced"
            target.mkdir(parents=True, exist_ok=True)
            # Atomic: a failed copy never leaves a half-written file.
            shutil.copyfile(source, temporary)
            os.replace(temporary, destination)
        except OSError as err:  # read-only, full disk: keep the old file, go on
            _LOGGER.warning("Could not install %s: %s", destination, err)
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
            continue
        result[source.name] = action
    return result


async def _async_install_yaml(hass: HomeAssistant) -> None:
    """Install bundled blueprints and sentences; warn once about edited ones."""
    from homeassistant.helpers.storage import Store  # noqa: PLC0415
    from homeassistant.loader import async_get_integration  # noqa: PLC0415

    blueprints = Path(hass.config.path("blueprints/automation", DOMAIN))
    sentences = Path(hass.config.path("custom_sentences"))
    done = {
        target: await hass.async_add_executor_job(_install_blueprints, target, source)
        for target, source in (
            (blueprints, _BUNDLED_BLUEPRINTS),
            *((sentences / code, _BUNDLED_SENTENCES / code) for code in _SENTENCES),
        )
    }
    # Assist may have read its sentences before us.
    if any(
        action != "edited"
        for code in _SENTENCES
        for action in done[sentences / code].values()
    ) and hass.services.has_service("conversation", "reload"):
        await hass.services.async_call("conversation", "reload")
    # Automations loaded before us still run the old blueprint until reloaded.
    # shortcut: one loading its first time right now may miss the reload.
    if "replaced" in done[blueprints].values() and hass.services.has_service(
        "automation", "reload"
    ):
        await hass.services.async_call("automation", "reload")
    version = (await async_get_integration(hass, DOMAIN)).version
    edited = [
        f"{target / name}@{version}"
        for target, result in done.items()
        for name, action in result.items()
        if action == "edited"
    ]
    store: Store[list[str]] = Store(hass, 1, f"{DOMAIN}.edited_yaml")
    warned = set(await store.async_load() or [])
    for key in edited:
        if key not in warned:
            _LOGGER.warning(
                "Keeping edited %s; release %s not installed there",
                *key.rsplit("@", 1),
            )
    if set(edited) != warned:
        await store.async_save(edited)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    voice = await hass.async_add_import_executor_job(
        import_module, ".voice", __package__
    )
    voice.async_register_websocket(hass)
    await voice.async_note_agents(hass)
    voice_guard = await hass.async_add_import_executor_job(
        import_module, ".voice_guard", __package__
    )
    voice_guard.async_setup(hass)
    live = await hass.async_add_import_executor_job(import_module, ".live", __package__)
    await live.async_setup(hass)
    await _async_install_yaml(hass)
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
    camera_stream = await hass.async_add_import_executor_job(
        import_module, ".camera_stream", __package__
    )
    await camera_stream.async_setup(hass)
    energy_roles = await hass.async_add_import_executor_job(
        import_module, ".energy_roles", __package__
    )
    await energy_roles.async_setup(hass)
    for name in (".energy_card", ".card_draw", ".packs"):
        module = await hass.async_add_import_executor_job(
            import_module, name, __package__
        )
        module.async_setup(hass)
    home_rule = await hass.async_add_import_executor_job(
        import_module, ".home_rule", __package__
    )
    await home_rule.async_setup(hass)
    often_used = await hass.async_add_import_executor_job(
        import_module, ".often_used", __package__
    )
    await often_used.async_setup(hass)
    copy_settings = await hass.async_add_import_executor_job(
        import_module, ".copy_settings", __package__
    )
    await copy_settings.async_setup(hass)
    backup_panel = await hass.async_add_import_executor_job(
        import_module, ".backup_panel", __package__
    )
    await backup_panel.async_setup(hass)
    house_message = await hass.async_add_import_executor_job(
        import_module, ".house_message", __package__
    )
    await house_message.async_setup(hass)
    house_call = await hass.async_add_import_executor_job(
        import_module, ".house_call", __package__
    )
    await house_call.async_setup(hass)
    call_intents = await hass.async_add_import_executor_job(
        import_module, ".call_intents", __package__
    )
    call_intents.async_setup(hass)
    house_broadcast = await hass.async_add_import_executor_job(
        import_module, ".house_broadcast", __package__
    )
    house_broadcast.async_setup(hass)
    hazard = await hass.async_add_import_executor_job(
        import_module, ".hazard", __package__
    )
    await hazard.async_setup(hass)
    if "timer_list" in _platforms():
        timer_list = await hass.async_add_import_executor_job(
            import_module, ".timer_list", __package__
        )
        timer_list.async_setup(hass)
    own_update = await hass.async_add_import_executor_job(
        import_module, ".own_update", __package__
    )
    own_update.async_setup(hass)
    ha_safety = await hass.async_add_import_executor_job(
        import_module, ".ha_safety", __package__
    )
    ha_safety.async_setup(hass)
    tuya_panel = await hass.async_add_import_executor_job(
        import_module, ".tuya_panel", __package__
    )
    tuya_panel.async_setup(hass)
    return True


async def _runtime(hass: HomeAssistant) -> ModuleType:
    # Keep HA imports out of standalone client/protocol consumers and off HA's loop.
    return await hass.async_add_import_executor_job(
        import_module, ".coordinator", __package__
    )


async def _tuya(hass: HomeAssistant) -> ModuleType:
    """C-067: nothing of it is loaded in a home without a Tuya account."""
    return await hass.async_add_import_executor_job(
        import_module, ".tuya_house", __package__
    )


async def _setup_tuya(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    tuya = await _tuya(hass)
    entities = await hass.async_add_import_executor_job(
        import_module, ".tuya_entities", __package__
    )
    ready: bool = await tuya.async_setup_entry(hass, entry, entities.build)
    return ready


async def async_migrate_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    """1.2: electricity options still on the old default tiers get the new ones.

    1.3: the layout selects no panel draws by leave the device page, as on new installs.
    """
    if entry.version > 1:
        return False
    if is_tuya(entry):
        return True  # the steps below are about panels
    if entry.minor_version == 1:
        energy = await hass.async_add_import_executor_job(
            import_module, ".energy", __package__
        )
        hass.config_entries.async_update_entry(
            entry, options=energy.migrate_options(entry.options), minor_version=2
        )
    if entry.minor_version == 2:  # noqa: PLR2004
        from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

        registry = er.async_get(hass)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.translation_key in UNUSED_LAYOUT and not entity.disabled:
                registry.async_update_entity(
                    entity.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION
                )
        hass.config_entries.async_update_entry(entry, minor_version=3)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    return await (_setup_tuya if is_tuya(entry) else _setup_panel)(hass, entry)


async def _setup_panel(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    from homeassistant.exceptions import ConfigEntryAuthFailed  # noqa: PLC0415

    if entry.data.get("panel_revoked"):
        # B23: access was revoked from HA; only a new pairing (reauth) restores it.
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="panel_revoked"
        )
    credentials = await hass.async_add_import_executor_job(
        import_module, ".credentials", __package__
    )
    credentials.async_keep_lists_apart(hass)
    energy = await hass.async_add_import_executor_job(
        import_module, ".energy", __package__
    )
    energy.watch_vat(hass, entry)  # also while the panel is off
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
            {channel: ota.open_store(hass, entry, channel) for channel in ROM_CHANNELS},
            voice_firmware=ota.start(hass, entry, "voice"),
            platforms=_platforms(),
        )
        frontend = await hass.async_add_import_executor_job(
            import_module, ".frontend_setup", __package__
        )
        await frontend.async_sync_theme(hass)
        await hass.config_entries.async_forward_entry_setups(
            entry, entry.runtime_data.platforms
        )
        hass.data[f"{DOMAIN}_analytics"].attach(entry)
        energy.attach(hass, entry)
        energy_roles = await hass.async_add_import_executor_job(
            import_module, ".energy_roles", __package__
        )
        energy_roles.attach(hass, entry)
        for name in (".camera_stills", ".camera_stream"):
            camera = await hass.async_add_import_executor_job(
                import_module, name, __package__
            )
            camera.attach(hass, entry)
        packs = await hass.async_add_import_executor_job(
            import_module, ".packs", __package__
        )
        packs.attach(hass, entry)
        home_rule = await hass.async_add_import_executor_job(
            import_module, ".home_rule", __package__
        )
        home_rule.attach(hass, entry)
        backup_panel = await hass.async_add_import_executor_job(
            import_module, ".backup_panel", __package__
        )
        backup_panel.attach(hass, entry)
        panel_room = await hass.async_add_import_executor_job(
            import_module, ".panel_room", __package__
        )
        panel_room.async_take(hass, entry, coordinator.data)  # C-045
        ota.watch_voice_packs(hass, entry)
        ota.watch_rom(hass, entry)
        ota.watch_channel(hass, entry)
        screensaver = await hass.async_add_import_executor_job(
            import_module, ".screensaver", __package__
        )
        screensaver.async_track_pictures(hass, entry)  # C-019 §4, LM-2612-0304
        voice = await hass.async_add_import_executor_job(
            import_module, ".voice", __package__
        )
        voice.async_track_engines(hass, entry)
        await voice.async_add_satellite(hass, entry)  # C-066
        voice_apps = await hass.async_add_import_executor_job(
            import_module, ".voice_apps", __package__
        )
        voice_apps.async_track_issue(hass, entry)
        if "voice" in entry.data:
            voice.async_schedule_warmup(hass, entry)
            # The first connection came before `runtime_data`, so nothing was sent then.
            entry.async_create_background_task(
                hass, voice.async_push(hass, entry), "Lumio voice_config"
            )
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
    if is_tuya(entry):
        gone: bool = await (await _tuya(hass)).async_unload_entry(hass, entry)
        return gone
    if not await hass.config_entries.async_unload_platforms(
        entry, entry.runtime_data.platforms
    ):
        return False
    house_call = await hass.async_add_import_executor_job(
        import_module, ".house_call", __package__
    )
    house_call.async_forget(hass, entry)
    await entry.runtime_data.client.close()
    return True


async def async_remove_config_entry_device(
    _hass: HomeAssistant, entry: LumioConfigEntry, device: DeviceEntry
) -> bool:
    """An inverter the panel no longer reads may go (C-068), the panel may not."""
    if is_tuya(entry) or (DOMAIN, entry.unique_id) in device.identifiers:
        return False
    runtime = getattr(entry, "runtime_data", None)
    return runtime is None or not any(
        inverter.device_identifier(entry.unique_id, unit) in device.identifiers
        for unit in inverter.units(runtime.coordinator.data)
    )


async def async_remove_entry(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    if is_tuya(entry):
        await (await _tuya(hass)).async_remove_entry(hass, entry)
    else:
        await _remove_panel(hass, entry)


async def _remove_panel(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    ir.async_delete_issue(hass, DOMAIN, ROLLBACK_ISSUE.format(entry.entry_id))
    # HA unloads an entry before removal. Use a fresh, pinned session to revoke it.
    runtime = await _runtime(hass)
    await runtime.unpair(hass, entry)
    energy = await hass.async_add_import_executor_job(
        import_module, ".energy", __package__
    )
    energy.check_vat(hass)  # this home may have been the only one asked
    voice = await hass.async_add_import_executor_job(
        import_module, ".voice", __package__
    )
    await voice.async_remove_pipeline(hass, entry)
    if "timer_list" in _platforms():
        timer_list = await hass.async_add_import_executor_job(
            import_module, ".timer_list", __package__
        )
        await timer_list.async_forget(hass, entry)
    if entry.unique_id:
        screensaver = await hass.async_add_import_executor_job(
            import_module, ".screensaver", __package__
        )
        await hass.async_add_executor_job(
            screensaver.remove_panel, screensaver.store_root(hass), entry.unique_id
        )
        wallpaper = await hass.async_add_import_executor_job(
            import_module, ".wallpaper", __package__
        )
        await hass.async_add_executor_job(
            screensaver.remove_panel, wallpaper.store_root(hass), entry.unique_id
        )
        copy_undo = await hass.async_add_import_executor_job(
            import_module, ".copy_undo", __package__
        )
        await hass.async_add_executor_job(
            copy_undo.drop, copy_undo.store_root(hass), entry.unique_id
        )
    if not any(
        other.entry_id != entry.entry_id
        for other in panel_entries(hass, include_ignore=False)
    ):
        frontend = await hass.async_add_import_executor_job(
            import_module, ".frontend_setup", __package__
        )
        await frontend.async_sync_theme(hass, remove=True)
        ir.async_delete_issue(hass, DOMAIN, "grid_export_not_declared")
        for channel in ROM_CHANNELS:
            ir.async_delete_issue(hass, DOMAIN, ROM_SPACE_ISSUE.format(channel))
        # Downloaded ROMs; a panel paired again gets them anew.
        hass.data.pop((DOMAIN, "firmware"), None)  # type: ignore[call-overload]
        await hass.async_add_executor_job(
            partial(shutil.rmtree, hass.config.cache_path(DOMAIN), ignore_errors=True)
        )
        credentials = await hass.async_add_import_executor_job(
            import_module, ".credentials", __package__
        )
        credentials.async_restore_batching(hass)
