# Hợp đồng tự động hóa `lumio_panel` (PLAN-035)

Nguồn: HA-Automation. HA-Core chép/trỏ vào `ha/docs/CONTRACTS.md`. Mọi thứ mới đều bật theo **cap** trong `hello.caps`; panel cũ không có cap thì HA không gửi/không chờ.

## 1. Cap mới (panel → HA trong `hello.caps`)

| Cap | Nghĩa |
|---|---|
| `notify_v2` | Lệnh `notify` nhận thêm `priority`, `tag` |
| `panel_events_v2` | Panel phát 4 sự kiện ở §3 |
| `show_page` | Lệnh `show_page` |
| `backup_now`, `restore_backup` | Hai lệnh sao lưu/khôi phục (cap = tên lệnh như các lệnh khác) |

## 2. Lệnh HA → panel

| Lệnh | Args | Kết quả OK | Lỗi |
|---|---|---|---|
| `notify` (cap `notify_v2`) | `message` str 1–500 (bắt buộc), `title` str 1–80, `priority` `"normal"\|"critical"\|"silent"` (mặc định normal; `silent` = không banner, chỉ vào danh sách, PLAN-050 B15), `tag` str 1–64 `[a-z0-9_.-]` | `{}` | `invalid_args` |
| `show_page` | `page` str 1–64: `"home"`, `"scenes"` hoặc `area_id` HA (bảng phòng, xem `rail` trong layout v2). `"rooms"` đã bỏ | `{}` | `invalid_args` (trang không có, kể cả `rooms`) |
| `backup_now` | `{}` | `{"saved_at": <epoch giây, int>}` | `busy`, `backup_failed` |
| `restore_backup` | `{}` | `{"restored": <số khoá đã áp, int>}` | `backup_missing` (HA trả 404), `busy`, `backup_failed` |

Ví dụ:
```json
{"type":"command","id":7,"cmd":"notify","args":{"message":"Cửa trước mở 5 phút","title":"Cửa","priority":"critical","tag":"door.front"}}
{"type":"command","id":8,"cmd":"show_page","args":{"page":"scenes"}}
{"type":"command","id":9,"cmd":"backup_now","args":{}}
```

Hành vi `notify` trên panel: cùng `tag` thì thay thông báo cũ (không chồng); `critical` → banner đỏ, không tự ẩn, **luôn kêu** kể cả giờ đêm; `normal` → banner 6 s, im trong `NightHours`. Hàng đợi ≤ 3, trùng nội dung thì gộp (PLAN-033 U10).

## 3. Sự kiện panel → HA (cap `panel_events_v2`)

Có người / màn chờ **không** cần sự kiện mới: HA dùng state sẵn có `motion` (binary_sensor motion) và `screen == "screensaver"` (sensor screen).

Khung: `{"type":"event","event":"<tên>","data":{...}}`. HA bắn bus event kèm `device_id` (id thiết bị trong device registry). Kiểu sai → bỏ sự kiện, log debug, **không** ngắt kết nối.

| Sự kiện Link | `data` | Bus event HA | Panel phát khi |
|---|---|---|---|
| `card_tapped` | `entity_id` str, `page` str | `lumio_panel_card_tapped` | Chạm thẻ thiết bị (không phát khi đang sửa bố cục) |
| `scene_activated` | `entity_id` `scene.*`\|`script.*` | `lumio_panel_scene_activated` | Chạm ô ngữ cảnh (trang Ngữ cảnh hoặc khối scenes ở trang chủ) |
| `unlock_held` | `entity_id` `lock.*` | `lumio_panel_unlock_held` | Giữ 1 s để mở khoá thành công (sau khi đã gửi `lock.unlock`) |
| `page_changed` | `page` str: `home`, `scenes` hoặc `area_id` | `lumio_panel_page_changed` | Pager dừng ở trang mới |

Ví dụ: `{"type":"event","event":"card_tapped","data":{"entity_id":"light.phong_khach","page":"home"}}`

## 4. Khoá state

Không thêm khoá mới. Dùng `motion` (bool) và `screen` (`on|off|screensaver`) đã có.

## 5. HA: dịch vụ và device automation (HA-Automation)

- Dịch vụ `lumio_panel.send_notification` (`device_id`, `message`, `title?`, `priority?`, `tag?`), `lumio_panel.backup_config` (`device_id`, trả `saved_at`), `lumio_panel.restore_config` (`device_id`, `previous?` bool: khôi phục bản ngay trước bản mới nhất, hai bản đổi chỗ). Cả ba là admin service trừ `send_notification` (cần quyền control entity của panel như `speak`).
- Device trigger `type`: `card_tapped`, `scene_activated`, `presence_detected`, `presence_cleared`, `screensaver_started`, `screensaver_stopped` (theo state, mọi panel), `unlock_held`, `page_changed`, `pin_failed`, `overheat`, `update_installed`, `update_rolled_back`. Lọc tuỳ chọn `entity_id` (card/scene/unlock), `page` (page_changed).
- Device action `type`: `notify`, `notify_critical`, `wake`, `screen_off`, `show_page`, `speak`.
- Device condition `type`: `is_presence`, `is_screensaver`, `is_kiosk_locked`, `is_overheated` (theo `motion`, `screen`, `kiosk_locked`, `overheated` sẵn có).
- Ngữ cảnh: entity `scene.*`/`script.*` gắn nhãn HA tên `lumio` (không phân biệt hoa thường) là danh sách hiện trên panel; không entity nào gắn nhãn → panel hiện như cũ.
