"""Do what the customer agreed to, and nothing else. Every action here is on a short list."""

from __future__ import annotations

import time

from . import checks, consent, shop
from .core import HA, Problem, connection, load, note, save, t

FRESH = 2 * 3600  # s: a backup this new is good enough
VALID = 3600  # s: how long a yes counts


# ---- what the customer decided ----


def _clean(item: dict, options) -> dict:
    """The options of one fix, as the page or the chat sent them."""
    given, clean = options or {}, {}
    for option in item["fix"].get("options", []):
        value = given.get(option["id"], option["default"])
        if option["type"] == "time":
            try:
                value = time.strftime("%H:%M", time.strptime(str(value)[:5], "%H:%M"))
            except ValueError:
                raise Problem("bad_time", t(f"Giờ chưa đúng ở mục \"{item['title']}\". Ví dụ 03:00.", f"The time under \"{item['title']}\" is not right. For example 03:00.")) from None
        else:
            value = bool(value)
        clean[option["id"]] = value
    return clean


def check_picks(report: dict, picks: dict) -> dict:
    """Only items of this list that the tool can fix, with their options in order."""
    able = {i["id"]: i for i in report["items"] if i["fix"]["kind"] == "auto"}
    if unknown := set(picks) - set(able):
        raise Problem("unknown_item", t("Không có mục này trong danh sách sửa được: ", "Not on the list of things that can be fixed: ") + ", ".join(sorted(unknown)))
    return {key: _clean(able[key], pick.get("options")) for key, pick in picks.items() if pick.get("agree") is True}


def decide(report_id: str, picks: dict, by: str) -> dict:
    """Keep the answers for exactly the list the customer saw."""
    report = load("report.json")
    if not report or report["id"] != report_id:
        raise Problem("old_list", t("Danh sách này đã cũ. Hãy kiểm tra lại.", "This list is out of date. Check again."))
    agreed = check_picks(report, picks)
    able = {i["id"]: i for i in report["items"] if i["fix"]["kind"] == "auto"}
    save("decisions.json", {"report": report_id, "by": by, "at": time.time(), "agreed": agreed})
    note("decided", by=by, agreed=sorted(agreed))
    yes = [able[key]["title"] for key in agreed]
    no = [i["title"] for key, i in able.items() if key not in agreed]
    say = t(f"Bạn đồng ý {len(yes)} mục, để nguyên {len(no)} mục.", f"You agreed to {len(yes)} and left {len(no)} as they are.")
    return {"agreed": yes, "left": no, "say": say}


# ---- safety ----


def backup(ha: HA, job, supervised: bool) -> None:
    """A backup that is really there. Raises when it is not."""
    info = ha.ask("backup/info")
    done = {b["backup_id"] for b in info["backups"]}
    config = ha.ask("backup/config/info")["config"]
    job.step(t("Đang sao lưu Home Assistant.", "Backing up Home Assistant."))
    if config["create_backup"]["agent_ids"]:
        ha.ask("backup/generate_with_automatic_settings", 120)
    else:
        places = [a["agent_id"] for a in ha.ask("backup/agents/info")["agents"]]
        local = [p for p in places if p.endswith(".local")] or places[:1]
        if not local:
            raise Problem("no_backup_place", t("Home Assistant chưa có nơi lưu bản sao lưu.", "Home Assistant has no place to keep a backup."))
        ha.ask("backup/generate", 120, agent_ids=local, include_all_addons=supervised, name=time.strftime("Lumio %Y-%m-%d %H:%M"))
    end = time.monotonic() + 3600
    while time.monotonic() < end:
        time.sleep(1.5)
        info = ha.ask("backup/info")
        if info["state"] == "idle":
            break
    last = info.get("last_action_event") or {}
    if last.get("state") == "failed" or not any(b["backup_id"] not in done for b in info["backups"]):
        raise Problem("backup_failed", t("Sao lưu không thành công: ", "The backup failed: ") + str(last.get("reason") or info.get("agent_errors") or "?"))
    job.step(t("Đã sao lưu xong.", "The backup is done."))


def _fresh(ha: HA) -> bool:
    from datetime import datetime

    dates = [datetime.fromisoformat(b["date"].replace("Z", "+00:00")).timestamp() for b in ha.ask("backup/info")["backups"] if b.get("date")]
    return bool(dates) and time.time() - max(dates) < FRESH


def restart(ha: HA, job) -> None:
    """Only with a configuration Home Assistant itself calls valid."""
    found = ha.post("/api/config/core/check_config", timeout=180)
    if found.get("result") != "valid":
        raise Problem("config_invalid", t("Chưa khởi động lại vì cấu hình đang có lỗi: ", "Not restarted, because the configuration has an error: ") + str(found.get("errors"))[:300])
    job.step(t("Đang khởi động lại Home Assistant.", "Restarting Home Assistant."))
    try:
        ha.call("homeassistant.restart", timeout=60)
    except OSError:
        pass  # it may hang up before it answers
    if not ha.wait_ready():
        raise Problem("not_back", t("Home Assistant chưa chạy lại sau 10 phút. Kiểm tra máy có điện và mở thử địa chỉ của nó.", "Home Assistant is not back after 10 minutes. Check that the machine has power and open its address."))
    job.step(t("Home Assistant đã chạy lại.", "Home Assistant is back."))


# ---- what can be undone ----


def remember(action: str, text: str, data) -> None:
    rows = load("undo.json") or []
    rows.append({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "action": action, "text": text, "data": data})
    save("undo.json", rows[-30:])


def undo(ha: HA) -> dict:
    """Take back the newest change that has a way back."""
    rows = load("undo.json") or []
    if not rows:
        return {"undone": None, "say": t("Không có gì để lùi lại.", "There is nothing to take back.")}
    row = rows[-1]
    data = row["data"]
    if row["action"] == "assign_rooms":
        for key, area in data.items():
            set_room(ha, key, area)
    elif row["action"] == "backup_schedule":
        ha.ask("backup/config/update", **data)
    elif row["action"] == "auto_update":
        ha._http("DELETE", f"/api/config/automation/config/{shop.AUTOMATION}")
    elif row["action"] == "energy":
        from . import energy

        energy.take_back(ha, data)
    elif row["action"] == "solar":
        from . import solar

        solar.take_back(ha, data)
    elif row["action"] == "tile":
        from . import tile

        tile.take_back(ha, data)
    elif row["action"] == "rooms":
        from . import arrange

        arrange.take_back(ha, data)
    elif row["action"] == "panel":
        from . import panel

        panel.take_back(ha, data)
    elif row["action"] == "cable":
        from . import cable

        cable.take_back(data)
    elif row["action"] == "design":
        from .design import take_back

        take_back(ha, data)
    save("undo.json", rows[:-1])
    note("undone", action=row["action"])
    return {"undone": row["text"], "left": len(rows) - 1, "say": t("Đã lùi lại: ", "Taken back: ") + row["text"]}


# ---- the actions ----


def set_room(ha: HA, key: str, area) -> None:
    kind, _, name = key.partition(":")
    if kind == "device":
        ha.ask("config/device_registry/update", device_id=name, area_id=area)
    else:
        ha.ask("config/entity_registry/update", entity_id=name, area_id=area)


def _assign_rooms(ha, job, rooms):
    for key, area in rooms.items():
        set_room(ha, key, area)
    remember("assign_rooms", t(f"gán phòng cho {len(rooms)} thiết bị", f"rooms of {len(rooms)} devices"), dict.fromkeys(rooms))


def _remove_entities(ha, job, entity_ids):
    now = {s["entity_id"]: s for s in ha.ask("get_states")}
    for entity in entity_ids:
        state = now.get(entity)
        if state and not state["attributes"].get("restored"):
            job.step(t(f"Giữ lại {entity} vì nó đã hoạt động lại.", f"Kept {entity}: it works again."))
            continue
        ha.ask("config/entity_registry/remove", entity_id=entity)


def _backup_schedule(ha, job, options, supervised):
    old = ha.ask("backup/config/info")["config"]
    places = [a["agent_id"] for a in ha.ask("backup/agents/info")["agents"] if a["agent_id"].endswith(".local")]
    new = {
        "create_backup": {"agent_ids": old["create_backup"]["agent_ids"] or places, "include_all_addons": supervised, "include_database": True},
        "retention": {"copies": 7, "days": None},
        "schedule": {"recurrence": "daily", "time": f"{options['time']}:00", "days": []},
        "automatic_backups_configured": True,
    }
    ha.ask("backup/config/update", **new)
    remember("backup_schedule", t("lịch sao lưu tự động", "the schedule of the automatic backup"), {key: old[key] for key in ("create_backup", "retention", "schedule", "automatic_backups_configured")})
    backup(ha, job, supervised)


def _reload(ha, job, entry_id):
    ha.post(f"/api/config/config_entries/entry/{entry_id}/reload", timeout=120)
    for _ in range(20):
        row = ha.ask("config_entries/get_single", entry_id=entry_id)["config_entry"]
        if row["state"] not in ("setup_in_progress", "unload_in_progress"):
            break
        time.sleep(1)
    if row["state"] != "loaded":
        raise Problem("still_failing", t("Vẫn chưa chạy: ", "Still not running: ") + str(row.get("reason") or row["state"]))


def _update(ha, job, entity_id):
    for one in [entity_id] if isinstance(entity_id, str) else entity_id:
        state = ha.get(f"/api/states/{one}")
        a, name = state["attributes"], state["attributes"].get("title") or state["attributes"].get("friendly_name") or one
        if state["state"] != "on":
            continue
        job.step(t(f"Cập nhật {name} lên {a.get('latest_version')}.", f"Updating {name} to {a.get('latest_version')}."))
        try:
            ha.call("update.install", {"backup": True} if int(a.get("supported_features") or 0) & 8 else {}, {"entity_id": one}, timeout=1800)
        except OSError:
            pass  # Home Assistant goes away while it updates itself
        if not ha.wait_ready(1800, gone_first=False):
            raise Problem("not_back", t("Home Assistant chưa chạy lại sau khi cập nhật.", "Home Assistant is not back after the update."))
        end = time.monotonic() + 600
        while time.monotonic() < end and ha.get(f"/api/states/{one}")["state"] == "on":
            time.sleep(5)
        if ha.get(f"/api/states/{one}")["state"] == "on":
            raise Problem("not_updated", t(f"{name} vẫn báo còn bản mới. Xem nhật ký.", f"{name} still says an update is waiting. Look at the log."))


def _purge(ha, job, keep_days):
    ha.call("recorder.purge", {"keep_days": keep_days, "repack": True})


def _start_app(ha, job, slug):
    ha.ask("supervisor/api", 180, endpoint=f"/addons/{slug}/start", method="post", timeout=170)
    state = ha.ask("supervisor/api", endpoint=f"/addons/{slug}/info", method="get").get("state")
    if state != "started":
        raise Problem("still_failing", t("Ứng dụng vẫn chưa chạy. Xem nhật ký của nó.", "The app is still not running. Look at its log."))


def _auto_update(ha, job, entity_id, options):
    shop.auto_update(ha, entity_id, options["time"], options["restart"])
    remember("auto_update", t("tự cập nhật tiện ích Lumio", "updating the Lumio integration at night"), None)


AGAIN = {"restart", "update_lumio"}  # the new files run only after a restart


def _do(ha: HA, job, item: dict, options: dict, supervised: bool) -> bool:
    """Run one fix. True: Home Assistant has to restart afterwards."""
    action, args = item["fix"]["action"], item["fix"]["args"]
    if action == "assign_rooms":
        _assign_rooms(ha, job, **args)
    elif action == "remove_entities":
        _remove_entities(ha, job, **args)
    elif action == "backup_schedule":
        _backup_schedule(ha, job, options, supervised)
    elif action == "backup_now":
        backup(ha, job, supervised)
    elif action == "reload":
        _reload(ha, job, **args)
    elif action == "update":
        _update(ha, job, **args)
        return item["id"] == "update.community"
    elif action == "purge":
        _purge(ha, job, **args)
    elif action == "start_app":
        _start_app(ha, job, **args)
    elif action == "install_lumio":
        shop.install(ha, job)
        return False  # Home Assistant loads a new integration without a restart
    elif action == "update_lumio":
        shop.update(ha, job, **args)
    elif action == "auto_update":
        _auto_update(ha, job, options=options, **args)
    elif action != "restart":
        raise Problem("unknown_action", action)
    return action in AGAIN


_ORDER = ["backup_schedule", "backup_now", "assign_rooms", "reload", "start_app", "auto_update", "remove_entities", "install_lumio", "update_lumio", "update", "purge", "restart"]


def job(job) -> None:
    """Everything agreed to, one after the other, then the check again."""
    report, choice = load("report.json"), load("decisions.json")
    if not report or not choice or choice["report"] != report["id"]:
        raise Problem("no_decision", t("Chưa có lựa chọn nào cho danh sách này. Hãy mở trang để khách chọn.", "Nothing was decided for this list yet. Open the page so the customer can choose."))
    if time.time() - choice["at"] > VALID:
        raise Problem("decision_old", t("Lời đồng ý đã quá một giờ. Hãy hỏi lại khách.", "The agreement is more than an hour old. Ask the customer again."))
    if choice.get("done"):
        raise Problem("already_done", t("Các mục này đã làm rồi. Hãy kiểm tra lại.", "These were done already. Check again."))
    todo = [i for i in report["items"] if i["id"] in choice["agreed"]]
    todo.sort(key=lambda i: _ORDER.index(i["fix"]["action"]))
    save("decisions.json", {**choice, "done": True})
    save("titles.json", {**(load("titles.json") or {}), **{i["id"]: i["title"] for i in todo}})  # for the summary
    if not todo:
        job.set(state="done", result={"fixed": [], "failed": [], "left": []}, say=t("Không sửa gì.", "Nothing was changed."))
        return
    ha, supervised = connection(), report["supervised"]
    results, again, guarded = {}, False, None
    for item in todo:
        job.step(t("Đang làm: ", "Now: ") + item["title"])
        try:
            if item["fix"]["risk"] != "safe" and guarded is None:
                guarded = True
                if not _fresh(ha):
                    try:
                        backup(ha, job, supervised)
                    except (Problem, OSError) as err:
                        guarded = False
                        job.step(getattr(err, "text", str(err)))
            if item["fix"]["risk"] != "safe" and not guarded:
                raise Problem("no_backup", t("Bỏ qua vì chưa sao lưu được.", "Skipped, because there is no backup."))
            again = _do(ha, job, item, choice["agreed"][item["id"]], supervised) or again
            results[item["id"]] = None
        except Problem as err:
            results[item["id"]] = err.text
        except OSError as err:
            results[item["id"]] = t("Mất kết nối giữa chừng: ", "The connection was lost: ") + str(err)
            ha.wait_ready(120, gone_first=False)
        note("fix", item=item["id"], action=item["fix"]["action"], error=results[item["id"]])
    if again:
        try:
            restart(ha, job)
        except Problem as err:
            results.update({i["id"]: err.text for i in todo if i["fix"]["action"] in AGAIN and results[i["id"]] is None})
    job.step(t("Kiểm tra lại.", "Checking again."))
    time.sleep(3)
    after = checks.run(ha, only=report.get("only"))
    still = {i["id"] for i in after["items"]}
    for item in todo:
        if results[item["id"]] is None and item["id"] in still and item["fix"]["action"] not in ("purge", "update"):
            results[item["id"]] = t("Đã làm nhưng vẫn còn lỗi.", "Done, but the problem is still there.")
    fixed = [i["title"] for i in todo if results[i["id"]] is None]
    failed = [{"title": i["title"], "reason": results[i["id"]]} for i in todo if results[i["id"]] is not None]
    new = [i for i in after["items"] if i["id"] not in {row["id"] for row in report["items"]}]
    say = t(f"Đã sửa xong {len(fixed)} mục.", f"Fixed {len(fixed)}.")
    if failed:
        say += t(f" {len(failed)} mục chưa được.", f" {len(failed)} did not work.")
    consent.trace(ha, fixed, [row["title"] for row in failed], choice["by"])
    ha.close()
    job.set(state="done", say=say, result={"fixed": fixed, "failed": failed, "left": len(after["items"]), "new": [{"id": i["id"], "title": i["title"], "fix": i["fix"]["kind"]} for i in new]})
