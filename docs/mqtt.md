# Hợp đồng MQTT của Lumio

[English](mqtt.en.md) · [Giao thức Lumio Link](protocol.md)

MQTT là cầu tùy chọn cho Home Assistant (HA), Node-RED và các client MQTT khác. Tích hợp MQTT có sẵn của HA tự phát hiện panel. Lumio Link vẫn là kết nối chính và phụ trách ghép nối, cập nhật.

## Topic và phiên kết nối

`<panel_id>` lấy từ TXT mDNS `id` ổn định (ASCII chữ thường và chữ số, khớp `[a-z0-9]{8,32}`). `<discovery_prefix>` mặc định là `homeassistant` và phải khớp với cấu hình HA. Đổi prefix chỉ ảnh hưởng đến topic discovery.

| Topic | Bên gửi | Payload | QoS | Retain |
| --- | --- | --- | --- | --- |
| `lumio/<panel_id>/availability` | Panel hoặc broker (LWT) | UTF-8 `online` hoặc `offline`, phân biệt hoa thường | 1 | Có |
| `lumio/<panel_id>/state` | Panel | Bản trạng thái JSON UTF-8 đầy đủ | 1 | Có |
| `lumio/<panel_id>/<entity>/set` | Bên điều khiển | Payload UTF-8 theo bảng lệnh | 1 | Không |
| `<discovery_prefix>/device/lumio_<panel_id>/config` | Panel | [JSON discovery cấp thiết bị](mqtt-examples/device-discovery.json) | 1 | Có |

Panel dùng MQTT 3.1.1 qua TCP, với client Java 8 cho Android API 23. Dùng phiên sạch, CONNECT với username/password và LWT `offline` có retain, PUBLISH QoS 0 hoặc 1, SUBSCRIBE QoS 1, PUBACK, PINGREQ/PINGRESP và DISCONNECT. QoS 2, MQTT 5 và vận chuyển qua WebSocket nằm ngoài phạm vi.

Mỗi lần kết nối, panel đăng ký các topic lệnh được phép, gửi discovery và bản trạng thái hiện tại có retain rồi gửi `online` có retain. Phát lại discovery khi danh sách tùy chọn của select hoặc metadata thiết bị đổi. HA cũng nhận discovery và trạng thái retained khi khởi động lại. Khi ngắt chủ động, kể cả lúc tắt MQTT, gửi `offline` có retain và đợi PUBACK trước khi gửi DISCONNECT. Nếu hết thời gian chờ, đóng socket để broker phát LWT như khi mất kết nối đột ngột. Để gỡ đăng ký hoặc đổi prefix trên cùng broker, gửi payload rỗng có retain trên topic discovery cũ. Ngắt kết nối thông thường giữ đăng ký.

Dùng một luồng nền, keepalive 60 giây và thời gian chờ kết nối lại tăng theo cấp số nhân từ 2 giây đến 5 phút, có jitter. Gom thay đổi để phát nhiều nhất một bản trạng thái mỗi giây. Giữ tối đa 50 bản tin QoS 1 đang chờ và gửi bản trạng thái mới nhất khi kết nối lại. Tắt MQTT thì dừng kết nối lại và đóng socket.

## Schema trạng thái

[Bản trạng thái mẫu](mqtt-examples/state.json) là object phẳng có đủ các khóa dưới đây. Mỗi bản tin thay thế toàn bộ bản trước. Bên đọc bỏ qua khóa lạ và dùng `availability` để phân biệt dữ liệu trực tiếp với dữ liệu retained của panel đang ngoại tuyến.

| Khóa | Kiểu JSON và giá trị | Nguồn và ý nghĩa |
| --- | --- | --- |
| `temperature_c` | Số nguyên −50…200 hoặc `null` | Số °C nguyên cao nhất trong các vùng nhiệt có tên loại driver chứa `cpu` hoặc `soc` (không phân biệt hoa thường). `null` khi thiếu số đo CPU/SoC hợp lệ. |
| `brightness` | Số nguyên 0…255 | Mức sáng panel, cũng là trường độ sáng của MQTT JSON light. |
| `motion` | Boolean | Cảm biến chuyển động của panel. |
| `screen` | Chuỗi `on`, `screensaver`, `off` | Trạng thái hiện tại của màn. |
| `state` | Chuỗi `ON`, `OFF` | Trạng thái bật/tắt cho MQTT JSON light. `OFF` đúng khi `screen` là `off`. |
| `theme`, `layout`, `screensaver_theme` | Chuỗi | ID tùy chọn hiện tại trong `options` tương ứng của discovery. |
| `volume` | Số nguyên 0…100 | Phần trăm âm lượng. |
| `idle_s` | Số nguyên 15…3600 | Thời gian chờ trước khi chạy màn chờ, tính bằng giây. |
| `screensaver` | Boolean | Cài đặt bật/tắt màn chờ. Xem `screen` để biết màn chờ có đang chạy. |

## Discovery và danh sách lệnh được phép

Object discovery gom đủ 14 thực thể vào một thiết bị HA. Trường cấp gốc `device` chứa định danh ổn định `lumio_<panel_id>`, tên hiển thị và metadata model. `origin` nhận diện phần mềm phát discovery. Danh sách `availability` dùng chung ánh xạ topic và hai payload cho mọi thực thể. Mỗi mục trong `components` dùng khóa cố định trong bảng dưới, trường `platform`, tên hiển thị `name` và `unique_id` ổn định dạng `lumio_<panel_id>_<khóa>`. Khi đổi nhãn, ngôn ngữ, broker hoặc prefix, giữ nguyên các định danh này. ID tùy chọn của select lấy từ các danh sách `themes`, `layouts` và `screensaver_themes` hiện tại trên panel.

| Khóa | Platform HA | Trạng thái / payload lệnh trên `<khóa>/set` |
| --- | --- | --- |
| `temperature` | `sensor` | `temperature_c` theo °C, chưa biết khi null. Chỉ đọc. |
| `brightness` | `sensor` | `brightness` trên thang 0…255. Chỉ đọc. |
| `motion` | `binary_sensor` | `motion` ánh xạ thành `ON`/`OFF`. Chỉ đọc. |
| `screen` | `sensor` | Enum `screen`. Chỉ đọc. |
| `backlight` | `light` | JSON bắt buộc có `state` (`ON` hoặc `OFF`). Với `ON`, có thể thêm số nguyên `brightness` từ 1 đến 255. `ON` thiếu độ sáng giữ mức đã cài trên panel. `OFF` chỉ nhận `state`. Discovery phải đặt cả `flash` và `transition` thành `false` để HA chỉ cung cấp thao tác bật/tắt và chỉnh độ sáng. Xem [lệnh mẫu](mqtt-examples/backlight-set.json). |
| `theme` | `select` | ID tùy chọn chính xác, ví dụ `lumio_dark`. |
| `layout` | `select` | ID tùy chọn chính xác, ví dụ `rooms`. |
| `screensaver_theme` | `select` | ID tùy chọn chính xác, ví dụ `clock`. |
| `volume` | `number` | Số nguyên ASCII hệ thập phân 0…100, không có dấu ngoặc kép. |
| `idle_s` | `number` | Số nguyên ASCII hệ thập phân 15…3600, không có dấu ngoặc kép. |
| `wake` | `button` | `PRESS` để đánh thức panel. |
| `restart_app` | `button` | `PRESS` để khởi động lại ứng dụng. |
| `notify` | `notify` | Nội dung UTF-8 thuần, 1…500 điểm mã Unicode, có ít nhất một ký tự khác khoảng trắng và không chứa NUL. Action `notify.send_message` của HA chuyển nội dung. Panel tự đặt tiêu đề. |
| `screensaver` | `switch` | `ON` để bật tính năng màn chờ, `OFF` để tắt. |

Chỉ đăng ký đích danh mười topic lệnh trong bảng. Bỏ qua bản tin retained phát lại, topic lạ, UTF-8/JSON lỗi, giá trị sai và khóa ngoài schema JSON. Bên điều khiển luôn gửi lệnh với retain tắt. MQTT 3.1.1 xóa cờ retain khi chuyển tiếp trực tiếp tới bên đã đăng ký, nên panel chỉ nhận biết bản tin retained phát lại lúc đăng ký. Dùng cùng bộ điều khiển như Lumio Link và phát trạng thái thực tế sau lệnh có tác động đến trạng thái. PUBACK xác nhận chuyển tin MQTT. Đọc trạng thái kết quả để xác nhận thay đổi. Với lệnh một lần (`wake`, `restart_app`, `notify`), bỏ bản tin gửi lại nếu nhận diện được lần giao đã xử lý trong phiên. QoS 1 vẫn có thể giao cùng lệnh hai lần qua các phiên.

**Lệnh bị chặn qua MQTT:** đặt hoặc đặt lại PIN, ẩn hoặc hiện Cài đặt, kiosk, Wi-Fi, `ha_credentials`, hủy ghép, cập nhật/OTA và Dev mode. Các lệnh này yêu cầu Lumio Link đã ghép. Danh sách lệnh MQTT cũng loại trừ reboot thiết bị và chuyển tiếp lệnh tổng quát.

### Tương thích Home Assistant

Đích tương thích là HA Core 2026.11. Khi kiểm tra ngoại tuyến trên **Core 2026.9.4**, `DEVICE_DISCOVERY_SCHEMA` chấp nhận mẫu `device-discovery.json`. Sau khi áp dụng các trường dùng chung, schema của từng nền tảng giữ lại topic `availability`, định danh `device`, tên `origin` và `unique_id` trong cả 14 cấu hình thực thể. Khi thêm thử `translation_key` vào từng cấu hình, cả 14 schema đều loại trường này. Gửi tên `name` theo tiếng Việt hoặc tiếng Anh đang chọn trên panel, giữ nguyên giá trị giao thức giữa các ngôn ngữ và để HA dịch các device class tích hợp sẵn. JSON mẫu dùng tên tiếng Anh. Người dùng cũng có thể đổi tên thực thể trong HA. [Tài liệu MQTT discovery của HA](https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery) · [Schema MQTT của HA Core](https://github.com/home-assistant/core/blob/2026.9.4/homeassistant/components/mqtt/schemas.py) · [HA MQTT Notify](https://www.home-assistant.io/integrations/notify.mqtt/)

Còn chờ đối chiếu với bản 2026.11. Nếu bản đích thiếu device discovery, phát một payload có retain cho mỗi thực thể tại `<discovery_prefix>/<platform>/lumio_<panel_id>/<khóa>/config`. Sao chép object thực thể, bỏ `platform` vì topic đã có, rồi thêm `device`, `origin`, `availability` và `qos` dùng chung. Giữ nguyên các định danh ổn định và chỉ phát một kiểu discovery cho mỗi panel. Khi gỡ đăng ký dự phòng, xóa retained trên từng topic discovery cũ. [Schema MQTT của HA Core 2026.11 để đối chiếu bản phát hành](https://github.com/home-assistant/core/blob/2026.11.0/homeassistant/components/mqtt/schemas.py)

## Cấu hình trên panel

**Cài đặt → Kết nối → MQTT** nằm sau PIN và được ẩn khi HA khóa Cài đặt. MQTT mặc định tắt. Màn hình có bật/tắt, host và cổng broker, username, mật khẩu, TLS, ghim chứng chỉ, prefix discovery và nút **Kiểm tra kết nối**. TLS dùng `SSLSocket` hệ thống (cổng chuẩn 8883), mặc định xác minh chứng chỉ và hostname. Với broker tự ký, có thể ghim fingerprint SHA-256 của chứng chỉ máy chủ dạng DER. Chứng chỉ phải khớp giá trị ghim đã cấu hình và lỗi TLS phải hủy kết nối.

Lưu mật khẩu mã hóa như `AuthStore` (AES-GCM với AndroidKeyStore). Loại mật khẩu khỏi bản sao lưu cấu hình lên HA. Loại mật khẩu, token và payload lệnh chứa dữ liệu người dùng khỏi log, giữ bản tin retained không chứa bí mật. Quyền broker nên giới hạn panel vào các topic discovery, trạng thái và lệnh tương ứng của nó.

## Ví dụ

Mẫu dùng ID `demo1234` và broker thử cục bộ. Từ `ha/docs`, phát các mẫu để mô phỏng panel thử.

```sh
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t homeassistant/device/lumio_demo1234/config -f mqtt-examples/device-discovery.json
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t lumio/demo1234/state -f mqtt-examples/state.json
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -r -t lumio/demo1234/availability -m online
mosquitto_pub -h 127.0.0.1 -V mqttv311 -q 1 -t lumio/demo1234/backlight/set -f mqtt-examples/backlight-set.json
```

Với Node-RED, nối node **MQTT in** trên topic `lumio/demo1234/state` qua node **JSON** (luôn chuyển thành object JavaScript), rồi tới **Debug** để xem `msg.payload`. Đăng ký riêng `lumio/demo1234/availability` để theo dõi online. Để đặt âm lượng, nối node **Inject** với payload kiểu **string**, giá trị `40`, tới **MQTT out** trên topic `lumio/demo1234/volume/set` với QoS 1 và retain tắt.

Phiên chính sẽ thử trên HA thật và cài Mosquitto cùng tích hợp MQTT sau khi người dùng duyệt.
