# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""PLAN-050 B17: 24 h / 30 day energy and EVN tiered cost for the panel (C-015).

HA reads the hourly long-term statistics of one energy sensor (total
increasing) in kWh, prices this month with the EVN residential tiers from the options,
and sends `energy_summary` to panels that advertise the command.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any, cast

from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .client import LinkCommandError
from .const import DOMAIN
from .entries import panel_entries

if TYPE_CHECKING:
    from .coordinator import LumioConfigEntry

_LOGGER = logging.getLogger(__name__)
CAP_ENERGY = "energy_summary"
CONF_ELECTRICITY = "electricity"
CONF_ENTITY = "entity_id"
CONF_TIERS = "tiers"
CONF_VAT = "vat"
# EVN residential tiered price, VND/kWh before VAT (QĐ 2892/QĐ-BCT, from 01/11/2026).
# Editable in options; `None` = the open-ended last tier.
DEFAULT_TIERS: tuple[tuple[int | None, int], ...] = (
    (100, 1901),
    (200, 2289),
    (400, 2894),
    (700, 3456),
    (None, 3844),
)
# The default until 0.5.18 (QĐ 1279/QĐ-BCT); the options form saved it as text.
_OLD_DEFAULT_TIERS = "50:1984, 100:2050, 200:2380, 300:2998, 400:3350, :3460"
# The VAT cut runs to 31/12/2026 (NQ 204/2025/QH15); no extension by 25/12/2026.
CUT_VAT, FULL_VAT = 8, 10
FULL_VAT_FROM = date(2027, 1, 1)
CONF_VAT_KEPT = "vat_kept"  # options: the owner answered the repair with "keep"
VAT_ISSUE = "vat_cut_ended"
INTERVAL = timedelta(hours=1)
_HOURS, _DAYS = 24, 30
_TIER = re.compile(r"^\s*(\d*)\s*:\s*(\d+)\s*$")
_MAX_TIERS = 10

type Tiers = list[tuple[int | None, int]]


def format_tiers(tiers: Tiers | tuple[tuple[int | None, int], ...]) -> str:
    """`100:1901, 200:2289, …, :3844` — the options text form."""
    return ", ".join(f"{'' if up is None else up}:{price}" for up, price in tiers)


def parse_tiers(text: str) -> Tiers:
    """Parse the options text; limits must rise and the last tier stays open."""
    tiers: Tiers = []
    for part in text.split(","):
        match = _TIER.match(part)
        if match is None:
            raise ValueError("invalid_tiers")
        limit, price = match.groups()
        tiers.append((int(limit) if limit else None, int(price)))
    limits = [up for up, _ in tiers[:-1]]
    if (
        not 0 < len(tiers) <= _MAX_TIERS
        or tiers[-1][0] is not None
        or None in limits
        or any(price <= 0 for _, price in tiers)
        or any(up is not None and up <= 0 for up in limits)
        or limits != sorted(set(limits), key=lambda up: up or 0)
    ):
        raise ValueError("invalid_tiers")
    return tiers


def migrate_options(options: Mapping[str, Any]) -> dict[str, Any]:
    """Replace the old default tiers; prices the user edited stay as they are."""
    stored = options.get(CONF_ELECTRICITY) or {}
    try:
        saved = parse_tiers(stored.get(CONF_TIERS) or "")
    except ValueError:  # nothing saved, or unreadable: not ours to change
        return dict(options)
    if saved != parse_tiers(_OLD_DEFAULT_TIERS):
        return dict(options)
    tiers = format_tiers(DEFAULT_TIERS)
    return {**options, CONF_ELECTRICITY: {**stored, CONF_TIERS: tiers}}


def tier_breakdown(kwh: float, tiers: Tiers) -> list[dict[str, Any]]:
    """kWh billed in each tier, cumulative limits as on an EVN bill."""
    rows: list[dict[str, Any]] = []
    below = 0
    for up_to, price in tiers:
        top = kwh if up_to is None else min(kwh, up_to)
        rows.append(
            {"up_to": up_to, "price": price, "kwh": round(max(0, top - below), 3)}
        )
        if up_to is not None:
            below = up_to
    return rows


def tier_cost(kwh: float, tiers: Tiers, vat: float) -> int:
    """Whole VND including VAT."""
    net: float = sum(row["kwh"] * row["price"] for row in tier_breakdown(kwh, tiers))
    return round(net * (1 + vat / 100))


def default_vat() -> int:
    """VAT % for homes that saved none, by today's date in the HA time zone."""
    return FULL_VAT if dt_util.now().date() >= FULL_VAT_FROM else CUT_VAT


@callback
def entries_on_cut_vat(
    hass: HomeAssistant, *, include_disabled: bool = False
) -> list[LumioConfigEntry]:
    """Entries that saved 8 % and whose owner has not answered the repair yet."""
    found = []
    for entry in panel_entries(
        hass, include_ignore=False, include_disabled=include_disabled
    ):
        stored = entry.options.get(CONF_ELECTRICITY) or {}
        if (
            stored.get(CONF_ENTITY)
            and stored.get(CONF_VAT) == CUT_VAT
            and not entry.options.get(CONF_VAT_KEPT)
        ):
            found.append(entry)
    return found


@callback
def check_vat(hass: HomeAssistant, _now: datetime | None = None) -> None:
    """One repair for the whole house once the cut has ended; never changes a rate."""
    if default_vat() == FULL_VAT and entries_on_cut_vat(hass):
        ir.async_create_issue(
            hass,
            DOMAIN,
            VAT_ISSUE,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=VAT_ISSUE,
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, VAT_ISSUE)


@callback
def watch_vat(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Check now and at each local midnight: HA may run through the end of the cut."""
    check_vat(hass)
    if default_vat() == CUT_VAT and CONF_ELECTRICITY in entry.options:
        entry.async_on_unload(
            # Every day, so that it follows a time zone that is changed later.
            async_track_time_change(
                hass, partial(check_vat, hass), hour=0, minute=0, second=0
            )
        )


def settings(options: dict[str, Any]) -> tuple[str, Tiers, float] | None:
    """(energy entity, tiers, VAT %) from the entry options, or None when unset."""
    stored = options.get(CONF_ELECTRICITY) or {}
    entity_id = stored.get(CONF_ENTITY)
    if not entity_id:
        return None
    tiers = parse_tiers(stored.get(CONF_TIERS) or format_tiers(DEFAULT_TIERS))
    return entity_id, tiers, float(stored.get(CONF_VAT, default_vat()))


async def async_changes(
    hass: HomeAssistant, ids: set[str], start: datetime, end: datetime, period: str
) -> dict[str, list[dict[str, Any]]]:
    """kWh per period of each statistic; one without any row is left out."""
    # Imported on use: recorder is only an after-dependency.
    from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
        statistics_during_period,
    )
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    result = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        end,
        ids,
        period,
        {"energy": UnitOfEnergy.KILO_WATT_HOUR},  # None = the unit of the sensor
        {"change"},
    )
    # StatisticsRow is a TypedDict; read it as a plain mapping.
    return cast(dict[str, list[dict[str, Any]]], result)


async def _changes(
    hass: HomeAssistant, entity_id: str, start: datetime, end: datetime, period: str
) -> list[dict[str, Any]]:
    rows = await async_changes(hass, {entity_id}, start, end, period)
    return rows.get(entity_id, [])


def _bucket(rows: list[dict[str, Any]], index: Any, size: int) -> list[float]:
    values = [0.0] * size
    for row in rows:
        slot = index(row["start"])
        if 0 <= slot < size:
            values[slot] = round(max(0.0, row.get("change") or 0.0), 3)
    return values


async def async_summary(
    hass: HomeAssistant,
    entity_id: str,
    tiers: Tiers,
    vat: float,
    now: datetime | None = None,
) -> dict[str, Any]:
    """C-015 payload: last 24 full hours, last 30 days (today partial), this month."""
    now = dt_util.as_local(now or dt_util.now())
    hour_end = now.replace(minute=0, second=0, microsecond=0)
    hour_start = hour_end - timedelta(hours=_HOURS)
    today = dt_util.start_of_local_day(now)
    day_start = today - timedelta(days=_DAYS - 1)
    month_start = today.replace(day=1)

    hours = _bucket(
        await _changes(hass, entity_id, hour_start, hour_end, "hour"),
        lambda ts: int((ts - hour_start.timestamp()) // 3600),
        _HOURS,
    )
    days = _bucket(
        await _changes(hass, entity_id, day_start, now, "day"),
        lambda ts: (
            (
                dt_util.as_local(dt_util.utc_from_timestamp(ts)).date()
                - day_start.date()
            ).days
        ),
        _DAYS,
    )
    month = await _changes(hass, entity_id, month_start, now, "month")
    month_kwh = round(max(0.0, sum(row.get("change") or 0.0 for row in month)), 3)
    return {
        "v": 1,
        "unit": "kWh",
        "currency": "VND",
        "hours": hours,
        "days": days,
        "month_kwh": month_kwh,
        "month_cost": tier_cost(month_kwh, tiers, vat),
        "vat": vat,
        "tiers": tier_breakdown(month_kwh, tiers),
        "updated": now.isoformat(timespec="seconds"),
    }


async def async_push(hass: HomeAssistant, entry: LumioConfigEntry) -> bool:
    """Send one summary if configured and the panel supports it; True when sent."""
    client = entry.runtime_data.client
    config = settings(dict(entry.options))
    if (
        config is None
        or client.hello is None
        or CAP_ENERGY not in client.hello.caps
        or "recorder" not in hass.config.components
    ):
        return False
    entity_id, tiers, vat = config
    summary = await async_summary(hass, entity_id, tiers, vat)
    try:
        await client.command(CAP_ENERGY, summary)
    except LinkCommandError as err:
        _LOGGER.debug("Energy summary not delivered: %s", err)
        return False
    return True


@callback
def attach(hass: HomeAssistant, entry: LumioConfigEntry) -> None:
    """Push hourly and on every reconnect while the entry is loaded."""
    if CONF_ELECTRICITY not in entry.options:
        return
    coordinator = entry.runtime_data.coordinator
    online = {"was": False}

    def push() -> None:
        entry.async_create_background_task(
            hass, async_push(hass, entry), "Lumio energy summary"
        )

    @callback
    def changed() -> None:
        if coordinator.available and not online["was"]:
            push()
        online["was"] = coordinator.available

    async def tick(_now: datetime) -> None:
        await async_push(hass, entry)

    changed()
    entry.async_on_unload(coordinator.async_add_listener(changed))
    entry.async_on_unload(async_track_time_interval(hass, tick, INTERVAL))
