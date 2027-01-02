// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// Tile markup per kind × size, ported from the PLAN-033 panel design (design/ha-ui/TILES-SPEC.md).
// Controls carry data-* attributes; the card turns them into service calls.
import {ICONS} from "./lumio-room-icons.js?v=4";
import {CALL, HOUSE, bucket, lunar, lunarYearName, parseWidget, widgetNames} from "./lumio-room-core.js?v=14";

export const WORDS = {
  on: ["Bật", "On"], onNow: ["Đang bật", "On"], off: ["Tắt", "Off"], unavailable: ["Mất kết nối", "Offline"], unknown: ["Chưa có dữ liệu", "Unknown"],
  weather: ["Thời tiết", "Weather"], house: ["Cả nhà", "Whole home"], house_d: ["Đèn, khóa, camera… trên máy", "Lights, locks, cameras… on the panel"],
  call: ["Gọi phòng", "Call a room"], call_d: ["Nói chuyện với phòng khác, trên máy", "Talk to another room, on the panel"],
  open: ["Mở", "Open"], close: ["Đóng", "Close"], stop: ["Dừng", "Stop"], opening: ["Đang mở…", "Opening…"],
  closing: ["Đang đóng…", "Closing…"], closed: ["Đã đóng", "Closed"], openAll: ["Mở hết", "Fully open"],
  partly: ["Mở một phần", "Partly open"], openPct: ["Mở {0}%", "Open {0}%"],
  brightness: ["Độ sáng", "Brightness"], colorTemp: ["Nhiệt độ màu", "Colour temperature"],
  warm: ["Ấm", "Warm"], cool: ["Lạnh", "Cool"], quickColor: ["Màu nhanh", "Quick colours"],
  relax: ["Thư giãn", "Relax"], read: ["Đọc", "Read"], focus: ["Tập trung", "Focus"], night: ["Đêm", "Night"],
  presets: ["Cài sẵn", "Presets"],
  heat: ["Sưởi", "Heat"], cool_mode: ["Làm lạnh", "Cool"], dry: ["Hút ẩm", "Dry"], fan_only: ["Quạt", "Fan"],
  auto: ["Tự động", "Auto"], heat_cool: ["Tự động", "Heat/cool"], mode: ["Chế độ", "Mode"], fanSpeed: ["Tốc độ gió", "Fan speed"],
  swing: ["Đảo gió", "Swing"], room: ["Trong phòng", "Room"], humidity: ["Độ ẩm", "Humidity"],
  warmer: ["Tăng nhiệt độ", "Increase temperature"], cooler: ["Giảm nhiệt độ", "Decrease temperature"],
  humidifier: ["Tạo ẩm", "Humidify"], dehumidifier: ["Hút ẩm", "Dehumidify"], humidifying: ["Đang tạo ẩm", "Humidifying"],
  drying: ["Đang hút ẩm", "Drying"], resting: ["Đang nghỉ", "Idle"], setTo: ["Đặt {0}%", "Set {0}%"],
  moister: ["Tăng độ ẩm đặt", "Increase target humidity"], drier: ["Giảm độ ẩm đặt", "Decrease target humidity"],
  speed: ["Tốc độ", "Speed"], level: ["Mức {0}", "Speed {0}"], reverse: ["Đảo chiều", "Reverse"], oscillate: ["Xoay", "Oscillate"],
  playing: ["Đang phát", "Playing"], paused: ["Tạm dừng", "Paused"], idle: ["Chờ", "Idle"], standby: ["Chờ", "Standby"],
  play: ["Phát", "Play"], pause: ["Tạm dừng", "Pause"], prev: ["Bài trước", "Previous"], next: ["Bài sau", "Next"],
  volume: ["Âm lượng", "Volume"], source: ["Nguồn", "Source"],
  disarmed: ["Đã tắt báo động", "Disarmed"], armed_home: ["Bật · ở nhà", "Armed · home"], armed_away: ["Bật · đi vắng", "Armed · away"],
  armed_night: ["Bật · ban đêm", "Armed · night"], armed_vacation: ["Bật · đi xa", "Armed · vacation"],
  armed_custom_bypass: ["Bật · tuỳ chỉnh", "Armed · custom"], arming: ["Đang bật…", "Arming…"], pending: ["Sắp báo động…", "Pending…"],
  triggered: ["Đang báo động!", "Triggered!"],
  locked: ["Đã khoá", "Locked"], unlocked: ["Đang mở", "Unlocked"], locking: ["Đang khoá…", "Locking…"],
  unlocking: ["Đang mở khoá…", "Unlocking…"], jammed: ["Bị kẹt", "Jammed"],
  holdOpen: ["Giữ 1 s để mở", "Hold 1 s to open"], holdUnlock: ["Giữ 1 s để mở khoá", "Hold 1 s to unlock"], holdLock: ["Giữ 1 s để khoá", "Hold 1 s to lock"],
  battery: ["Pin", "Battery"], changed: ["Đổi lúc {0}", "Changed at {0}"],
  power: ["Công suất", "Power"], today: ["Hôm nay", "Today"], week: ["7 ngày · kWh", "7 days · kWh"],
  low: ["Thấp", "Low"], high: ["Cao", "High"], avg: ["TB", "Avg"], hours24: ["24 giờ", "24 h"],
  run: ["Chạm để chạy", "Tap to run"], devices: ["{0} thiết bị", "{0} devices"], activate: ["Chạy", "Run"],
  start: ["Chạy", "Start"], dock: ["Về trạm", "Dock"], cleaning: ["Đang dọn", "Cleaning"], docked: ["Ở trạm", "Docked"],
  returning: ["Đang về trạm", "Returning"], expand: ["Phóng to", "Expand"], refresh: ["Làm mới ảnh", "Refresh snapshot"],
  more: ["Chi tiết", "More info"], lunar: ["Âm lịch {0}/{1} · {2}", "Lunar {0}/{1} · {2}"],
  weekdays: [["Chủ Nhật", "Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy"],
    ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]],
  detected: ["Phát hiện", "Detected"], clear: ["Bình thường", "Clear"],
  mowing: ["Đang cắt cỏ", "Mowing"], trouble: ["Gặp lỗi", "Error"], sounding: ["Đang hú", "Sounding"], silent: ["Đang tắt", "Silent"],
  counting: ["Đang chạy", "Running"], not_set: ["Chưa chạy", "Not running"], at_home: ["Ở nhà", "Home"], out: ["Đi vắng", "Away"],
  now_on: ["Đang diễn ra", "Happening now"], no_event: ["Chưa có lịch", "No events"], all_done: ["Xong hết", "All done"], tasks: ["Còn {0} việc", "{0} to do"], never: ["Chưa có lần nào", "Not yet"],
};
// Home Assistant's Vietnamese calls a smoke detector at rest "Trống" (empty). These are the panel's words (strings_object.xml).
const SENSED = {smoke: ["Bình thường", "Có khói"], gas: ["Bình thường", "Rò khí gas"], carbon_monoxide: ["Bình thường", "Có khí CO"],
  moisture: ["Khô", "Có nước"], motion: ["Không có chuyển động", "Có chuyển động"], occupancy: ["Vắng", "Có người"],
  sound: ["Yên tĩnh", "Có tiếng động"], vibration: ["Không rung", "Có rung"], tamper: ["Bình thường", "Bị tác động"], moving: ["Đứng yên", "Đang di chuyển"],
  running: ["Không chạy", "Đang chạy"], power: ["Mất điện", "Có điện"], plug: ["Chưa cắm", "Đã cắm"], connectivity: ["Mất kết nối", "Có kết nối"], update: ["Đã mới nhất", "Có bản mới"],
  battery: ["Còn pin", "Sắp hết pin"], battery_charging: ["Không sạc", "Đang sạc"], problem: ["Bình thường", "Có sự cố"], safety: ["An toàn", "Không an toàn"],
  heat: ["Bình thường", "Nóng"], cold: ["Bình thường", "Lạnh"], light: ["Tối", "Có ánh sáng"], lock: ["Đã khóa", "Chưa khóa"]};
export const word = (key, lang, ...args) =>
  String(WORDS[key]?.[lang] ?? key).replace(/\{(\d)\}/g, (_, i) => args[i] ?? "");

const ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
export const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ESC[c]);
const stroked = ([width, paths], size, part = "") => `<svg class="i${part}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor"` +
  ` stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;
export const svg = (name, size = 24) => ICONS[name] ? stroked(ICONS[name], size) : "";
const attr = (name, value) => value === undefined ? "" : ` ${name}="${esc(typeof value === "string" ? value : JSON.stringify(value))}"`;
// One control. act = "domain.service"; data is merged with {entity_id}.
const btn = (cls, content, label, act, data, extra = "") =>
  `<button type="button" class="${cls}" aria-label="${esc(label)}"${attr("data-act", act)}${attr("data-data", data)}${extra}>${content}</button>`;
// HA translates attribute values (fan_mode "low" → "Thấp") when the frontend offers it.
const attrText = (c, attr, value) => c.hass?.formatEntityAttributeValue?.(c.state, attr, value) || value;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const fmt = (n, digits = 1) => Number.isFinite(n) ? (Math.round(n * 10 ** digits) / 10 ** digits).toLocaleString("en-US").replace(/,/g, " ") : "–";

export const ACCENT = {light: "amber", cover: "blue", climate: "teal", fan: "teal", humidifier: "teal", media_player: "violet",
  lock: "green", switch: "green", sensor: "teal", binary_sensor: "teal", weather: "blue", scene: "amber",
  camera: "amber", vacuum: "teal", valve: "blue", water_heater: "amber", clock: "amber", energy: "amber", house: "amber", call: "green", alarm_control_panel: "red",
  lawn_mower: "green", siren: "red", button: "teal", input_button: "teal", select: "violet", input_select: "violet", number: "teal", input_number: "teal",
  timer: "amber", person: "green", calendar: "blue", todo: "teal", event: "teal"};
// What these hold is a choice or a moment: a choice that is called "on" does not make them on.
const STILL = new Set(["button", "input_button", "select", "input_select", "number", "input_number", "todo", "event"]);
const RGB_MODES = ["hs", "rgb", "rgbw", "rgbww", "xy"];

// "energy": every tile the panel draws by itself but the clock and the weather, those of time and date too (C-034, C-049).
export function kindOf(id) {
  return id === "clock" ? "clock" : id === "weather" ? "weather" : id === HOUSE ? "house" : id === CALL ? "call" : parseWidget(id) ? "energy" : id.split(".")[0];
}
export function isOn(kind, state) {
  if (!state) return false;
  const s = state.state;
  if (STILL.has(kind)) return false;
  if (kind === "lawn_mower") return s === "mowing";
  if (kind === "timer") return s === "active";
  if (kind === "person") return s === "home";
  if (kind === "cover") return s === "open" || s === "opening" || (state.attributes.current_position ?? 0) > 0;
  if (kind === "valve") return s === "open" || s === "opening";
  if (kind === "climate" || kind === "water_heater") return s !== "off" && s !== "unavailable" && s !== "unknown";
  if (kind === "media_player") return ["playing", "paused", "on", "buffering"].includes(s);
  if (kind === "lock") return s === "locked";
  if (kind === "alarm_control_panel") return s.startsWith("armed_") || ["arming", "pending", "triggered"].includes(s);
  return s === "on" || s === "playing" || s === "cleaning";
}
export const offline = (kind, state) => !!state && state.state === "unavailable" && kind !== "clock";

// Light helpers
const pctOf = state => state.state === "on" ? Math.round(clamp(Number.isFinite(state.attributes.brightness) ? state.attributes.brightness : 255, 0, 255) / 2.55) : 0;
const isRgb = attrs => attrs.supported_color_modes?.some(m => RGB_MODES.includes(m));
const isCt = attrs => attrs.supported_color_modes?.includes("color_temp");
function kelvinRgb(k) {
  const t = clamp((k - 2700) / 3800, 0, 1), mix = (a, b, f) => a.map((v, i) => Math.round(v + (b[i] - v) * f));
  return t < .5 ? mix([255, 166, 77], [244, 241, 234], t * 2) : mix([244, 241, 234], [156, 195, 255], (t - .5) * 2);
}
// Attribute values end up in style="" and markup: accept only finite numbers there.
const num = (value, fallback) => Number.isFinite(value) ? value : fallback;
const rgbOf = value => Array.isArray(value) && value.length >= 3 && value.slice(0, 3).every(Number.isFinite) ?
  value.slice(0, 3).map(v => Math.round(clamp(v, 0, 255))) : null;
function lightColor(attrs) {
  if (rgbOf(attrs.rgb_color)) return rgbOf(attrs.rgb_color);
  if (Number.isFinite(attrs.color_temp_kelvin)) return kelvinRgb(attrs.color_temp_kelvin);
  return [255, 181, 71];
}
const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const hex = c => "#" + c.map(v => v.toString(16).padStart(2, "0")).join("").toUpperCase();

function lightIcon(id, on) {
  const s = on ? "on" : "off";
  if (/strip|led|hat|hắt/.test(id)) return "dev_led_strip_" + s;
  if (/desk|ban/.test(id)) return "dev_light_desk_" + s;
  if (/night|ngu/.test(id)) return "dev_night_light_" + s;
  return "dev_light_ceiling_" + s;
}
/** A cover people come in through: opened by holding, never by one tap. The same classes as on the panel (ObjectModel.entrance). */
export const isEntrance = (kind, state) => kind === "cover" && ["door", "garage", "gate"].includes(state?.attributes?.device_class);
const COVER_ICONS = {door: "sensor_door_", gate: "sensor_door_", window: "sensor_window_", awning: "dev_blind_", blind: "dev_blind_", shade: "dev_blind_", shutter: "dev_blind_"};

// Helpers and plain switches carry no class, so their name tells what they stand for: the words of the panel (IconMap.byName).
const GENERIC = ["switch", "input_boolean", "input_number", "number", "input_select", "select"];
const NAMED = [
  [/ (nhiet do mau|color temp|kelvin) /, () => "sensor_temperature"],
  [/ (do sang|brightness|dim) /, () => "sys_brightness"],
  [/ (rem|curtain|blind|man cua) /, on => "dev_curtain_" + (on ? "open" : "closed")],
  [/ (khoa|lock) /, on => "dev_lock_" + (on ? "locked" : "unlocked")],
  [/ (dieu hoa|may lanh|ac|air con|aircon) /, on => "dev_ac_" + (on ? "on" : "off")],
  [/ (quat|fan) /, () => "dev_fan"],
  [/ (den|light|lamp) /, on => "dev_bulb_" + (on ? "on" : "off")],
  [/ (tivi|tv) /, on => "dev_tv_" + (on ? "on" : "off")],
];
const wordsOf = name => ` ${String(name || "").toLowerCase().normalize("NFD").replace(/\p{M}+/gu, "").replace(/đ/g, "d").replace(/[^a-z0-9]+/g, " ").trim()} `;
const iconByName = (name, on) => NAMED.find(([say]) => say.test(wordsOf(name)))?.[1](on);
/** As on the panel (DeviceModel.Shape): by its icon in HA, or by its name, since most people never set an icon. */
const ceilingFan = a => String(a.icon || "").includes("ceiling-fan") || / (quat tran|ceiling fan) /.test(wordsOf(a.friendly_name));

// The panel's own (IconMap.sensor), as far as the set here has them.
const SENSOR_ICONS = {temperature: "sensor_temperature", humidity: "sensor_humidity", water: "sensor_humidity", moisture: "sensor_humidity", illuminance: "sensor_illuminance", carbon_dioxide: "sensor_co2",
  power: "energy_home", energy: "energy_home", voltage: "sys_power", current: "sys_power", signal_strength: "sys_wifi_3", sound_pressure: "sys_sound", gas: "sensor_gas_clear",
  precipitation: "weather_rain", precipitation_intensity: "weather_rain", wind_speed: "weather_fog"};
for (const dust of ["aqi", "pm1", "pm25", "pm4", "pm10", "carbon_monoxide", "ozone", "nitrogen_dioxide", "volatile_organic_compounds", "volatile_organic_compounds_parts"]) SENSOR_ICONS[dust] = "sensor_aqi";

export function iconFor(kind, state, id) {
  const on = isOn(kind, state), a = state?.attributes || {};
  const named = GENERIC.includes(kind) && !a.device_class && iconByName(a.friendly_name, on);
  if (named) return named;
  switch (kind) {
    case "light": return lightIcon(id, on);
    case "cover": return a.device_class === "garage" ? "room_garage" : (COVER_ICONS[a.device_class] || "dev_curtain_") + (on ? "open" : "closed");
    case "climate": return on ? "dev_ac_on" : "dev_ac_off";
    case "fan": return ceilingFan(a) ? "dev_ceiling_fan" : "dev_fan";
    case "humidifier": return "sensor_humidity";
    case "media_player": return a.device_class === "speaker" ? (on ? "dev_speaker_on" : "dev_speaker_off") : (on ? "dev_tv_on" : "dev_tv_off");
    case "lock": return on ? "dev_lock_locked" : "dev_lock_unlocked";
    case "switch": return a.device_class === "outlet" || /plug|socket|outlet|o_cam/.test(id) ? (on ? "dev_socket_on" : "dev_socket_off") : (on ? "dev_switch_on" : "dev_switch_off");
    case "input_boolean": return on ? "dev_switch_on" : "dev_switch_off";
    case "input_number": case "number": case "input_select": case "select": return "sys_settings";
    case "sensor": return SENSOR_ICONS[a.device_class] || "ui_chart";
    case "binary_sensor": {
      const c = a.device_class, x = on;
      if (c === "door" || c === "garage_door" || c === "opening") return x ? "sensor_door_open" : "sensor_door_closed";
      if (c === "window") return x ? "sensor_window_open" : "sensor_window_closed";
      if (c === "motion") return x ? "sensor_motion_detected" : "sensor_motion_clear";
      if (c === "occupancy" || c === "presence") return x ? "sensor_presence_detected" : "sensor_presence_clear";
      if (c === "smoke") return x ? "sensor_smoke_alarm" : "sensor_smoke_clear";
      if (c === "gas" || c === "carbon_monoxide") return x ? "sensor_gas_alarm" : "sensor_gas_clear";
      if (c === "moisture") return x ? "sensor_leak_alarm" : "sensor_leak_clear";
      if (c === "lock") return x ? "dev_lock_unlocked" : "dev_lock_locked";
      if (c === "plug" || c === "power") return x ? "dev_socket_on" : "dev_socket_off";
      if (c === "connectivity") return x ? "sys_wifi_3" : "sys_wifi_off";
      if (c === "problem" || c === "safety" || c === "tamper") return x ? "ui_warning" : "ui_success";
      if (c === "heat" || c === "cold") return "sensor_temperature";
      if (c === "light") return "sensor_illuminance";
      if (c === "sound") return "sys_sound";
      if (c === "update") return "sys_update";
      return x ? "sensor_presence_detected" : "sensor_presence_clear";
    }
    case "weather": return weatherIcon(state?.state);
    case "scene": case "script": return /sleep|ngu/.test(id) ? "scene_sleep" : /movie|phim/.test(id) ? "scene_movie" : /away|out|ngoai/.test(id) ? "scene_away" :
      /morning|sang/.test(id) ? "scene_morning" : /read|doc/.test(id) ? "scene_reading" : /dinner|toi/.test(id) ? "scene_dinner" : "scene_home";
    case "camera": return on ? "dev_camera_on" : "dev_camera_off";
    case "vacuum": return "dev_vacuum";
    case "water_heater": return on ? "dev_water_heater_on" : "dev_water_heater_off";
    case "valve": return "sensor_humidity";
    case "lawn_mower": return "room_yard";
    case "siren": return "sys_volume_high";
    case "button": case "input_button": return a.device_class === "restart" ? "ui_refresh" : "media_play";
    case "timer": return "sys_clock";
    case "person": return "sys_user";
    case "calendar": return "ui_grid";
    case "todo": return "ui_check";
    case "event": return {doorbell: "dev_doorbell_off", motion: "sensor_motion_detected"}[a.device_class] || "sys_bell";
    case "alarm_control_panel": return state?.state === "triggered" ? "alarm_home" : on ? "sys_lock" : "sys_unlock";
    case "clock": return "sys_clock";
    case "house": return "ui_home";
    case "call": return "ui_call";
    case "energy": return {energy_solar: "weather_sunny", day_clock: "sys_clock", day_lunar: "weather_night", day_count: "scene_party"}[parseWidget(id)?.form]
      || (id.startsWith("day_") ? "sys_clock" : "energy_home");
  }
  return "ui_devices";
}
export function weatherIcon(condition) {
  return {sunny: "weather_sunny", "clear-night": "weather_night", cloudy: "weather_cloudy", fog: "weather_fog",
    rainy: "weather_rain", pouring: "weather_rain", "snowy-rainy": "weather_rain", lightning: "weather_thunder",
    "lightning-rainy": "weather_thunder", partlycloudy: "weather_partly_cloudy"}[condition] || "weather_partly_cloudy";
}

// What a humidifier does, in the panel's words: its action, else the kind of device, else its mode.
function moistureText(state, lang, hass) {
  const a = state.attributes, doing = a.action === "idle" ? "resting" : a.action;
  if (["humidifying", "drying", "resting"].includes(doing)) return word(doing, lang);
  if (["humidifier", "dehumidifier"].includes(a.device_class)) return word(a.device_class, lang);
  return a.mode ? hass?.formatEntityAttributeValue?.(state, "mode") || a.mode : word("onNow", lang);
}
export function statusText(kind, state, lang, hass) {
  if (!state) return word("unknown", lang);
  const t = (k, ...a) => word(k, lang, ...a), a = state.attributes;
  if (state.state === "unavailable") return t("unavailable");
  switch (kind) {
    case "light": {
      if (state.state !== "on") return t("off");
      // Like the panel (HaDevice.status): a light without a brightness reading just says it is on.
      if (!Number.isFinite(a.brightness)) return t("onNow");
      const extra = rgbOf(a.rgb_color) && a.color_mode !== "color_temp" ? hex(rgbOf(a.rgb_color)) :
        Number.isFinite(a.color_temp_kelvin) ? a.color_temp_kelvin + "\u00a0K" : "";
      return pctOf(state) + "%" + (extra ? " · " + extra : "");
    }
    case "cover": {
      if (state.state === "opening" || state.state === "closing") return t(state.state);
      const p = a.current_position;
      if (Number.isFinite(p)) return p <= 0 ? t("closed") : p >= 100 ? t("openAll") : t("openPct", Math.round(p));
      return state.state === "open" ? t("open") : t("closed");
    }
    case "climate": {
      if (state.state === "off") return t("off");
      const mode = state.state === "cool" ? t("cool_mode") : WORDS[state.state] ? t(state.state) : state.state;
      return Number.isFinite(a.temperature) ? mode + " · " + a.temperature + "°" : mode;
    }
    case "fan": return state.state === "on" ? (Number.isFinite(a.percentage) ? a.percentage + "%" : t("onNow")) : t("off");
    case "humidifier": {
      if (!["on", "off"].includes(state.state)) break;
      const now = Number.isFinite(a.current_humidity) ? Math.round(a.current_humidity) + "%" : "";
      if (state.state === "off") return t("off") + (now && " · " + t("humidity") + " " + now);
      const aim = Number.isFinite(a.humidity) ? t("setTo", Math.round(a.humidity)) : "", doing = moistureText(state, lang, hass);
      return (now ? [now, doing, aim] : [aim, doing]).filter(Boolean).join(" · ");
    }
    case "media_player": return state.state === "playing" && a.media_title ? a.media_title : WORDS[state.state] ? t(state.state) : (hass?.formatEntityState?.(state) || state.state);
    case "lock": return WORDS[state.state] ? t(state.state) : state.state;
    case "sensor": return (hass?.formatEntityState?.(state)) || (state.state + (a.unit_of_measurement ? " " + a.unit_of_measurement : ""));
    case "binary_sensor": {
      const [off, on] = SENSED[a.device_class] || [];
      if (!lang && off && ["on", "off"].includes(state.state)) return state.state === "on" ? on : off;
      return hass?.formatEntityState?.(state) || t(state.state === "on" ? "detected" : "clear");
    }
    case "scene": return t("run");
    case "lawn_mower": return {mowing: t("mowing"), docked: t("docked"), returning: t("returning"), paused: t("paused"), error: t("trouble")}[state.state] || hass?.formatEntityState?.(state) || state.state;
    case "siren": return ["on", "off"].includes(state.state) ? t(state.state === "on" ? "sounding" : "silent") : t("unknown");
    case "timer": return {active: t("counting"), paused: t("paused"), idle: t("not_set")}[state.state] || state.state;
    case "person": return state.state === "home" ? t("at_home") : state.state === "not_home" ? t("out") : state.state === "unknown" ? t("unknown") : state.state;  // else the name of a zone
    case "calendar": return a.message || t(state.state === "on" ? "now_on" : "no_event");
    case "todo": return Number.isFinite(parseInt(state.state, 10)) ? parseInt(state.state, 10) > 0 ? t("tasks", parseInt(state.state, 10)) : t("all_done") : t("unknown");
    case "button": case "input_button": case "event": return state.state === "unknown" ? t("never") : hass?.formatEntityState?.(state) || state.state;
    case "select": case "input_select": case "number": case "input_number": return state.state === "unknown" ? t("unknown") : hass?.formatEntityState?.(state) || state.state;
    case "vacuum": return WORDS[state.state] ? t(state.state) : (hass?.formatEntityState?.(state) || state.state);
    case "weather": return hass?.formatEntityState?.(state) || state.state;
  }
  if (state.state === "on") return t("onNow");
  return WORDS[state.state] ? t(state.state) : (hass?.formatEntityState?.(state) || state.state);
}

// --- shared pieces ---------------------------------------------------------------------------
const more = (lang, id) => id.includes(".") ? `<button type="button" class="more" data-more aria-label="${esc(word("more", lang))}">${svg("ui_chevron_right", 18)}</button>` : "";
const ic = (name, cls = "ic") => `<span class="${cls}">${svg(name)}</span>`;
const head = (c, iconHtml) => `<div class="th">${iconHtml ?? ic(c.icon)}<div class="tt"><b class="nm">${esc(c.name)}</b><span class="st">${esc(c.status)}</span></div></div>`;
const foot = c => `<div class="ft"><b class="nm">${esc(c.name)}</b><span class="st">${esc(c.status)}</span></div>`;
function ring(fraction, size, stroke, cls = "") {
  const r = size / 2 - stroke, len = 2 * Math.PI * r * .75;
  const arc = extra => `<circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="${stroke}" stroke-linecap="round" transform="rotate(135 ${size / 2} ${size / 2})" ${extra}/>`;
  return `<svg class="ring ${cls}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${arc(`class="track" stroke-dasharray="${len} 999"`)}` +
    (fraction > 0 ? arc(`class="arc" stroke-dasharray="${clamp(fraction, 0, 1) * len} 999"`) : "") + "</svg>";
}
export function spark(points, w = 300, h = 80) {
  const values = points.filter(Number.isFinite);
  if (values.length < 2) return "";
  const lo = Math.min(...values), hi = Math.max(...values), span = hi - lo || 1;
  const xy = values.map((v, i) => [i * w / (values.length - 1), h - 4 - (h - 8) * (v - lo) / span]);
  const line = xy.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" ");
  const last = xy[xy.length - 1];
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,${h} ${line} ${w},${h}" class="fill"/>` +
    `<polyline points="${line}" class="line" vector-effect="non-scaling-stroke"/><circle cx="${last[0]}" cy="${last[1]}" r="3.5" class="dot"/></svg>`;
}
const hbar = (pct, text, field, label, c, extra = "") =>
  `<label class="hbar${field ? " live" : ""}"${extra}><span class="hf" style="width:${clamp(pct, 0, 100)}%"></span><span class="hl">${esc(text)}</span>` +
  (field ? `<input type="range" min="0" max="100" step="1" value="${clamp(pct, 0, 100)}" aria-label="${esc(label + " · " + c.name)}"${attr("data-act", field[0])}${attr("data-field", field[1])}${c.disabled ? " disabled" : ""}>` : "") + "</label>";

// --- kinds ------------------------------------------------------------------------------------
const K = {};
K.light = (c, size) => {
  const a = c.state.attributes, on = c.on, pct = pctOf(c.state), color = lightColor(a), lang = c.lang, rgbLight = isRgb(a);
  const t = k => word(k, lang);
  const dimmable = Number.isFinite(a.brightness) || a.supported_color_modes?.some(m => !["onoff", "unknown"].includes(m));
  const slider = dimmable ? ["light.turn_on", "brightness_pct"] : null;
  const bulb = px => `<span class="bulb${on ? " lit" : ""}" style="--c:${rgb(color)};--g:${rgb(color, .2 + pct / 200)};--b:${8 + pct / 4}px;width:${px}px;height:${px}px">${svg(c.icon, Math.round(px * .55))}</span>`;
  if (size === "m") return head(c, bulb(44)) + `<div class="ctl">${hbar(pct, pct + "%", slider, t("brightness"), c)}</div>`;
  const min = num(a.min_color_temp_kelvin, 2700), max = num(a.max_color_temp_kelvin, 6500);
  const presets = [["relax", 40, 2700], ["read", 80, 4000], ["focus", 100, 5500], ["night", 10, 2700]].slice(0, size === "xl" ? 4 : 3);
  const kelvin = Number.isFinite(a.color_temp_kelvin) ? a.color_temp_kelvin : null;
  const presetRow = `<div class="row chips">${presets.map(([key, b, k]) => {
    const data = isCt(a) ? {brightness_pct: b, color_temp_kelvin: clamp(k, min, max)} : {brightness_pct: b};
    const sel = on && Math.abs(pct - b) <= 3 && (!isCt(a) || (kelvin !== null && Math.abs(kelvin - clamp(k, min, max)) <= 150));
    return btn("mini" + (sel ? " sel" : ""), esc(t(key)), t(key) + " · " + c.name, "light.turn_on", data);
  }).join("")}</div>`;
  const swatches = n => `<div class="row sw">${[[255, 59, 48], [255, 122, 56], [255, 204, 0], [52, 199, 89], [0, 199, 190], [10, 132, 255], [94, 92, 230], [191, 90, 242], [255, 55, 145], [255, 236, 214], [255, 250, 240], [200, 225, 255]].slice(0, n)
    .map(x => btn("dot", "", hex(x) + " · " + c.name, "light.turn_on", {rgb_color: x}, ` style="background:${rgb(x)}"`)).join("")}</div>`;
  const ktrack = isCt(a) ? `<div class="lbl">${esc(t("colorTemp"))}</div><div class="ktrack"><i style="left:${kelvin === null ? 50 : (clamp(kelvin, min, max) - min) / (max - min || 1) * 100}%;background:${rgb(kelvinRgb(kelvin || 4000))}"></i></div>` +
    `<div class="row ends"><span>${esc(t("warm"))} ${min}\u00a0K</span><span>${esc(t("cool"))} ${max}\u00a0K</span></div>` : "";
  const vbar = `<label class="vbar"><span class="hf" style="height:${Math.max(on ? pct : 0, 12)}%;background:linear-gradient(${rgb(color, .7)},${rgb(color)})"></span>${svg("sys_brightness", 20)}` +
    (slider ? `<input type="range" min="0" max="100" value="${pct}" aria-label="${esc(t("brightness") + " · " + c.name)}" data-act="light.turn_on" data-field="brightness_pct" orient="vertical"${c.disabled ? " disabled" : ""}>` : "") + "</label>";
  const detail = `<div class="col"><b class="nm">${esc(c.name)}</b><div class="big">${on ? pct + "%" : esc(t("off"))}<small>${esc(rgbLight && rgbOf(a.rgb_color) && a.color_mode !== "color_temp" ? hex(rgbOf(a.rgb_color)) : kelvin ? kelvin + "\u00a0K" : "")}</small></div>` +
    (rgbLight && size === "l" ? `<div class="lbl">${esc(t("quickColor"))}</div>${swatches(6)}` : ktrack) + presetRow + "</div>";
  if (size === "l") return `<div class="split">${vbar}${detail}</div>`;
  const side = rgbLight ? `<div class="col"><div class="lbl">${esc(t("quickColor"))}</div>${swatches(12)}</div>` :
    `<div class="glow" style="background:radial-gradient(circle at 50% 45%,${rgb(color, on ? .9 : .15)} 0%,transparent ${30 + pct / 2}%)">${bulb(72)}</div>`;
  return `<div class="split">${vbar}${detail}${side}</div>`;
};
function entrance(c, size) {
  const t = k => word(k, c.lang), a = c.state.attributes, f = a.supported_features || 0, now = c.state.state, pos = a.current_position;
  const moving = ["opening", "closing"].includes(now), hint = t("holdOpen"), off = c.disabled ? " disabled" : "";
  const open = f & 1 && !moving && (now !== "open" || Number.isFinite(pos) && pos < 100), close = f & 2 && !moving && now !== "closed";
  const one = (key, act, name) => btn("mini", svg(name, 16) + `<span>${esc(t(key))}</span>`, t(key) + " · " + c.name, act);
  const others = [moving && f & 8 && one("stop", "cover.stop_cover", "ui_pause"), close && one("close", "cover.close_cover", c.icon.replace("_open", "_closed"))].filter(Boolean).join("");
  const row = others && `<div class="row btns">${others}</div>`, hold = `data-hold="cover.open_cover" aria-label="${esc(hint + " · " + c.name)}"${off}`;
  if (size === "m") return head(c, `<span class="ic${c.on ? " solid" : ""}">${svg(c.icon)}</span>`) + `<div class="ctl row">${row}${open ? `<button type="button" class="holdbar" ${hold}><span class="hf"></span><span class="hl">${esc(hint)}</span></button>` : ""}</div>`;
  const px = size === "xl" ? 196 : 160;
  return `<div class="split"><div class="holdbox">${open ? `<button type="button" class="holdring" ${hold} style="width:${px}px;height:${px}px">${ring(0, px, 8, "hold")}<span class="hc">${svg(c.icon, 44)}<b>${esc(c.status)}</b></span></button><small>${esc(hint)}</small>`
    : `<span class="ic${c.on ? " solid" : ""}">${svg(c.icon, 44)}</span>`}</div><div class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(c.status)}</span>${row}</div></div>`;
}
K.cover = (c, size) => {
  if (isEntrance("cover", c.state)) return entrance(c, size);
  const a = c.state.attributes, t = k => word(k, c.lang), f = a.supported_features || 0;
  const pos = Number.isFinite(a.current_position) ? a.current_position : c.on ? 100 : 0;
  const win = `<span class="win${["opening", "closing"].includes(c.state.state) ? " moving" : ""}" style="--p:${1 - .86 * pos / 100}"><i class="sky"></i><i class="pl"></i><i class="pr"></i><i class="rod"></i></span>`;
  const buttons = full => `<div class="row btns">${[["open", "cover.open_cover", 1, "dev_curtain_open"], ["stop", "cover.stop_cover", 8, "ui_pause"], ["close", "cover.close_cover", 2, "dev_curtain_closed"]]
    .filter(([, , bit]) => f & bit).map(([key, act, , i]) => btn("mini", svg(i, 16) + (full ? `<span>${esc(t(key))}</span>` : ""), t(key) + " · " + c.name, act)).join("")}</div>`;
  const quick = list => f & 4 ? `<div class="row chips">${list.map(v => btn("mini" + (Math.round(pos) === v ? " sel" : ""), v + "%", v + "% · " + c.name, "cover.set_cover_position", {position: v})).join("")}</div>` : "";
  if (size === "m") return `<div class="split">${win}<div class="col">${head(c, "")}<div class="grow"></div>${buttons(false)}</div></div>`;
  const bar = f & 4 ? hbar(pos, "", ["cover.set_cover_position", "position"], t("open"), c, ' style="--h:28px"') : "";
  return `<div class="split">${win}<div class="col"><b class="nm">${esc(c.name)}</b><div class="big">${Math.round(pos)}%<small>${esc(c.status)}</small></div>${bar}${buttons(true)}${quick(size === "xl" ? [0, 25, 50, 75, 100] : [0, 50, 100])}</div></div>`;
};
K.climate = (c, size) => {
  const a = c.state.attributes, t = k => word(k, c.lang);
  const min = a.min_temp ?? 16, max = a.max_temp ?? 30, temp = a.temperature;
  const step = a.target_temp_step || (a.temperature % 1 ? .5 : 1);
  const can = Number.isFinite(temp) && c.on && !c.disabled;
  const nudge = (sign, big) => btn("round" + (big ? " big" : ""), svg(sign > 0 ? "ui_add" : "ui_minus", 18), t(sign > 0 ? "warmer" : "cooler") + " · " + c.name,
    "climate.set_temperature", {temperature: Number(clamp((temp ?? min) + sign * step, min, max).toFixed(2))}, can ? "" : " disabled");
  const label = m => m === "cool" ? t("cool_mode") : WORDS[m] ? t(m) : m;
  const modeIcon = {cool: "ui_snow", heat: "ac_heat", dry: "ac_dry", fan_only: "dev_fan", auto: "ui_auto", heat_cool: "ui_auto", off: "sys_power"};
  const modes = n => `<div class="mgrid">${(a.hvac_modes || []).filter(m => m !== "off").slice(0, n).map(m =>
    btn("mini" + (c.state.state === m ? " sel" : ""), svg(modeIcon[m] || "ui_auto", 16) + `<em>${esc(label(m))}</em>`, label(m) + " · " + c.name, "climate.set_hvac_mode", {hvac_mode: m})).join("")}</div>`;
  if (size === "m") return head(c) + `<div class="ctl row between">${nudge(-1)}<b class="tv">${Number.isFinite(temp) ? temp + "°" : "–"}</b>${nudge(1)}</div>`;
  const room = [Number.isFinite(a.current_temperature) ? t("room") + " " + a.current_temperature + "°" : "",
    Number.isFinite(a.current_humidity) ? t("humidity") + " " + a.current_humidity + "%" : ""].filter(Boolean).join(" · ");
  const dial = `<div class="dial ${/^[a-z_]+$/.test(c.state.state) ? c.state.state : ""}">${ring(Number.isFinite(temp) ? (temp - min) / (max - min || 1) : 0, 168, 12)}<div class="dv"><small>${esc(c.on ? label(c.state.state) : t("off"))}</small><b class="tv">${Number.isFinite(temp) ? temp + "°" : "–"}</b></div></div>`;
  if (size === "l") return `<div class="split">${`<div class="dialbox">${dial}<div class="row between">${nudge(-1)}${nudge(1)}</div></div>`}<div class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(room)}</span>${modes(4)}</div></div>`;
  const fans = (a.fan_modes || []).slice(0, 4).map(m => btn("mini" + (a.fan_mode === m ? " sel" : ""), esc(attrText(c, "fan_mode", m)), attrText(c, "fan_mode", m) + " · " + c.name, "climate.set_fan_mode", {fan_mode: m})).join("");
  const swing = Array.isArray(a.swing_modes) && a.swing_modes.length ? `<div class="row between"><span>${svg("ui_swing", 16)} ${esc(t("swing"))}</span>${
    btn("toggle" + (a.swing_mode && a.swing_mode !== "off" ? " sel" : ""), "<i></i>", t("swing") + " · " + c.name, "climate.set_swing_mode",
      {swing_mode: a.swing_mode && a.swing_mode !== "off" ? "off" : (a.swing_modes.find(m => m !== "off") || a.swing_modes[0])}, ` role="switch" aria-checked="${!!a.swing_mode && a.swing_mode !== "off"}"`)}</div>` : "";
  return `<div class="split"><div class="dialbox">${dial}</div><div class="col narrow">${nudge(1, true)}${nudge(-1, true)}</div><div class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(room)}</span><div class="lbl">${esc(t("mode"))}</div>${modes(5)}` +
    (fans ? `<div class="lbl">${esc(t("fanSpeed"))}</div><div class="row chips">${fans}</div>` : "") + swing + "</div></div>";
};
// A fan is two drawings, one on the other: what stands still and the blades, which alone go round. The ceiling fan is seen from below. The same lines as on the panel (FanMark).
const path = d => `<path d="${d}"/>`;
const FANS = {
  stand: [["M19 9.5A7 7 0 0 1 5 9.5A7 7 0 0 1 19 9.5Z", "M13.4 9.5A1.4 1.4 0 0 1 10.6 9.5A1.4 1.4 0 0 1 13.4 9.5Z", "M12 16.5L12 20.5", "M7.5 20.8L16.5 20.8"],
    ["M12.39 8.05C10.66 6.76 10.66 4.07 12.68 3.88C14.76 3.82 14.84 6.64 13.47 8.65", "M13.06 10.56C15.04 9.71 17.37 11.06 16.53 12.89C15.54 14.73 13.06 13.39 12 11.2", "M10.55 9.89C10.3 12.03 7.97 13.38 6.8 11.72C5.7 9.95 8.1 8.47 10.53 8.65"]],
  ceiling: [["M14.6 12A2.6 2.6 0 0 1 9.4 12A2.6 2.6 0 0 1 14.6 12Z"],
    ["M14.4 11L19.6 9.9C21.2 9.6 22.4 10.7 22.4 12C22.4 13.3 21.2 14.4 19.6 14.1L14.4 13", "M13 14.4L14.1 19.6C14.4 21.2 13.3 22.4 12 22.4C10.7 22.4 9.6 21.2 9.9 19.6L11 14.4",
      "M9.6 13L4.4 14.1C2.8 14.4 1.6 13.3 1.6 12C1.6 10.7 2.8 9.6 4.4 9.9L9.6 11", "M11 9.6L9.9 4.4C9.6 2.8 10.7 1.6 12 1.6C13.3 1.6 14.4 2.8 14.1 4.4L13 9.6"]],
};
const fanMark = (ceiling, size) => FANS[ceiling ? "ceiling" : "stand"].map((lines, i) => stroked(["1.75", lines.map(path).join("")], size, i ? " blades" : "")).join("");
K.fan = (c, size) => {
  const a = c.state.attributes, t = k => word(k, c.lang), pct = c.on ? clamp(num(a.percentage, 100), 0, 100) : 0, ceiling = ceilingFan(a);
  const stepPct = a.percentage_step || 20, steps = clamp(Math.round(100 / stepPct), 1, 6), level = Math.round(pct / (100 / steps));
  const spin = px => `<span class="spin${c.on ? " on" : ""}${ceiling ? " ceiling" : ""}" style="--spd:${c.on ? (1.6 - level / steps * 1.25).toFixed(2) : 0}s">${fanMark(ceiling, px)}</span>`;
  const row = `<div class="row steps">${Array.from({length: steps}, (_, i) => i + 1).map(i => btn("mini" + (c.on && i <= level ? " sel" : ""), String(i), word("level", c.lang, i) + " · " + c.name,
    "fan.set_percentage", {percentage: Math.round(i * 100 / steps)})).join("")}</div>`;
  if (size === "s") return `<span class="ic">${spin(24)}</span>${more(c.lang, c.id)}${foot(c)}`;
  if (size === "m") return head(c, `<span class="ic">${spin(26)}</span>`) + `<div class="ctl">${row}</div>`;
  const dir = a.direction ? `<div class="row between"><span>${esc(t("reverse"))}</span>${btn("toggle" + (a.direction === "reverse" ? " sel" : ""), "<i></i>", t("reverse") + " · " + c.name, "fan.set_direction", {direction: a.direction === "reverse" ? "forward" : "reverse"}, ` role="switch" aria-checked="${a.direction === "reverse"}"`)}</div>` : "";
  const presets = size === "xl" && Array.isArray(a.preset_modes) ? `<div class="lbl">${esc(t("mode"))}</div><div class="row chips">${a.preset_modes.slice(0, 4).map(m => btn("mini" + (a.preset_mode === m ? " sel" : ""), esc(attrText(c, "preset_mode", m)), attrText(c, "preset_mode", m) + " · " + c.name, "fan.set_preset_mode", {preset_mode: m})).join("")}</div>` : "";
  return `<div class="split"><div class="dial">${ring(pct / 100, 168, 12)}<div class="dv">${spin(56)}</div></div><div class="col"><b class="nm">${esc(c.name)}</b><div class="big">${c.on ? level + `<small>/${steps}${size === "xl" ? " · " + pct + "%" : ""}</small>` : esc(t("off"))}</div><div class="lbl">${esc(t("speed"))}</div>${row}${presets}${dir}</div></div>`;
};
K.humidifier = (c, size) => {
  const a = c.state.attributes, t = k => word(k, c.lang), aim = a.humidity;
  // As the panel counts: whole percents, to the next multiple of at least 5, inside what HA accepts.
  const min = Math.ceil(num(a.min_humidity, 0)), max = Math.floor(num(a.max_humidity, 100)), step = Math.max(5, Math.round(num(a.target_humidity_step, 5)));
  const can = Number.isFinite(aim) && c.on && !c.disabled, value = Number.isFinite(aim) ? Math.round(aim) + "%" : "–";
  const nudge = (sign, big) => btn("round" + (big ? " big" : ""), svg(sign > 0 ? "ui_add" : "ui_minus", 18), t(sign > 0 ? "moister" : "drier") + " · " + c.name,
    "humidifier.set_humidity", {humidity: clamp((sign > 0 ? Math.floor(num(aim, min) / step) + 1 : Math.ceil(num(aim, min) / step) - 1) * step, min, max)}, can ? "" : " disabled");
  if (size === "m") return head(c) + `<div class="ctl row between">${nudge(-1)}<b class="tv">${value}</b>${nudge(1)}</div>`;
  const dial = `<div class="dial${c.on ? "" : " off"}">${ring(Number.isFinite(aim) ? (aim - min) / (max - min || 1) : 0, 168, 12)}<div class="dv"><small>${esc(c.on ? moistureText(c.state, c.lang, c.hass) : t("off"))}</small><b class="tv">${value}</b></div></div>`;
  const room = Number.isFinite(a.current_humidity) ? t("humidity") + " " + Math.round(a.current_humidity) + "%" : "";
  const names = Array.isArray(a.available_modes) ? a.available_modes.slice(0, size === "xl" ? 5 : 4) : [];
  const modes = names.length ? `<div class="lbl">${esc(t("mode"))}</div><div class="row chips">${names.map(m => btn("mini" + (a.mode === m ? " sel" : ""), esc(attrText(c, "mode", m)), attrText(c, "mode", m) + " · " + c.name, "humidifier.set_mode", {mode: m})).join("")}</div>` : "";
  return `<div class="split"><div class="dialbox">${dial}${size === "l" ? `<div class="row between">${nudge(-1)}${nudge(1)}</div>` : ""}</div>` +
    (size === "xl" ? `<div class="col narrow">${nudge(1, true)}${nudge(-1, true)}</div>` : "") + `<div class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(room)}</span>${modes}</div></div>`;
};
K.media_player = (c, size) => {
  const a = c.state.attributes, t = k => word(k, c.lang), f = a.supported_features || 0, playing = c.state.state === "playing";
  const pic = typeof a.entity_picture === "string" && /^\/(?!\/)/.test(a.entity_picture) ? a.entity_picture : "";
  const art = px => `<span class="art${playing ? " play" : ""}" style="width:${px}px;height:${px}px">${pic ? `<img src="${esc(pic)}" alt="" loading="lazy">` : svg("dev_tv_on", Math.round(px * .42))}<span class="eq"><i></i><i></i><i></i><i></i></span></span>`;
  const meta = big => `<div class="meta"><small>${esc([a.app_name || a.source, c.name].filter(Boolean).join(" · ").toUpperCase())}</small><b class="ell${big ? " big2" : ""}">${esc(a.media_title || c.status)}</b><span class="ell st">${esc(a.media_artist || a.media_album_name || "")}</span></div>`;
  const ctr = big => `<div class="row center">${f & 16 ? btn("round", svg("media_prev", 16), t("prev") + " · " + c.name, "media_player.media_previous_track") : ""}` +
    btn("round pp" + (big ? " big" : ""), svg(playing ? "ui_pause" : "media_play", big ? 22 : 16), t(playing ? "pause" : "play") + " · " + c.name, "media_player.media_play_pause", undefined, f & (playing ? 1 : 16384) ? "" : " disabled") +
    (f & 32 ? btn("round", svg("media_next", 16), t("next") + " · " + c.name, "media_player.media_next_track") : "") + "</div>";
  const vol = f & 4 && Number.isFinite(a.volume_level) ? hbar(Math.round(a.volume_level * 100), t("volume") + " " + Math.round(a.volume_level * 100) + "%", ["media_player.volume_set", "volume_level"], t("volume"), c) : "";
  const dur = a.media_duration, posNow = Number.isFinite(a.media_position) ? a.media_position + (playing && a.media_position_updated_at ? (Date.now() - Date.parse(a.media_position_updated_at)) / 1000 : 0) : null;
  const prog = Number.isFinite(dur) && dur > 0 && posNow !== null ? `<div class="prog"><i style="width:${clamp(posNow / dur * 100, 0, 100)}%"></i></div>` : "";
  if (size === "s") return `<span class="ic grad">${svg("dev_tv_on", 22)}</span>${more(c.lang, c.id)}${foot(c)}`;
  if (size === "m") return `<div class="split">${art(88)}<div class="col">${meta(false)}<div class="grow"></div>${ctr(false)}</div></div>`;
  const sources = size === "xl" && f & 2048 && Array.isArray(a.source_list) ? `<div class="row chips">${a.source_list.slice(0, 3).map(s => btn("mini" + (a.source === s ? " sel" : ""), esc(s), t("source") + " " + s + " · " + c.name, "media_player.select_source", {source: s})).join("")}</div>` : "";
  return `<div class="split">${art(size === "xl" ? 212 : 120)}<div class="col">${meta(size === "xl")}${prog}<div class="grow"></div>${ctr(true)}${vol}${sources}</div></div>`;
};
K.lock = (c, size) => {
  const t = k => word(k, c.lang), locked = c.state.state === "locked", a = c.state.attributes;
  const act = locked ? "lock.unlock" : "lock.lock", hint = t(locked ? "holdUnlock" : "holdLock");
  // HA locks that need a code go through the more-info dialog instead of hold-to-unlock.
  const hold = a.code_format ? ` data-more` : ` data-hold="${act}"`;
  const facts = [c.battery != null ? t("battery") + " " + c.battery + "%" : "", c.changed ? word("changed", c.lang, c.changed) : ""].filter(Boolean).join(" · ");
  if (size === "m") return head(c, `<span class="ic solid">${svg(c.icon)}</span>`) + `<div class="ctl"><button type="button" class="holdbar"${hold} aria-label="${esc(hint + " · " + c.name)}"${c.disabled ? " disabled" : ""}><span class="hf"></span><span class="hl">${svg(locked ? "dev_lock_unlocked" : "dev_lock_locked", 16)} ${esc(hint)}</span></button></div>`;
  const px = size === "xl" ? 196 : 160;
  return `<div class="split"><div class="holdbox"><button type="button" class="holdring"${hold} aria-label="${esc(hint + " · " + c.name)}" style="width:${px}px;height:${px}px"${c.disabled ? " disabled" : ""}>${ring(0, px, 8, "hold")}<span class="hc">${svg(c.icon, 44)}<b>${esc(c.status)}</b></span></button><small>${esc(hint)}</small></div>` +
    `<div class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(facts)}</span></div></div>`;
};
K.switch = (c, size) => {
  const w = c.power, e = c.energy, t = k => word(k, c.lang);
  const pbtn = px => btn("pbtn" + (c.on ? " on" : ""), svg("sys_power", Math.round(px * .45)), (c.on ? word("off", c.lang) : word("on", c.lang)) + " · " + c.name,
    "switch.toggle", undefined, ` style="width:${px}px;height:${px}px"${c.disabled ? " disabled" : ""}`);
  const watts = `<div class="big">${w != null ? fmt(w, 0) : esc(c.status)}<small>${w != null ? " W" : ""}${size === "m" && e != null ? " · " + fmt(e, 2) + " kWh" : ""}</small></div>`;
  if (size === "m") return `<div class="split mid">${pbtn(56)}<div class="col"><b class="nm">${esc(c.name)}</b>${watts}</div></div>`;
  const days = c.week || [], hi = Math.max(...days, .001);
  const bars = days.length ? `<div class="lbl">${esc(t("week"))}</div><div class="bars">${days.map((v, i) => `<i style="height:${Math.max(4, v / hi * 100)}%"${i === days.length - 1 ? ' class="now"' : ""} title="${fmt(v, 2)} kWh"></i>`).join("")}</div>` : "";
  return `<div class="split mid">${pbtn(size === "xl" ? 150 : 110)}<div class="col"><b class="nm">${esc(c.name)}</b><div class="lbl">${esc(t("power"))}</div>${watts}` +
    (size === "xl" && e != null ? `<div class="lbl">${esc(t("today"))}</div><div class="big">${fmt(e, 2)}<small> kWh</small></div>` : "") + bars + "</div></div>";
};
K.sensor = (c, size) => {
  const a = c.state.attributes, t = k => word(k, c.lang), num = Number.parseFloat(c.state.state), unit = a.unit_of_measurement || "";
  const value = Number.isFinite(num) ? fmt(num, a.device_class === "temperature" ? 1 : 1) : esc(c.status);
  const h = c.history;
  const stats = h?.length ? `<div class="row stats"><span class="lo">● ${esc(t("low"))} ${fmt(Math.min(...h))}${esc(unit)}</span><span class="hi">● ${esc(t("high"))} ${fmt(Math.max(...h))}${esc(unit)}</span><span class="av">● ${esc(t("avg"))} ${fmt(h.reduce((s, v) => s + v, 0) / h.length)}${esc(unit)}</span></div>` : "";
  if (size === "s") return `${ic(c.icon)}<b class="big corner">${value}<small>${esc(unit)}</small></b>${more(c.lang, c.id)}<div class="ft"><b class="nm">${esc(c.name)}</b></div>`;
  if (size === "m") return `<div class="split"><div class="col"><b class="nm">${esc(c.name)}</b><div class="big">${value}<small>${esc(unit)}</small></div><span class="st">${esc(t("hours24"))}</span></div><div class="col chart">${h ? spark(h, 150, 76) : ""}</div></div>`;
  return `<div class="stack"><div class="row between"><div><b class="nm">${esc(c.name)}</b><div class="big">${value}<small>${esc(unit)}</small></div></div>${svg(c.icon, 26)}</div><div class="chart">${h ? spark(h, size === "xl" ? 470 : 310, size === "xl" ? 150 : 100) : ""}</div>${stats}</div>`;
};
K.binary_sensor = (c) => `${ic(c.icon)}${more(c.lang, c.id)}${foot(c)}`;
K.scene = (c, size) => {
  const n = Array.isArray(c.state.attributes.entity_id) ? word("devices", c.lang, c.state.attributes.entity_id.length) : word("run", c.lang);
  const run = (cls, inner) => btn(cls, inner, word("activate", c.lang) + " · " + c.name, "scene.turn_on", undefined, c.disabled ? " disabled" : "");
  if (size === "s") return run("fill", `${ic(c.icon, "ic soft")}<span class="ft"><b class="nm">${esc(c.name)}</b><span class="st">${esc(word("run", c.lang))}</span></span>`);
  return run("fill", `<span class="scic">${svg(c.icon, size === "m" ? 30 : 44)}</span><span class="col"><b class="nm">${esc(c.name)}</b><span class="st">${esc(n)}</span></span>`);
};
K.vacuum = (c, size) => {
  const a = c.state.attributes, f = a.supported_features || 0, t = k => word(k, c.lang);
  const ctl = `<div class="row btns">${[["start", "vacuum.start", 8192], ["dock", "vacuum.return_to_base", 16], ["stop", "vacuum.stop", 8]].filter(([, , b]) => f & b)
    .map(([k, act]) => btn("mini", esc(t(k)), t(k) + " · " + c.name, act)).join("")}</div>`;
  if (size === "s") return `${ic(c.icon)}${more(c.lang, c.id)}${foot(c)}`;
  return head(c) + `<div class="ctl">${ctl}</div>`;
};
K.camera = (c) => `<div class="preview" data-camera></div><div class="ft over"><b class="nm">${esc(c.name)}</b></div>` +
  `<div class="row corner">${btn("round", svg("ui_refresh", 16), word("refresh", c.lang) + " · " + c.name, undefined, undefined, " data-refresh hidden")}` +
  `${btn("round", svg("sys_display", 16), word("expand", c.lang) + " · " + c.name, undefined, undefined, " data-expand")}</div>`;
// The 4×2 clock's indoor line (TileCard: home_indoor · dev_room_climate): mean of the temperature and humidity sensors given.
export function indoorLine(states, lang) {
  const mean = cls => {
    const values = states.filter(s => s?.entity_id?.startsWith("sensor.") && s.attributes?.device_class === cls)
      .map(s => parseFloat(s.state)).filter(Number.isFinite);
    return values.length ? values.reduce((a, b) => a + b) / values.length : NaN;
  };
  const t = mean("temperature"), h = mean("humidity");
  if (!Number.isFinite(t) && !Number.isFinite(h)) return "";
  const temp = Number.isFinite(t) ? (lang ? t.toFixed(1) : t.toFixed(1).replace(".", ",")) + "°" : "—";
  const hum = Number.isFinite(h) ? Math.round(h) + "%" : "—";
  return lang ? `Indoors · Room ${temp} · ${hum}` : `Trong nhà · Phòng ${temp} · ${hum}`;
}
K.clock = (c, size) => {
  const now = c.now || new Date(), lang = c.lang;
  const hm = now.toLocaleTimeString(lang ? "en-GB" : "vi-VN", {hour: "2-digit", minute: "2-digit", hour12: false, timeZone: c.timeZone});
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {timeZone: c.timeZone, year: "numeric", month: "numeric", day: "numeric", weekday: "short"})
    .formatToParts(now).map(p => [p.type, p.value]));
  const d = +parts.day, m = +parts.month, y = +parts.year, wd = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(parts.weekday);
  const date = lang ? `${WORDS.weekdays[1][wd]}, ${d}/${m}` : `${WORDS.weekdays[0][wd]}, ${d} tháng ${m}`;
  const l = lunar(d, m, y), lun = word("lunar", lang, l.day, l.month, lunarYearName(l.year));
  const px = {s: 42, m: 56, l: 88, xl: 120}[size];  // TileCard.java clock sizes (sp)
  const face = `<b class="clk" style="--clk:${px}px">${hm}</b><div class="cd">${esc(size === "s" ? `${d}/${m}` : date)}${size === "s" ? "" : `<br><span>${esc(lun)}</span>`}</div>`;
  // BUG-1207-147: the 4×2 clock has the weather in a right column, like the panel's TileCard.
  const id = c.hass && Object.keys(c.hass.states || {}).sort().find(key => key.startsWith("weather."));
  const wx = id && c.hass.states[id];
  if (size === "xl" && wx) {
    const t = wx.attributes.temperature;
    return `<div class="clock xl wide"><div class="cmain">${face}</div><div class="cside"><div class="row wx">${svg(weatherIcon(wx.state), 48)}` +
      `<b class="big">${Number.isFinite(t) ? Math.round(t) + "°" : "–"}</b></div>${c.indoor ? `<span class="st indoor">${esc(c.indoor)}</span>` : ""}</div></div>`;
  }
  return `<div class="clock ${size}">${face}` + (size === "l" || size === "xl" ? (c.weatherLine || "") : "") + "</div>";
};
K.weather = (c, size) => {
  const a = c.state.attributes, temp = Number.isFinite(a.temperature) ? Math.round(a.temperature) + "°" : "–";
  const hours = (c.hourly || []).slice(0, size === "xl" ? 6 : 4).map(h => `<div class="hr1"><small>${esc(new Date(h.datetime).toLocaleTimeString(c.lang ? "en-GB" : "vi-VN", {hour: "2-digit", minute: "2-digit", timeZone: c.timeZone}))}</small>${svg(weatherIcon(h.condition), 20)}<b>${Math.round(h.temperature)}°</b></div>`).join("");
  const days = (c.daily || []).slice(1, 4).map(d => `<div class="row between day"><span>${esc(WORDS.weekdays[c.lang][new Date(d.datetime).getDay()])}</span>${svg(weatherIcon(d.condition), 18)}<span>${Number.isFinite(d.templow) ? Math.round(d.templow) + "° / " : ""}${Math.round(d.temperature)}°</span></div>`).join("");
  const top = px => `<div class="row wx">${svg(weatherIcon(c.state.state), px)}<b class="big">${temp}</b></div>`;
  if (size === "s") return `${top(34)}<div class="ft"><b class="nm">${esc(c.status)}</b><span class="st">${esc(c.name)}</span></div>`;
  if (size === "m") return `<div class="split"><div class="col">${top(34)}<span class="st">${esc(c.status)}</span></div><div class="col"><div class="row between hours">${hours}</div></div></div>`;
  return `<div class="stack"><div class="row between">${top(44)}<span class="st right">${esc(c.status)}<br>${esc(c.name)}</span></div><div class="row between hours">${hours}</div>${days}</div>`;
};

// The panel draws the figures; here the tile names its form and style. No "more info": the id is not an entity.
K.energy = c => ic(c.icon, "ic soft") + foot(c);
K.house = K.call = K.energy;

// ctx: {id, state, lang, hass, size, name, …extra}; returns {html, kind, size, on, offline}
export function renderTile(ctx) {
  const kind = kindOf(ctx.id), size = bucket(ctx.w, ctx.h);
  const widget = widgetNames(ctx.id, ctx.lang);
  const state = ctx.state, gone = offline(kind, state), on = isOn(kind, state);
  const c = {...ctx, kind, size, on, disabled: gone || ctx.editing,
    name: ctx.name || state?.attributes?.friendly_name || widget?.form || (["weather", "house", "call"].includes(kind) ? word(kind, ctx.lang) : ctx.id),
    status: widget ? [widget.style, widget.variant].filter(Boolean).join(" · ") : kind === "clock" ? "" : kind === "house" || kind === "call" ? word(`${kind}_d`, ctx.lang) : statusText(kind, state, ctx.lang, ctx.hass), icon: iconFor(kind, state, ctx.id)};
  const draw = K[kind];
  let html;
  // No state: the entity was deleted, or HA has no weather entity. The renderers below all read it.
  if (!draw || (!state && !["clock", "energy", "house", "call"].includes(kind)) || (size === "s" && !["fan", "media_player", "sensor", "clock", "weather", "scene", "binary_sensor", "camera", "energy", "house", "call"].includes(kind))) {
    html = ic(c.icon) + more(c.lang, c.id) + foot(c);
  } else html = draw(c, size);
  if (gone) html += `<span class="badge">${esc(word("unavailable", ctx.lang))}</span>`;
  return {html, kind, size, on, offline: gone, accent: ACCENT[kind] || "amber", name: c.name, status: c.status};
}
// Tile tap: toggling service for kinds where the whole tile is a switch.
export function tapAction(kind, state) {
  if (!state || state.state === "unavailable") return null;
  if (kind === "light" || kind === "fan" || kind === "humidifier" || kind === "switch" || kind === "media_player") return [kind, "toggle"];
  if (kind === "climate") return ["climate", state.state === "off" ? "turn_on" : "turn_off"];
  if (kind === "cover") return isEntrance(kind, state) ? null : ["cover", "toggle"];
  return null;
}
