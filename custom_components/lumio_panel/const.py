# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
"""Constants shared by the Lumio Panel integration."""

DOMAIN = "lumio_panel"
# PLAN-047: authorship shown on the device page, System health and diagnostics.
AUTHOR = "Felix Nguyễn (Nguyễn Tiến Thành)"
AUTHOR_URL = "https://felixnguyen.tech/gioi-thieu/"
MANUFACTURER = "Lumio · Felix Nguyễn"
LICENSE = "Apache-2.0"
COPYRIGHT = "© 2026 Felix Nguyễn (Nguyễn Tiến Thành)"
DEFAULT_PORT = 8766
# A page that is in no menu: opening it adds the Lumio dashboard (lumio-add.js).
ADD_DASHBOARD = "lumio-add"
ADD_DASHBOARD_URL = f"/{ADD_DASHBOARD}"
# One panel's own page, /lumio-screen/<Link id>: "Visit" on its device page.
SCREEN_PAGE = "lumio-screen"
# Selects of the layout that the panel keeps but draws nothing by (app 1.2.0): what
# opens first and how full a page is follow the pages themselves. Off by default.
UNUSED_LAYOUT = {"layout_density": "density", "default_page": "default_page"}
STATIC_URL = "/lumio_panel_static"  # the files under frontend/
# The pictures of the panel in the texts of the flows, by language: {help}talk-vi.webp.
HELP = {"help": f"{STATIC_URL}/help/"}
API_KEY_URL = "https://aistudio.google.com/apikey"
# Served by frontend_setup; each picture has one file per language (-en, -vi).
PICTURES_URL = "/lumio_panel_static/pictures"
API_VERSION = 1
PING_INTERVAL = 15
PONG_TIMEOUT = 10
BACKOFF = (1, 2, 5, 10, 15)
COMMAND_TIMEOUT = 10
INSTALL_TIMEOUT = 600
# About 700 MB at 0.6 MB/s Wi-Fi (20 min), hash + signature (5), recovery backs up and
# writes at about 4 min a try, 3 tries (15), first boot rebuilds its app cache (20).
ROM_INSTALL_TIMEOUT = 3600
# Core reports "checking" at once; the panel passes changes on every second.
START_TIMEOUT = 60
# Core is at work: it takes another channel only once it is done (C-022a).
UPDATE_ACTIVE = frozenset({"checking", "downloading", "verifying", "installing"})

EVENT_UPDATE_INSTALLED = "lumio_panel_update_installed"
EVENT_UPDATE_ROLLED_BACK = "lumio_panel_update_rolled_back"
EVENT_PIN_FAILED = "lumio_panel_pin_failed"
EVENT_MEDIA_ENDED = "lumio_panel_media_ended"
# PLAN-035 (cap panel_events_v2); bus data also carries the Link device_id.
EVENT_CARD_TAPPED = "lumio_panel_card_tapped"
EVENT_SCENE_ACTIVATED = "lumio_panel_scene_activated"
EVENT_UNLOCK_HELD = "lumio_panel_unlock_held"
EVENT_PAGE_CHANGED = "lumio_panel_page_changed"

APP_ID = "vn.lumio.panel"
CORE_ID = "vn.lumio.updater"
# versionCode of the released Cores; add each new one once it is signed,
# as a wrong code can hide updates. A panel reports only the name of
# its Core, while a manifest asks for a code (min_updater).
CORE_CODES = {
    "0.1.0": 26112001,
    "0.2.0": 26120301,
    "0.2.1": 26120501,
    "0.5.2": 26120502,
    "0.5.3": 26121101,
    "0.5.4": 26121201,
    "0.5.5": 26121202,
    "0.5.6": 26122201,
    "0.6.0": 26122601,
    "1.0.0": 26122701,
    "1.1.0": 26123113,
    "1.1.1": 27010101,
    "1.2.0": 27010105,
    "1.2.1": 27010110,
    "1.2.2": 27010302,
}
# PLAN-074 B4: one ROM channel per board (rom-<board> from the panel's "board"
# state). The bare "rom" channel is never published: an old Core asking for it
# gets the same 404 as "nothing published yet".
# PLAN-085 G3-C: rom-e1 (P1 Ver 1) and rom-h1 (P1 Ver 2) for Sunmi P1 (4G).
ROM_CHANNELS = ("rom-j2", "rom-j3", "rom-e1", "rom-h1")
# PLAN-085 G3-C: a ROM channel with a tag rule reads only releases whose tag
# matches (test builds included) and takes the highest version, never a V1s
# release. The other ROM channels keep plain releases and skip those tags.
# A new board is one line here; group 1 is the dotted version.
# rom-e1 has manifests of 0.5.4 and 0.5.5 on GitHub, whose packages no recovery
# can install: updates work from ROM 1.0.0 on.
ROM_RELEASE_TAGS = {
    "rom-e1": r"v([1-9]\d*(?:\.\d+)*)-p1-e1",
    "rom-h1": r"v(\d+(?:\.\d+)*)-p1-h1",
}
FIRMWARE_CHANNELS = ("stable", "beta", *ROM_CHANNELS, "voice")
# The one gate of a ROM update is publishing its manifest-rom-<board>.json on
# GitHub: Core asks there by itself too. Until then a ROM channel has nothing, which
# is no fault (PLAN-088 section 9.6).
# Repair of a ROM channel whose next release does not fit on the disk of HA.
ROM_SPACE_ISSUE = "rom_no_space_{}"
# Repair of a ROM the panel took back; its data names that ROM (coordinator.py).
ROLLBACK_ISSUE = "rom_rolled_back_{}"
# Repair of a panel that keeps another app channel than its entry (C-022a).
CHANNEL_ISSUE = "update_channel_mismatch_{}"
# Entry data: the ROM versions this panel was told about, once each (C-022c).
ROMS_TOLD = "roms_told"
# Entry data (H-357), by state key: the settings the panel showed last that a new
# flash would lose, and those of a replaced panel until the new one has them.
PICTURES_SEEN = "pictures_seen"
PICTURES_WAITING = "pictures_waiting"
ROM_NOTICE = {
    "vi": (
        "Có bản ROM mới",
        "ROM {version} đã sẵn sàng. Khi tiện, mở Cài đặt › Cập nhật trên màn Lumio để "
        "cài. Màn vẫn dùng bình thường.",
    ),
    "en": (
        "New ROM available",
        "ROM {version} is ready. When it suits you, open Settings › Updates on the "
        "panel to install it. The panel keeps working as usual.",
    ),
}
CONF_TOKEN = "token"
CONF_FINGERPRINT = "fingerprint"
CONF_CHANNEL = "channel"
CONF_GITHUB_TOKEN = "github_token"
PRIVATE_REPO = "Felix-Nguyen05/lumio-panel"
MIRROR_REPO = "Felix-Nguyen05/lumio-releases"
# Themes and icon sets; firmware stays in the mirror.
THEMES_REPO = "Felix-Nguyen05/lumio-themes"
FIRMWARE_DIR = "lumio_panel/firmware"
PACKS_DIR = "lumio_panel/packs"

# Shown once, after the very first pairing: Lumio creates no dashboard itself.
DASHBOARD_HINT = {
    "vi": (
        "Thêm trang Lumio",
        f"Màn Lumio đã ghép xong. Bấm [Thêm trang Lumio vào thanh bên]"
        f"({ADD_DASHBOARD_URL}) để quản lý màn và các phòng ở đó.",
    ),
    "en": (
        "Add the Lumio page",
        f"Your panel is paired. Click [Add the Lumio page to the sidebar]"
        f"({ADD_DASHBOARD_URL}) to manage panels and rooms there.",
    ),
}

# H-359: said once the panel has restored a settings backup (D-043 D).
RESTORED_TITLE = {
    "vi": "Đã khôi phục cấu hình màn Lumio",
    "en": "Panel settings restored",
}
RESTORED = {
    "vi": "{name} đã khôi phục bản sao lưu.",
    "en": "{name} restored the backup.",
}
RESTORED_FROM = {
    "vi": "{name} đã khôi phục bản sao lưu lúc {time:%H:%M} ngày {time:%d/%m/%Y}.",
    "en": "{name} restored the backup from {time.day} {time:%b %Y, %H:%M}.",
}
# C-060: in entry data, the copy a new panel gets once it can take it.
RESTORE_WAITING = "restore_waiting"
RESTORE_LOST = {
    "vi": "{name} đã nhận lại cài đặt và cách sắp xếp thẻ. Còn {count} thiết bị chưa"
    " tìm thấy trong Home Assistant này. Để chọn lại: bảng điều khiển Lumio, trang Màn"
    " Lumio, mục Sao lưu.",
    "en": "{name} has its settings and its cards back. {count} devices were not found"
    " in this Home Assistant. To choose them again: Lumio dashboard, Lumio panels page,"
    " Backup.",
}
RESTORE_FAILED = {
    "vi": "{name} chưa nhận được bản sao lưu. Hãy mở bảng điều khiển Lumio, trang Màn"
    " Lumio, mục Sao lưu, rồi bấm Khôi phục.",
    "en": "{name} did not take the backup. Open the Lumio dashboard, the Lumio panels"
    " page, Backup, and choose Restore.",
}

# C-011, C-064: usage counts and feedback go to the Lumio server, which holds the
# only write key of the private repository; this address is all that is known here.
# Changing what is counted or who reads it takes a new policy version: panels ask again.
CAP_ANALYTICS = "analytics_v1"
POLICY_VERSION = 2
RELAY_URL = "https://lumio.felixnguyen.tech"
FEEDBACK_DIR = "lumio_panel/feedback"
# Packaged prompt (Q6): shown once per integration version, 3 days after it lands.
FEEDBACK_PROMPTS = {
    "vi": (
        "Lumio {version}: bạn thấy bản mới thế nào?",
        "Lumio vừa cập nhật lên {version}. Nếu có gì chưa ổn hoặc muốn góp ý, "
        "mở mục Phản hồi trên dashboard Lumio (hoặc dùng hành động "
        "`lumio_panel.send_feedback`) và viết vài dòng. Phản hồi chỉ gửi khi bạn "
        "bấm Gửi; đừng ghi thông tin cá nhân.",
    ),
    "en": (
        "Lumio {version}: how is the new version?",
        "Lumio was updated to {version}. If something feels off or you have an "
        "idea, open Feedback on the Lumio dashboard (or use the action "
        "`lumio_panel.send_feedback`) and write a few lines. Feedback is sent only "
        "when you press Send; please leave out personal details.",
    ),
}
