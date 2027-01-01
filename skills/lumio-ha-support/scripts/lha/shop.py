"""Put the Lumio integration into Home Assistant through its Marketplace."""

from __future__ import annotations

import time

from .core import HA, Problem, t
from .house import LUMIO, REPO

PATIENCE = 15 * 60  # s for the customer to read the warning and connect GitHub


def _row(ha: HA) -> dict | None:
    rows = ha.ask("marketplace/repositories/list", categories=["integration"])
    return next((r for r in rows if r["full_name"].lower() == REPO.lower()), None)


def _there(ha: HA) -> str | None:
    try:
        return ha.ask("manifest/get", integration=LUMIO).get("version")
    except Problem:
        return None


def ready(ha: HA, job, known: bool) -> None:
    """The customer accepts the warning of the Marketplace themselves, and connects GitHub when
    the repository still has to be added. Neither can be done for them."""
    try:
        info = ha.ask("marketplace/info")
    except Problem as err:
        raise Problem("no_marketplace", t("Marketplace của Home Assistant chưa chạy. Mở Cài đặt › Marketplace một lần rồi thử lại.", "The Marketplace of Home Assistant is not running. Open Settings › Marketplace once, then try again.")) from err
    need = [] if info["warning_accepted"] else [t("đọc và chấp nhận cảnh báo của Marketplace", "read and accept the Marketplace warning")]
    if not known and not info["github_connected"]:
        need.append(t("nối tài khoản GitHub (miễn phí) theo mã hiện trên màn hình", "connect a GitHub account (free) with the code on the screen"))
    if not need:
        return
    from .web import show

    owner, name = REPO.split("/")
    link = ha.page(f"/_my_redirect/marketplace_repository?owner={owner}&repository={name}&category=integration")
    say = t("Cần bạn làm trong Home Assistant: ", "Please do this in Home Assistant: ") + "; ".join(need) + t(". Tôi chờ và tự làm tiếp.", ". I wait and go on by myself.")
    job.set(state="waiting", say=say, url=link, opened=show(link))
    end = time.monotonic() + PATIENCE
    while time.monotonic() < end:
        time.sleep(3)
        info = ha.ask("marketplace/info")
        if (info["warning_accepted"] and (known or info["github_connected"])) or _there(ha):
            job.set(state="running", url=None, say=None)
            return
    raise Problem("customer_away", t("Chưa thấy bạn làm xong ở Marketplace nên tôi dừng. Khi rảnh, chạy lại là tiếp tục.", "The Marketplace step was not finished, so I stopped. Run it again when you have time."))


def install(ha: HA, job) -> str:
    """Add the repository, install its newest release. Returns the version."""
    row = _row(ha)
    ready(ha, job, known=bool(row))
    if _there(ha):
        return _there(ha)
    if not row:
        job.step(t("Thêm kho Lumio vào Marketplace.", "Adding the Lumio repository to the Marketplace."))
        try:
            ha.ask("marketplace/repositories/add", 180, repository=REPO, category="integration")
        except Problem as err:
            if err.code != "repository_exists":
                raise
        row = _row(ha)
    if not row:
        raise Problem("not_listed", t("Marketplace chưa tải xong kho Lumio. Chờ một phút rồi thử lại.", "The Marketplace has not read the Lumio repository yet. Wait a minute and try again."))
    job.step(t("Tải và cài tiện ích Lumio.", "Downloading and installing the Lumio integration."))
    ha.ask("marketplace/repository/install", 300, repository=row["id"])
    for _ in range(20):
        if found := _there(ha):
            return found
        time.sleep(1)
    return _row(ha)["installed_version"]


def update(ha: HA, job, entity_id: str, version: str) -> str:
    """The newest release, by name: the Marketplace may hear of it a day later."""
    ready(ha, job, known=True)
    job.step(t(f"Cài Lumio Panel {version}.", f"Installing Lumio Panel {version}."))
    ha.call("update.install", {"version": f"v{version}"}, {"entity_id": entity_id}, timeout=300)
    state = ha.get(f"/api/states/{entity_id}")
    got = str(state["attributes"].get("installed_version") or "").lstrip("v")
    if got != version:
        raise Problem("not_updated", t(f"Cài xong nhưng vẫn là bản {got}.", f"Installed, but it is still {got}."))
    return got


AUTOMATION = "lumio_panel_auto_update"
_BLUEPRINT = "lumio_panel/auto_update.yaml"


def auto_update(ha: HA, entity_id: str, at: str, restart: bool) -> None:
    """An automation from the blueprint that comes with the integration."""
    have = ha.ask("blueprint/list", domain="automation")
    path = next((p for p in have if p.endswith(_BLUEPRINT)), None)
    if not path:  # Lumio copies it when Home Assistant starts
        source = f"https://github.com/{REPO}/blob/main/blueprints/automation/{_BLUEPRINT}"
        found = ha.ask("blueprint/import", 90, url=source)
        ha.ask("blueprint/save", domain="automation", path=_BLUEPRINT, yaml=found["raw_data"], source_url=source)
        path = _BLUEPRINT
    config = {
        "alias": t("Lumio · Tự cập nhật tiện ích", "Lumio · Update the integration"),
        "description": t("Do trợ lý Lumio tạo theo lựa chọn của chủ nhà.", "Made by the Lumio assistant, as the owner chose."),
        "use_blueprint": {"path": path, "input": {"update_entity": entity_id, "run_at": f"{at}:00", "restart": restart, "notify": True}},
    }
    ha.post(f"/api/config/automation/config/{AUTOMATION}", config)
    for _ in range(20):
        rows = ha.ask("config/entity_registry/list")
        mine = next((r["entity_id"] for r in rows if r["platform"] == "automation" and r["unique_id"] == AUTOMATION), None)
        if mine and ha.get(f"/api/states/{mine}")["state"] == "on":
            return
        time.sleep(0.5)
    ha._http("DELETE", f"/api/config/automation/config/{AUTOMATION}")
    raise Problem("automation_off", t("Home Assistant không nạp tự động hóa mới, nên tôi đã gỡ nó ra. Thường là configuration.yaml thiếu dòng: automation ui: !include automations.yaml", "Home Assistant does not load new automations, so I removed it again. Usually configuration.yaml lacks the line: automation ui: !include automations.yaml"))
