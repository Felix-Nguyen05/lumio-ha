# MQTT: màn Lumio và thiết bị khác

Mở tệp này khi: khách dùng Mosquitto, Node-RED, Zigbee2MQTT; muốn điều khiển màn qua MQTT; thiết bị MQTT không hiện.

## Màn Lumio có cần MQTT không

Không. Lumio Link (ghép bằng mã 6 số) là kết nối chính và đủ mọi tính năng. MQTT là đường phụ, mặc định tắt, có 14 thực thể cơ bản, **không có** ghép nối, PIN, Wi-Fi, kiosk hay cập nhật. Dùng được cả hai cùng lúc.

## Bật MQTT trên màn

1. Home Assistant đã có tích hợp **MQTT** nối tới broker, ví dụ ứng dụng Mosquitto.
2. Trên màn: Cài đặt (PIN) › **Kết nối › MQTT**: địa chỉ broker, cổng (1883, hoặc 8883 với TLS), tên, mật khẩu. Broker dùng chứng chỉ tự ký thì nhập dấu vân tay SHA-256.
3. Tiền tố discovery giống Home Assistant, mặc định `homeassistant`.
4. Bấm **Kiểm tra kết nối**, rồi tìm màn ở Thiết bị & dịch vụ › MQTT.

Tạo tài khoản MQTT riêng cho màn. Đừng dùng tài khoản quản trị Home Assistant.

## Topic và lệnh

`<id>` là mã của màn.

| Topic | Nội dung |
|---|---|
| `lumio/<id>/availability` | `online` / `offline`, giữ lại (retain) |
| `lumio/<id>/state` | JSON trạng thái: `temperature_c`, `brightness` 0–255, `motion`, `screen` (`on`, `screensaver`, `off`), `state`, `theme`, `layout`, `screensaver_theme`, `volume` 0–100, `idle_s` 15–3600, `screensaver` |
| `lumio/<id>/<mục>/set` | Lệnh, **không** retain |

| Mục | Gửi gì |
|---|---|
| `backlight` | `{"state":"ON","brightness":120}` hoặc `{"state":"OFF"}` |
| `theme`, `layout`, `screensaver_theme` | Mã lựa chọn |
| `volume`, `idle_s` | Số nguyên |
| `wake`, `restart_app` | `PRESS` |
| `notify` | Chữ, tới 500 ký tự |
| `screensaver` | `ON` / `OFF` |

Lệnh gửi kèm retain sẽ bị bỏ qua khi màn nối lại.

## Thiết bị MQTT không hiện trong Home Assistant

1. Tích hợp MQTT đang **Đã kết nối** không. Ứng dụng Mosquitto có đang chạy không.
2. Sai tên, mật khẩu: nhật ký Mosquitto ghi "not authorised".
3. Nghe thử: Thiết bị & dịch vụ › MQTT › Cấu hình › Nghe một chủ đề `#`. Không có gì nghĩa là thiết bị chưa gửi tới broker này.
4. Sai tiền tố discovery.
5. Hai nhà dùng chung một broker thì tách bằng tiền tố hoặc tài khoản khác.

## Zigbee2MQTT

- Nhật ký Zigbee2MQTT là nơi xem đầu tiên. Cổng USB nên dùng đường dẫn `/dev/serial/by-id/…`.
- Cắm bộ thu Zigbee qua **dây nối dài USB**, xa ổ cứng và cổng USB 3.0: nhiễu là lý do hay gặp nhất của thiết bị rớt mạng.
- Thiết bị chập chờn: thêm một ổ cắm Zigbee ở giữa làm trạm lặp.
