# Giao thức Lumio Link v1

Panel là WebSocket server. Home Assistant là client. Panel quảng bá trường TXT `tls` cùng các trường phát hiện bên dưới. Hai phía dùng `tls=1` cho WSS và `tls=0` cho WS dự phòng trong LAN. Các khung ghép nối và xác thực trong phần WSS chỉ áp dụng cho `tls=1`.

[Phụ lục điều khiển và ghép nối](protocol-control.md) bổ sung capability, lệnh, sự kiện và các quy tắc ghép nối của PLAN-019.

## WSS và các thông điệp ứng dụng

- **Phát hiện:** mDNS `_lumio-panel._tcp.local.`, cổng mặc định `8766`. TXT: `id` (device_id ổn định, `[a-z0-9]{8,32}`), `name`, `model` (`Lumio Panel`), `ver` (app), `api=1`, `paired=0|1`.
- **Vận chuyển:** `wss://<host>:<port>/link`, TLS cert tự ký của panel; JSON UTF-8 mỗi khung văn bản, ≤ 64 KiB/khung. HA không kiểm CA; lấy `fp = sha256(cert DER)` dạng hex thường.
- **Mở đầu:** panel gửi ngay `{"type":"hello","api":1,"id","name","model","sw_version","nonce":<16 byte b64url>,"paired":bool}`.
- **Thẻ năng lượng (tùy chọn):** `hello` có thể kèm `"energy_tiles": {"<mã thẻ>": [<bậc cỡ>]}`, ví dụ `{"energy_solar": [], "energy_solar@sky": ["2x1", "2x2"]}`. Mã thẻ dạng `<dạng>[@<kiểu>[.<biến thể>]]`; bậc cỡ là `1x1`, `2x1`, `2x2`, `4x2`, mảng rỗng là mọi cỡ (C-034). HA bỏ dòng sai dạng và giữ 64 dòng đầu; cả khối sai kiểu thì coi như không có. HA đưa khối này ra thuộc tính `energy_tiles` của `select.<panel>_layout_style`.
- **Thẻ ngày giờ (tùy chọn):** `hello` có thể kèm `"day_tiles"` cùng dạng với `energy_tiles`, ví dụ `{"day_clock": [], "day_lunar@month": ["2x2", "4x2"], "day_count@number.tet": []}`. Xem C-049.
- **Loại cảm biến nhị phân (tùy chọn):** `hello` có thể kèm `"binary_sensor_classes": ["window"]`: các `device_class` của `binary_sensor` máy vẽ được ngoài `door`, `garage_door`, `opening`, `motion` (C-037). HA bỏ phần tử không khớp `[a-z0-9_]{1,32}`, bỏ trùng, giữ 32 phần tử đầu; không phải mảng thì coi như không có. HA đưa ra thuộc tính `binary_sensor_classes` của `select.<panel>_layout_style`.
- **Miền và loại cảm biến vẽ thêm (tùy chọn):** `hello` có thể kèm `"entity_domains": ["vacuum", "water_heater", "valve"]` và `"sensor_classes": ["pm25"]` (C-043). HA đọc như `binary_sensor_classes` và đưa ra hai thuộc tính cùng tên của `select.<panel>_layout_style`.
- **Miền chỉ vẽ khi đặt tay (tùy chọn):** `hello` có thể kèm `"placed_domains": ["person", "timer"]` (C-052). HA đọc như `binary_sensor_classes` và đưa ra thuộc tính cùng tên của `select.<panel>_layout_style`.
- **Thẻ riêng của máy (tùy chọn):** `hello` có thể kèm `"widgets": ["lumio_house", "lumio_call"]`: các thẻ không phải thực thể máy vẽ được ngoài đồng hồ, thời tiết và thẻ năng lượng (C-048; `lumio_call` là thẻ Gọi phòng, C-059). HA đọc như `binary_sensor_classes` và đưa ra thuộc tính cùng tên của `select.<panel>_layout_style`.
- **Ghép:** HA → `{"type":"pair","proof":hex(HMAC_SHA256(key=ascii(code), msg=nonce_bytes ‖ ascii(fp))),"client":"Home Assistant <tên nhà>"}` → panel `{"type":"paired","token":<32 byte b64url>}` hoặc `{"type":"error","code":"invalid_code"|"pairing_closed"|"too_many_attempts"}`. Mã 6 số chỉ tồn tại khi người dùng mở "Ghép với Home Assistant" trên panel (sau PIN hoặc trong Wizard), hết hạn 5 phút, sai 3 lần đổi mã.
- **Xác thực:** HA → `{"type":"auth","token"}` (chỉ khi `fp` khớp fingerprint đã ghim) → `{"type":"auth_ok"}` | `{"type":"auth_invalid"}` (HA ⇒ reauth).
- **Trạng thái panel → HA:** sau `auth_ok` gửi `{"type":"state","full":true,"data":{...}}`, sau đó `{"type":"state","data":{chỉ khóa đổi}}`. Khóa: `screen` (`on|screensaver|off`), `brightness` (0–255), `motion` (bool), `battery` (HA bỏ qua, C-013), `charging` (bool), `wifi_rssi` (dBm), `ip`, `boot_time` (ISO 8601 UTC), `app_version`, `core_version`, `rom_version`, `update_state` (`idle|checking|downloading|verifying|installing|installed|rolled_back|error:<MÃ>`), `update_progress` (0–100 \| null). Khóa lạ: bỏ qua.
- **Sự kiện panel → HA:** `{"type":"event","event":"update_installed"|"update_rolled_back"|"pin_failed","data":{...}}` → integration bắn bus event `lumio_panel_update_installed` / `lumio_panel_update_rolled_back` / `lumio_panel_pin_failed` (cùng tên PLAN-008). `data` có thể rỗng, thiếu hoặc thừa trường; riêng `update_rolled_back` của ROM xem CONTRACTS C-009.
- **Lệnh HA → panel:** `{"type":"command","id":<int tăng dần>,"cmd":...,"args":{...}}` → `{"type":"result","id","ok":bool,"error"?:<mã>}`, quá 10 s ⇒ lỗi. `cmd`: `screen` `{on:bool, brightness?:0–255}`, `wake`, `restart_app`, `reboot` (chỉ khi `caps` có `reboot`, C-075), `notify` `{message, title?}`, `update_check` `{kind:"app"|"core"|"rom", version?}` (panel chuyển tiếp qua `CoreLink.checkNow(kind)`), `unpair`.
- **Giữ kết nối:** `{"type":"ping"}` / `{"type":"pong"}` mỗi 15 s, mất pong 10 s ⇒ đóng, nối lại 1-2-5-10-15 s.
- **Tương thích:** `api` tăng khi đổi phá vỡ; integration từ chối `api` > 1 với lỗi `unsupported_api` (song ngữ).

### Vector kiểm thử HMAC

Vector công khai chỉ dùng cho kiểm thử, **không phải bí mật**:

- Mã ghép 6 số: `012345`
- Nonce: `AAECAwQFBgcICQoLDA0ODw` (16 byte: `000102030405060708090a0b0c0d0e0f`)
- Fingerprint: `f05927da84e8f868dc61a86b97c2dfeda6c6d689e86045ec8860196e86ded5c0`
- Chuỗi đầu vào ghép: `nonce_bytes || ASCII(fingerprint)`, hex là `000102030405060708090a0b0c0d0e0f66303539323764613834653866383638646336316138366239376332646665646136633664363839653836303435656338383630313936653836646564356330`
- Kết quả `HMAC-SHA256(key=ASCII(012345), input)`: `abcef6aacaa873855afbe6a8d355bcd5bf74df79adb982e215acab8d722acea5`

## WS dự phòng trong LAN

Với `tls=0`, hai phía dùng `ws://<host>:<port>/link`. Mỗi khung sau ghép nối, theo cả hai chiều, phải được ký HMAC-SHA256 bằng panel token, gắn nonce và timestamp để chống phát lại. Bên nhận kiểm chữ ký và tính mới trước khi xử lý. Sau khi ghép, token chỉ dùng làm khóa HMAC và không bao giờ được gửi lại, kể cả lúc nối lại. Một panel đã ghim chứng chỉ WSS không được tự hạ xuống WS khi quảng bá thay đổi hoặc khi kiểm tra fingerprint thất bại.

[Cần kiểm chứng] Q2 chưa chốt cách cấp bí mật ban đầu an toàn qua WS, cách ký các khung trước khi có token, định dạng dữ liệu ký và cửa sổ chống phát lại. Hai phía phải thống nhất các chi tiết này trước khi bật WS. Không dùng khung `paired` hoặc `auth` của WSS để truyền token qua WS.

## Cập nhật từ Home Assistant

Lumio Link là kênh chính cho lệnh và sự kiện. Đăng ký `mobile_app` là tùy chọn. Sau lệnh `update_check`, Core tải manifest từ `/api/lumio_panel/manifest/{channel}` và gói từ `/api/lumio_panel/files/{channel}/{name}` bằng thông tin xác thực HA của panel. Core kiểm chữ ký manifest, SHA-256 và chứng chỉ gói trước khi cài. Theo thiết kế, HA không tự kiểm chữ ký manifest: HA chỉ so SHA-256 của gói với manifest rồi chuyển nguyên manifest cùng tệp `.sig`; Core trên máy là nơi kiểm chữ ký và từ chối manifest không đúng. Kênh thử OTA dùng prerelease `beta` ký bằng khóa thử và chỉ dành cho máy thử.

Entity `update.<panel>_rom` và service quản trị `lumio_panel.install_rom` (trường `device_id`) cài bản mới nhất từ kênh `rom`. HA chọn release chính thức có `manifest-rom.json` trong cùng kho đã cấu hình cho panel. Release cần có chữ ký `manifest-rom.json.sig` và đúng một artifact `kind: rom`, với `chip`, `model` và `versionName` tương ứng với `Build.DISPLAY` đích. Lựa chọn stable/beta của APK vẫn áp dụng riêng cho app và Core.

HA chỉ gửi lệnh khi panel online. Core tự kiểm nguồn điện ổn định, cuộc gọi, thiết bị đích và chữ ký trước khi vào recovery. Để cài ROM, cả `PanelLinkControls` và `CoreLink` phải chuyển tiếp `update_check` với `kind: rom`. Bản panel chỉ nhận `app` và `core` trả về `invalid_args` trước khi gọi `RomUpdater`. HA xác nhận hoàn tất khi panel báo `installed` cùng phiên bản ROM đích sau khởi động.

Panel có thể gửi thêm `update_kind` (`app`, `core` hoặc `rom`) cùng với pha cập nhật và giữ trường này trong bản tin trạng thái đầy đủ khi HA kết nối lại. Với panel chỉ gửi pha và phần trăm, HA khôi phục entity của lượt cài đã biết nếu panel vẫn báo đang cập nhật. Khi chưa xác định được lượt cài thuộc entity nào, cả ba entity đều để trống phần trăm. Nếu integration được nạp lại giữa lúc cài, lời gọi service đang chờ sẽ báo mất kết nối. Có thể theo dõi tiếp qua entity.

Panel về `idle` mà chưa cài, hoặc sau 60 giây (`const.START_TIMEOUT`) chưa báo pha nào, thì lời gọi cài kết thúc với `update_not_started`, hoặc với mã lỗi panel đang báo. Sau 3600 giây (`const.ROM_INSTALL_TIMEOUT`; app là 600 giây), lời gọi cài ROM có thể trả lỗi `install_timeout`. Nếu panel vẫn báo đang cập nhật ROM, entity tiếp tục hiển thị tiến độ và HA chặn yêu cầu cài trùng cho đến khi panel kết thúc cập nhật.

## Phân tích và phản hồi (PLAN-048, cap `analytics_v1`)

Panel có cờ `analytics_v1` trong `caps` thì có thêm khóa state `analytics`, sự kiện `crash_reported` và lệnh `set_analytics`, `analytics_pull`, `analytics_ack`, `analytics_wipe`. Đặc tả đủ (allowlist, giới hạn, bộ lọc ẩn danh) ở hợp đồng C-011 (tài liệu nội bộ của nhóm phát triển). HA không kéo số liệu khi người dùng chưa đồng ý trên panel.
