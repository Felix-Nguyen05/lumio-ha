"""What people do in each kind of room, and what that asks of the screen."""

from __future__ import annotations

import re
import unicodedata

from .core import t


def simple(text: str) -> str:
    """Lower case, no accents, words apart."""
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in text if not unicodedata.combining(c))).split())


# kind of room -> (words in its name, icon, how it is used, moments).
# A moment: (name, icon, the kinds of device it needs, most important first)
ROOMS = {
    "altar": (r"\btho\b|altar|prayer", "candle", ("Nơi trang nghiêm, ít người ra vào. Cần đèn thờ, quạt hút và cảnh báo khói, không cần nhiều nút.", "A quiet room. It needs its lights, the extractor and a smoke warning, not many buttons."), [
        (("Khi thắp hương", "While praying"), "candle", ("light", "fan", "hood")), (("An toàn", "Safety"), "smoke-detector", ("smoke", "motion", "plug")),
    ]),
    "kids": (r"\b(tre|be|con|em be|con trai|con gai)\b(?!p)|kid|child|nursery|baby", "baby-face", ("Trẻ chơi, học và ngủ. Ưu tiên nhiệt độ êm, đèn dịu buổi tối, nút to; không để thứ nguy hiểm trong tầm tay.", "Children play, learn and sleep. A steady temperature, soft light in the evening and big buttons; nothing risky within reach."), [
        (("Giờ học và chơi", "Play and homework"), "weather-sunny", ("light", "cover", "fan", "plug")), (("Giờ ngủ", "Bedtime"), "moon-waning-crescent", ("light", "ac", "cover", "speaker", "fan")), (("Trông bé", "Keep an eye"), "cctv", ("camera", "motion", "window", "humidifier")),
    ]),
    "bedroom": (r"\bngu\b|bed ?room|master|guest room|ong ba|bo me|\bbed\b", "bed", ("Dùng nhiều nhất lúc đi ngủ và thức dậy, thường trong bóng tối. Cần một chạm tắt hết, rèm và điều hòa ngay tầm tay.", "Used most at bedtime and on waking, often in the dark. One tap for everything off, with curtains and air conditioning at hand."), [
        (("Đi ngủ", "Going to bed"), "moon-waning-crescent", ("light", "cover", "ac", "lock", "fan")), (("Thức dậy", "Waking up"), "weather-sunny", ("cover", "light", "speaker", "heater")), (("Nằm nghỉ", "Resting"), "bed", ("ac", "fan", "tv", "speaker", "humidifier", "plug")),
    ]),
    "bathroom": (r"\btam\b|\bwc\b|toilet|ve sinh|bath|shower|restroom", "shower", ("Vào nhanh ra nhanh, tay ướt. Cần đèn tự bật, bình nóng lạnh bật trước và tự tắt, quạt hút ẩm.", "In and out, with wet hands. Lights by themselves, a water heater that switches itself off, and a fan against damp."), [
        (("Trước khi tắm", "Before a shower"), "water-boiler", ("heater", "light", "fan", "hood")), (("Sau khi dùng", "Afterwards"), "exit-run", ("light", "fan", "leak", "plug")),
    ]),
    "kitchen": (r"\bbep\b|kitchen|pantry", "stove", ("Tay bận, nhiều hơi nóng và khói. Cần đèn sáng, hút mùi, và cảnh báo khói, ga, rò nước nhìn thấy ngay.", "Busy hands, heat and steam. Bright light, the hood, and smoke, gas and leak warnings in plain sight."), [
        (("Đang nấu", "Cooking"), "stove", ("hood", "light", "fan", "speaker")), (("An toàn bếp", "Kitchen safety"), "smoke-detector", ("smoke", "gas", "leak", "valve")), (("Dọn xong", "Cleaned up"), "broom", ("light", "plug", "vacuum", "heater")),
    ]),
    "dining": (r"\ban\b|dining", "silverware-fork-knife", ("Cả nhà ngồi cùng nhau. Ánh sáng ấm và nhạc nhẹ quan trọng hơn nhiều nút.", "The family sits together. Warm light and soft music matter more than many buttons."), [
        (("Bữa ăn", "Meal"), "silverware-fork-knife", ("light", "speaker", "fan", "ac")), (("Ăn xong", "After the meal"), "broom", ("light", "vacuum", "plug")),
    ]),
    "office": (r"lam viec|office|study|\bhoc\b|doc sach|library|work ?shop|xuong", "desk", ("Ngồi lâu, cần tập trung. Ánh sáng đủ, không khí tốt, máy móc tắt hẳn khi về.", "Long hours of focus. Enough light, good air, and everything off when leaving."), [
        (("Tập trung", "Focus"), "desk", ("light", "ac", "plug", "fan", "cover")), (("Nghỉ tay", "A break"), "music", ("speaker", "cover", "tv")), (("Ra về", "Leaving"), "exit-run", ("plug", "light", "ac", "window")),
    ]),
    "garage": (r"gara|xe\b|parking|car ?port", "car", ("Ra vào bằng xe, hay quên đóng cửa. Cần thấy cửa đang mở hay đóng, đèn tự bật.", "Coming and going by car, and the door is easily forgotten. See whether it is open, and light by itself."), [
        (("Ra vào", "Coming and going"), "garage", ("gate", "light", "camera", "lock")), (("Đã đóng chưa?", "Is it closed?"), "shield-home", ("door", "motion", "smoke", "plug")),
    ]),
    "yard": (r"\bsan\b|vuon|yard|garden|outdoor|ngoai troi|(?<!ban )\bcong\b|gate|pool|ho boi|san thuong|roof", "pine-tree", ("Cửa ngõ của nhà. Cần khóa, cổng, camera và đèn ngoài trời; tối đến thì an ninh là chính.", "The way into the home. Lock, gate, camera and outdoor lights; at night security comes first."), [
        (("Ra vào nhà", "Coming and going"), "gate", ("gate", "lock", "light")), (("Ai ngoài kia?", "Who is there?"), "cctv", ("camera", "motion", "door", "window")), (("Buổi tối", "Evening"), "moon-waning-crescent", ("light", "lock", "valve", "plug")),
    ]),
    "balcony": (r"ban cong|balcon|logia|phoi", "balcony", ("Phơi đồ, trồng cây, hóng mát. Cần đèn, giàn phơi, van tưới và cửa.", "Laundry, plants and fresh air. Light, drying rack, watering and the door."), [
        (("Hóng mát", "Fresh air"), "balcony", ("light", "fan", "speaker")), (("Cây và đồ phơi", "Plants and laundry"), "flower", ("valve", "cover", "plug", "door")),
    ]),
    "laundry": (r"giat|laundry|utility", "washing-machine", ("Máy chạy lâu, người không đứng cạnh. Cần biết xong chưa và có rò nước không.", "Machines run for long with nobody near. Is it done, and is anything leaking?"), [
        (("Đang giặt", "Washing"), "washing-machine", ("plug", "leak", "light", "fan")), (("Xong việc", "Done"), "check", ("light", "valve", "fan")),
    ]),
    "passage": (r"cau thang|hanh lang|hall|stair|corridor|entrance|entry|foyer|sanh|loi vao|cua chinh|tien sanh", "stairs", ("Chỉ đi ngang vài giây. Đèn nên tự bật tự tắt, khóa và trạng thái cửa nhìn thấy ngay.", "Only seconds at a time. Lights by themselves, with the lock and doors in plain sight."), [
        (("Về nhà", "Coming home"), "home", ("lock", "light", "ac")), (("Ra khỏi nhà", "Leaving"), "exit-run", ("light", "lock", "door", "window", "plug", "camera")),
    ]),
    "living": (r"khach|living|family|lounge|sinh hoat|phong chung|\btv\b|cinema|giai tri|media", "sofa", ("Cả nhà dùng chung, nhiều tình huống: tiếp khách, xem phim, nghỉ trưa. Cần đổi không khí nhanh bằng ít thao tác.", "Shared by everyone: guests, films, a midday rest. Change the mood in few taps."), [
        (("Tiếp khách", "Guests"), "sofa", ("light", "ac", "fan", "cover")), (("Xem phim", "Movie"), "movie-open", ("tv", "speaker", "light", "cover")), (("Ra khỏi phòng", "Leaving the room"), "exit-run", ("light", "ac", "fan", "plug", "window", "vacuum")),
    ]),
}
OTHER = ("home", ("Chưa rõ phòng này dùng để làm gì. Hãy hỏi khách rồi chọn kiểu phù hợp.", "It is not clear how this room is used. Ask the customer, then choose what fits."), [
    (("Khi vào phòng", "Entering"), "home", ("light", "ac", "fan", "cover", "speaker", "tv")), (("Khi ra khỏi phòng", "Leaving"), "exit-run", ("light", "plug", "lock", "door", "window")),
])


def kind_of_room(name: str) -> str:
    words = simple(name)
    return next((kind for kind, row in ROOMS.items() if re.search(row[0], words)), "other")


def about(kind: str) -> tuple:
    """(icon, context text, moments)"""
    row = ROOMS.get(kind)
    return row[1:] if row else OTHER


# ---- devices ----

KINDS = {  # kind -> (icon, colour when on, name of its group)
    "light": ("lightbulb", "#f5a524", ("Ánh sáng", "Light")), "ac": ("air-conditioner", "#2f8fe0", ("Khí hậu", "Climate")), "fan": ("fan", "#12a5b8", ("Khí hậu", "Climate")), "humidifier": ("air-humidifier", "#12a5b8", ("Khí hậu", "Climate")),
    "cover": ("curtains", "#8b5cf6", ("Rèm và cửa", "Covers and doors")), "gate": ("garage", "#8b5cf6", ("Rèm và cửa", "Covers and doors")), "lock": ("lock", "#1f9d55", ("An ninh", "Security")), "camera": ("cctv", "#1f9d55", ("An ninh", "Security")),
    "door": ("door", "#e5484d", ("An ninh", "Security")), "window": ("window-closed", "#e5484d", ("An ninh", "Security")), "motion": ("motion-sensor", "#e5484d", ("An ninh", "Security")),
    "smoke": ("smoke-detector", "#e5484d", ("An toàn", "Safety")), "gas": ("gas-cylinder", "#e5484d", ("An toàn", "Safety")), "leak": ("water-alert", "#e5484d", ("An toàn", "Safety")),
    "tv": ("television", "#3b6fe0", ("Giải trí", "Media")), "speaker": ("speaker", "#3b6fe0", ("Giải trí", "Media")), "hood": ("fan", "#12a5b8", ("Thiết bị", "Appliances")), "heater": ("water-boiler", "#e8703a", ("Thiết bị", "Appliances")),
    "vacuum": ("robot-vacuum", "#12a5b8", ("Thiết bị", "Appliances")), "valve": ("valve", "#2f8fe0", ("Thiết bị", "Appliances")), "plug": ("power-socket-eu", "#f5a524", ("Thiết bị", "Appliances")), "alarm": ("shield-home", "#1f9d55", ("An ninh", "Security")),
}
SENSES = {"temperature": "thermometer", "humidity": "water-percent", "carbon_dioxide": "molecule-co2", "pm25": "blur", "illuminance": "brightness-5"}
_BINARY = {"door": "door", "garage_door": "door", "opening": "door", "window": "window", "motion": "motion", "occupancy": "motion", "presence": "motion", "smoke": "smoke", "gas": "gas", "carbon_monoxide": "gas", "moisture": "leak"}
_PLAIN = {"climate": "ac", "fan": "fan", "humidifier": "humidifier", "lock": "lock", "camera": "camera", "vacuum": "vacuum", "valve": "valve", "water_heater": "heater", "alarm_control_panel": "alarm", "light": "light"}


def kind_of(entity: str, attributes: dict, name: str) -> str | None:
    """Which of KINDS an entity is; what it is called decides for switches."""
    domain, shape, words = entity.split(".")[0], attributes.get("device_class"), simple(name)
    if domain in _PLAIN:
        return _PLAIN[domain]
    if domain == "cover":
        return "gate" if shape in ("garage", "gate", "door") or re.search(r"cong|gara|cua cuon|gate", words) else "cover"
    if domain == "media_player":
        return "tv" if shape == "tv" or re.search(r"\btv\b|ti vi|tivi|television", words) else "speaker"
    if domain == "binary_sensor":
        return _BINARY.get(shape)
    if domain == "switch":
        for kind, rule in (("heater", r"nong lanh|binh nong|water heater|boiler"), ("hood", r"hut mui|hood|hut khoi"), ("light", r"\bden\b|light|lamp"), ("fan", r"\bquat\b|\bfan\b"), ("tv", r"\btv\b|ti vi|tivi"), ("valve", r"\bvan\b|tuoi|valve|sprinkler")):
            if re.search(rule, words):
                return kind
        return "plug"
    return None


# ---- habits: small automations worth offering ----


def _tell(title: str, text: str, key: str) -> dict:
    return {"action": "persistent_notification.create", "data": {"title": title, "message": text, "notification_id": key}}


def _state(entities, to, **more) -> dict:
    return {"trigger": "state", "entity_id": entities, "to": to, **more}


def habits(room: str, kind: str, have: dict) -> list:
    """Automations that fit this room and can be built from what it has."""
    ids, found = {k: [d["entity"] for d in v] for k, v in have.items()}, []

    def offer(key, text, why, **config):
        found.append({"key": key, "text": text, "why": why, "config": {"alias": f"{room} · {text}", "mode": "single", "conditions": [], **config}})

    def flip(entities, on):
        return {"action": f"homeassistant.turn_{'on' if on else 'off'}", "target": {"entity_id": entities}}

    lights = ids.get("light", [])
    if ids.get("motion") and lights and kind in ("passage", "bathroom", "garage", "yard", "laundry", "kitchen", "other"):
        dark = [{"condition": "sun", "after": "sunset", "before": "sunrise"}] if kind in ("yard", "garage") else []
        offer("motion_light", t("có người thì đèn sáng, 3 phút sau tự tắt", "light on with motion, off after 3 minutes"), t("Không phải tìm công tắc trong tối.", "No search for the switch in the dark."),
              mode="restart", conditions=dark, triggers=[_state(ids["motion"], "on")], actions=[flip(lights, True), {"wait_for_trigger": [_state(ids["motion"], "off", **{"for": {"minutes": 3}})]}, flip(lights, False)])
    if lights and kind in ("living", "kitchen", "dining", "office", "balcony"):
        offer("night_off", t("tắt đèn lúc 23:30", "lights off at 23:30"), t("Đèn quên tắt không sáng cả đêm.", "Forgotten lights do not burn all night."), triggers=[{"trigger": "time", "at": "23:30:00"}], actions=[flip(lights, False)])
    if ids.get("heater"):
        offer("heater_off", t("bình nóng lạnh tự tắt sau 45 phút", "water heater off after 45 minutes"), t("An toàn hơn và đỡ tốn điện.", "Safer, and it saves power."), triggers=[_state(ids["heater"], None, **{"not_to": ["off", "unavailable", "unknown"], "for": {"minutes": 45}}) if ids["heater"][0].startswith("water_heater") else _state(ids["heater"], "on", **{"for": {"minutes": 45}})], actions=[flip(ids["heater"], False)])
    if ids.get("hood"):
        offer("hood_off", t("máy hút mùi tự tắt sau 30 phút", "hood off after 30 minutes"), t("Hút hết mùi rồi tự nghỉ.", "It clears the air, then stops."), triggers=[_state(ids["hood"], "on", **{"for": {"minutes": 30}})], actions=[flip(ids["hood"], False)])
    danger = ids.get("smoke", []) + ids.get("gas", []) + ids.get("leak", [])
    if danger:
        offer("danger", t("báo ngay khi có khói, ga hoặc rò nước", "warn at once about smoke, gas or a leak"), t("Hiện thông báo trong Home Assistant và bật đèn phòng này.", "Shows a notification in Home Assistant and turns this room's lights on."),
              triggers=[_state(danger, "on")], actions=[_tell(t(f"Kiểm tra {room} ngay", f"Check {room} now"), "{{ trigger.to_state.name }}", f"lumio_danger_{simple(room).replace(' ', '_')}"), *([flip(lights, True)] if lights else [])], mode="queued")
    doors = ids.get("door", []) + [e for e in ids.get("gate", [])]
    if doors and kind in ("garage", "yard", "passage", "balcony", "other"):
        offer("left_open", t("nhắc khi cửa mở quá 10 phút", "remind when a door is open over 10 minutes"), t("Hay quên đóng nhất là cửa cổng và cửa xe.", "Gates and garage doors are forgotten most."),
              triggers=[_state(ids["door"], "on", **{"for": {"minutes": 10}})] * bool(ids.get("door")) + [_state(ids["gate"], "open", **{"for": {"minutes": 10}})] * bool(ids.get("gate")), actions=[_tell(t("Cửa còn mở", "A door is still open"), "{{ trigger.to_state.name }}", f"lumio_open_{simple(room).replace(' ', '_')}")], mode="queued")
    if ids.get("window") and ids.get("ac"):
        offer("window_ac", t("mở cửa sổ quá 3 phút thì tắt điều hòa", "air conditioning off when a window is open over 3 minutes"), t("Không làm mát ra ngoài trời.", "No cooling the garden."), triggers=[_state(ids["window"], "on", **{"for": {"minutes": 3}})], actions=[{"action": "climate.turn_off", "target": {"entity_id": ids["ac"]}}])
    if ids.get("cover") and kind == "bedroom":
        offer("morning", t("mở rèm lúc 6:30 các ngày trong tuần", "open the curtains at 6:30 on weekdays"), t("Thức dậy bằng ánh sáng, dễ chịu hơn chuông.", "Waking with daylight is kinder than an alarm."), conditions=[{"condition": "time", "weekday": ["mon", "tue", "wed", "thu", "fri"]}], triggers=[{"trigger": "time", "at": "06:30:00"}], actions=[{"action": "cover.open_cover", "target": {"entity_id": ids["cover"]}}])
    return found
