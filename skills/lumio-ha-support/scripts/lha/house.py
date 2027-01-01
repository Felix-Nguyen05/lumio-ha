"""Everything read from Home Assistant once, for the checks and for the design."""

from __future__ import annotations

import time
import unicodedata

from .core import HA, Problem, lang

LUMIO = "lumio_panel"
REPO = "Felix-Nguyen05/lumio-ha"


def flat(text) -> str:
    """Lower case without Vietnamese marks, to compare names."""
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return " ".join("".join(c if c.isalnum() else " " for c in text if not unicodedata.combining(c)).split())


def of_panel(row: dict) -> bool:
    """Part of a panel itself. Tuya devices that Lumio runs at home (from 0.9.0 on) are things in the house."""
    return row.get("platform") == LUMIO and row.get("translation_key") != "tuya"


def version(text) -> tuple:
    """2026.12.4 -> (2026, 12, 4); a beta counts as the version it leads to."""
    numbers = []
    for part in str(text or "").lstrip("vV").split("."):
        digits = ""
        for c in part:
            if not c.isdigit():
                break
            digits += c
        if not digits:
            break
        numbers.append(int(digits))
    return tuple(numbers)


class House:
    def __init__(self, ha: HA):
        self.ha = ha
        begun = time.monotonic()
        self.config = ha.get("/api/config")
        self.delay = time.monotonic() - begun
        self.version = self.config.get("version", "")
        self.states = {row["entity_id"]: row for row in ha.ask("get_states")}
        self.areas = {row["area_id"]: row for row in ha.ask("config/area_registry/list")}
        self.devices = {row["id"]: row for row in ha.ask("config/device_registry/list")}
        self.entities = {row["entity_id"]: row for row in ha.ask("config/entity_registry/list")}
        self.entries = {row["entry_id"]: row for row in ha.try_ask("config_entries/get", [])}
        self.flows = ha.try_ask("config_entries/flow/progress", [])
        self.supervised = "hassio" in self.config.get("components", [])

    def supervisor(self, path: str):
        """One answer of the Supervisor, or None: no Supervisor, or not this one."""
        if not self.supervised:
            return None
        return self.ha.try_ask("supervisor/api", endpoint=path, method="get")

    def health(self, seconds: float = 20) -> dict:
        """Settings › System › Repairs › System information."""
        data = {}

        def more(event):
            if event["type"] == "initial":
                data.update({k: dict(v.get("info", {})) for k, v in event["data"].items()})
            elif event["type"] == "update" and "data" in event:
                data.setdefault(event["domain"], {})[event["key"]] = event["data"]
            return event["type"] == "finish"

        try:
            self.ha.ask("auth/current_user")  # opens the connection if needed
            self.ha._ws.listen("system_health/info", more, seconds)
        except (Problem, OSError):
            self.ha.close()  # the rest of that subscription must not mix with later answers
        return data

    def words(self, domains) -> dict:
        """Home Assistant's own texts about problems, in the customer's language."""
        found = {}
        for code in dict.fromkeys(("en", lang())):
            answer = self.ha.try_ask("frontend/get_translations", {}, language=code, category="issues", integration=sorted(domains))
            found.update((answer or {}).get("resources", {}))
        return found

    def name(self, entity_id: str) -> str:
        state = self.states.get(entity_id) or {}
        row = self.entities.get(entity_id) or {}
        return (state.get("attributes") or {}).get("friendly_name") or row.get("name") or row.get("original_name") or entity_id

    def device_name(self, device_id) -> str:
        row = self.devices.get(device_id) or {}
        return row.get("name_by_user") or row.get("name") or str(device_id)

    def area_of(self, entity_id: str):
        row = self.entities.get(entity_id) or {}
        return row.get("area_id") or (self.devices.get(row.get("device_id")) or {}).get("area_id")

    def installed(self, domain: str) -> str | None:
        """The version of a custom integration, '' for one without, None when it is not there."""
        try:
            return self.ha.ask("manifest/get", integration=domain).get("version") or ""
        except Problem:
            return None


def panel_page(h: House, device: str) -> str | None:
    """The page of one panel in Home Assistant, as its device says it."""
    link = str((h.devices.get(device) or {}).get("configuration_url") or "")
    return h.ha.page(f"/{link[16:]}") if link.startswith("homeassistant://lumio-screen/") else None
