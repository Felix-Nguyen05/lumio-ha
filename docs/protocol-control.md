# Lumio Link v1 · Phụ lục điều khiển và ghép nối

Phụ lục mở rộng [Lumio Link v1](protocol.md) theo PLAN-019, gồm các quyết định
chốt ngày 2026-11-20. Phiên bản vẫn là `api=1`. Mỗi lệnh chỉ được xử lý sau
`auth_ok`. Nếu nhận lệnh trước khi xác thực, panel trả `not_authenticated`
và đóng kết nối.

## Capability và trạng thái

`hello.caps` là danh sách tên lệnh hỗ trợ, bổ sung vào tập lệnh v1 gốc.
Khi trường này vắng mặt, HA chỉ dùng tập lệnh v1 gốc. HA chỉ gửi lệnh bổ sung
khi capability tương ứng được công bố và chỉ tạo entity điều khiển khi panel
báo cả capability lẫn trạng thái cần thiết.

| Khóa mới trong `state.data` | Kiểu và giá trị |
| --- | --- |
| `theme`, `screensaver_theme`, `layout` | Chuỗi, chọn từ danh sách tương ứng. |
| `themes`, `screensaver_themes`, `layouts` | Danh sách chuỗi. |
| `screensaver`, `sfx` | Boolean, trạng thái màn chờ và hiệu ứng âm thanh. |
| `rail_mic`, `rail_motion` | Boolean (Panel ≥ 0.5.6), hiện nút micro và biểu tượng cảm biến chuyển động trên thanh bên. Khi chưa ai chọn: `rail_mic` là `true`; `rail_motion` là `false` từ Panel 1.2.0, trước đó là `true`. Panel cũ không gửi khóa này nên HA không tạo công tắc. |
| `area_id` | Chuỗi hoặc null (C-045), khu vực khách chọn lúc cài đặt trên máy. HA dùng một lần khi thiết bị chưa có khu vực. Panel cũ không gửi. |
| `panel_name` | Chuỗi 1–128 ký tự (C-045), tên khách gõ lúc cài đặt trên máy, `Lumio Panel` khi chưa đặt. HA dùng làm tên thiết bị. Panel cũ không gửi. |
| `flip_180` | Boolean (Panel ≥ 0.5.6, C-027), màn đang lật 180° (hướng ngang ngược). Chỉ có khi ROM hỗ trợ (`ro.lumio.rotation_flip=1`); không có khóa thì HA không tạo công tắc. |
| `idle_s`, `volume` | Số nguyên, lần lượt 15–3600 giây và 0–100 phần trăm. |
| `settings_visible`, `settings_escape` | Boolean, mục Cài đặt hiện trên NavRail và khả năng mở bằng cử chỉ. |
| `pin_set`, `pin_reset_pending` | Boolean, đã đặt PIN và đang chờ đặt lại PIN tại panel. |
| `maintenance` | `{"on", "reason", "until", "since"}` (C-046), chế độ bảo trì; `until`, `since` là giây epoch hoặc null. Panel cũ không gửi nên HA không tạo công tắc. |
| `card_tap` | `{"groups": [...], "cards": {...}}` (C-053), nhóm thẻ nào và thẻ nào chạm vào thì mở toàn màn hình. Panel cũ không gửi nên HA không hiện mục này. |
| `card_look` | `{"kinds": [...], "pictures": [...], "cards": {...}}` (C-073), mỗi loại thẻ chỉnh được gì và thẻ nào đã chỉnh. Panel cũ không gửi nên HA không hiện mục này. |
| `kiosk` | `locked`, `temporary_exit` hoặc `unavailable`. |
| `wifi_ssid` | Chuỗi hoặc `null`. |
| `thermal_zones` | Danh sách vùng nhiệt. Mỗi phần tử có tên ổn định `name`, tên driver `type` và số nguyên `celsius` (°C). |
| `overheated` | Boolean do panel tính theo ngưỡng SoC (Panel < 0.6.0: cả ngưỡng pin). Khi bắt đầu quá nhiệt, sự kiện Link `overheat` tạo sự kiện HA `lumio_panel_overheat` với `device_id` của Link và `thermal_zones`. |
| `layout_config` | Bố cục hiện tại gồm `version` (1, 2 hoặc 3), `revision`, `style`, `density`, `default_page` và `blocks`. Bản 2 thêm `pages`: `{"home" hoặc area_id: [{"id", "w" 1–4, "h" 1–2}]}`, thứ tự thẻ là thứ tự mảng. HA lưu nguyên, không diễn giải cỡ. Bản 3 (lưới mịn, `docs/protocol/layout-v3.md`) thêm `grids` `{trang: {cols 12/24, rows 1–24, gap?, margin?}}` và thẻ `{id, x, y, w, h, …thuộc tính hiển thị}` trên trang có grid. Khoá state nào sai kiểu thì HA bỏ khoá đó (full) hoặc bỏ cả delta, không ngắt Link. |

Trạng thái chỉ chứa thông tin về việc đã đặt PIN và mạng đang dùng. Giá trị
PIN và mật khẩu Wi-Fi chỉ xuất hiện trong tham số lệnh tương ứng.

## Lệnh bổ sung

Các lệnh dùng khung `command` và `result` của giao thức gốc.

| `cmd` | `args` | Kết quả |
| --- | --- | --- |
| `config` | Ít nhất một trong `theme`, `screensaver`, `screensaver_theme`, `idle_s`, `layout`, `volume`, `sfx`, `rail_mic`, `rail_motion`, `flip_180`. | Kiểm tra toàn bộ theo danh sách và giới hạn trước khi áp dụng. Nếu có khóa sai, trả `invalid_args` và giữ nguyên cấu hình. Sau khi áp dụng, gửi state delta. |
| `set_layout` | `revision` đang xem và các trường cần sửa trong `layout_config`. Gửi `pages` thì kèm `"version": 2`; `grids`/thẻ `x,y` thì `"version": 3` (chỉ khi `hello.layout_version >= 3`, nếu không HA báo `layout_v3_unsupported`). | Panel cấp revision mới khi bố cục thay đổi. v3: khoá panel bỏ qua trả trong `data.ignored` (HA trả lại trong response của action và sự kiện `lumio_panel_layout_ignored`); chồng/tràn lưới → `invalid_args`. Nếu nhận `stale_revision`, đọc lại bố cục trước khi sửa tiếp. |
| `sync_templates` | `templates` là toàn bộ danh sách mẫu ARGB, kể cả danh sách rỗng. | Panel thay cache sau khi kiểm tra toàn bộ danh sách và trả kết quả. |
| `speak` | `message` tối đa 500 ký tự, `lang` tùy chọn (`vi` mặc định hoặc `en`). | Đọc bằng giọng ngoại tuyến. Trả `unsupported` nếu không có giọng phù hợp. |
| `set_wifi` | `ssid` tối đa 32 byte UTF-8, `security` nhận `open`, `wpa` hoặc `wep`, `password` 8–63 ký tự cho mạng có khóa, `hidden` tùy chọn. | Trả `ok:true` khi hộp thoại xác nhận đã hiện, rồi báo kết quả bằng sự kiện. Trả `busy` nếu đã có yêu cầu đang chờ. |
| `settings_visible` | `visible` boolean, `escape` boolean tùy chọn (mặc định `true`). | Hiện hoặc ẩn mục Cài đặt trên NavRail. Với panel báo `settings_escape`, `escape` chọn có cho phép giữ logo 5 giây rồi nhập PIN để mở Cài đặt hay không. |
| `set_pin` | `pin` là chuỗi 4–8 chữ số ASCII. | Panel băm bằng `PinHasher` và thay PIN hiện tại. |
| `reset_pin` | `{}`. | Đặt `pin_reset_pending=true`. Lần mở Cài đặt tiếp theo, người dùng phải đặt PIN mới trên panel trước khi dùng các mục khác. PIN hiện tại được giữ đến khi có PIN mới. |
| `kiosk` | `enabled` boolean, `minutes` tùy chọn (1–60, mặc định 10). | `true` khóa kiosk. `false` thoát tạm rồi tự khóa lại. Trả `unsupported` khi không có bộ điều khiển kiosk. |
| `maintenance` | `enabled` boolean; khi `true` thêm được `reason` (một dòng, 1–120 ký tự) và `until` (giây epoch). | Khóa màn bằng trang Đang bảo trì hoặc mở lại (C-046). |
| `set_card_tap` | `groups` và/hoặc `cards`, mỗi phần không rỗng; giá trị boolean, thẻ nhận thêm null để đi theo nhóm. Chỉ gửi khi có cap `card_tap`. | Chọn thẻ nào chạm vào thì mở toàn màn hình (C-053). |
| `set_card_look` | `cards`: mã thẻ → các phần cần đổi, `null` để bỏ. Chỉ gửi khi có cap `card_look`. | Tùy chỉnh từng thẻ (C-073). |
| `draw_card` | `id`, `w`, `h`, tùy chọn `cols`, `rows`, `look`. Cap `card_look`. Trả lời có `jpeg` và chỗ của từng hàng nút. | Vẽ thử một thẻ với cách chỉnh chưa lưu (C-073). |
| `message` | `text` một dòng 1–200 ký tự, `from` 1–80 ký tự, `from_device` tùy chọn (32 ký tự hex). | Hiện tin nhắn từ màn khác thành thẻ lớn giữa màn, tới khi có người chạm **Đã xem** hoặc **Trả lời** (C-050). |
| `camera_stills` | `cameras`: `{"camera.<id>": "tap" hoặc "normal"}`, tối đa 200. | Thay toàn bộ lựa chọn trước; `tap` thì thẻ chỉ tải hình khi chạm (C-028). Panel ≥ 0.6.0. |
| `camera_stream` | `version`: số nguyên, hiện là `1`; `video`: không bắt buộc, `false` là cả nhà chỉ xem ảnh. | Báo HA này có địa chỉ video `/api/lumio_panel/camera_stream/<entity_id>` (C-029). |
| `energy_roles` | `v`: `1`; `solar`, `grid`, `battery`: danh sách cảm biến; `home`; `day`: kWh hôm nay theo giờ; `updated`. | Thay toàn bộ bộ cảm biến trước. Panel tự đọc số W từ các cảm biến này. Khóa vắng là nhà không có phần đó (C-033). |
| `ha_credentials` | `url`, `token`; thêm `home` khi panel có cap `ha_home` (C-018 1.2). | Cấp quyền gọi API HA cho panel đã xác thực, qua WSS hoặc WS có mã hóa trường nhạy cảm. `home` cho panel biết đây vẫn là nhà cũ khi ghép lại từ địa chỉ khác. |

Mã lỗi bổ sung gồm `unknown_command`, `invalid_args`, `unsupported`,
`insecure_transport`, `busy` và `not_authenticated`. Lệnh hoặc dữ liệu
không đáp ứng yêu cầu bảo vệ trường nhạy cảm trên WS bị từ chối.

Trong HA, `speak` cần quyền điều khiển một entity của panel. Các hành động
`set_settings_visible`, `reset_pin` và `set_kiosk` chỉ dành cho quản trị
viên. `set_wifi` và `set_pin` đi qua biểu mẫu quản trị trong Options.
HA chuyển tiếp giá trị nhạy cảm trực tiếp và loại chúng khỏi log, entity,
diagnostics và cấu hình lưu trữ.

## Ánh xạ sang Home Assistant

Mỗi panel ghép thành công có một thiết bị trong HA. Entity điều khiển bổ
sung xuất hiện theo capability và state của panel.

| Cài đặt | Giao diện HA | Khóa hoặc lệnh Link |
| --- | --- | --- |
| Chủ đề, kiểu màn chờ, bố cục | `select` | `config` với `theme`, `screensaver_theme`, `layout` |
| Kiểu bố cục, mật độ, trang mặc định | Ba `select` | `set_layout` với `style`, `density`, `default_page` |
| Nhiệt độ và cảnh báo | Một `sensor` chẩn đoán cho mỗi loại `type` đã biết (C-013), vùng khác có `sensor` tắt sẵn; một `binary_sensor` quá nhiệt | `thermal_zones`, `overheated` |
| Màn chờ, hiệu ứng âm thanh | `switch` | `config` với `screensaver`, `sfx` |
| Nút micro, trạng thái chuyển động trên thanh bên | `switch` (cấu hình) | `config` với `rail_mic`, `rail_motion` |
| Lật màn hình 180° | `switch` (cấu hình), chỉ khi ROM hỗ trợ | `config` với `flip_180` |
| Chế độ bảo trì | `switch` (cấu hình) và hành động `set_maintenance`, dành cho quản trị viên | `maintenance` |
| Chạm thẻ để mở toàn màn hình | Trang của màn, trang Thiết bị, trình sửa bố cục và hành động `set_card_tap`, dành cho quản trị viên (C-053); trạng thái ở thuộc tính `card_tap` của `select` kiểu bố cục | `set_card_tap`, cap `card_tap` |
| Tùy chỉnh từng thẻ | Hộp Tùy chỉnh thẻ ở trang Thiết bị, trang của màn và hành động `set_card_look`, dành cho quản trị viên (C-073); trạng thái ở thuộc tính `card_look` của `select` kiểu bố cục | `set_card_look`, `draw_card`, cap `card_look` |
| Chép cài đặt sang màn khác, hoàn tác | Hành động `copy_settings`, `undo_copy`, dành cho quản trị viên (C-031) | `set_layout`, `set_accent`, `set_saver_config`, `set_wallpaper` |
| Nhắn chữ giữa các màn | Trang nhắn trên panel, ô nhắn ở trang Màn Lumio (C-050) | `message`; panel cũ nhận `notify` |
| Thời gian chờ, âm lượng | `number` | `config` với `idle_s`, `volume` |
| Độ sáng, OTA | `light` đèn nền, `update` ứng dụng và Core | Các lệnh v1 gốc |
| Mạng Wi-Fi, trạng thái Cài đặt, PIN và kiosk | `sensor` hoặc `binary_sensor` chỉ đọc | `wifi_ssid`, `settings_visible`, `pin_set`, `kiosk` |
| Đổi Wi-Fi, đặt PIN | Biểu mẫu Options dành cho quản trị viên | `set_wifi`, `set_pin` |
| Ẩn hoặc hiện Cài đặt, yêu cầu đặt lại PIN, điều khiển kiosk | Hành động dành cho quản trị viên | `settings_visible`, `reset_pin`, `kiosk` |

Người dùng tự thêm dashboard **Lumio** (strategy `custom:lumio`, chọn được
trong hộp Add dashboard của HA); tích hợp không tạo và không sửa dashboard.
Theme đi kèm được ghi vào `themes/lumio_panel.yaml`. Dashboard `/lumio` do
bản 0.5.16 trở về trước tạo được giữ nguyên.

Mục **Bố cục panel** cho phép chọn kiểu, mật độ và trang mặc định. Quản trị
viên có thể ẩn, hiện hoặc đổi thứ tự từng khối. Trong công cụ dành cho
nhà phát triển, gọi `lumio_panel.set_layout` với `device_id` của thiết bị HA
và đối tượng `layout`, ví dụ `{"revision": 4, "style": "minimal"}`. Lấy
`revision` và danh sách `blocks` từ thuộc tính của thực thể **Kiểu bố cục**.
Khi sửa các khối, gửi đủ `weather`, `clock`, `rooms`, `scenes`, `favorites`,
`camera`, `energy`. Mỗi khối có `id`, `visible` (boolean) và `order` (0–6,
mỗi vị trí dùng một lần). HA cập nhật các thực thể khi panel báo trạng thái.

## Xác nhận Wi-Fi và sự kiện

Hộp thoại vi/en trên panel chờ 30 giây. Nếu người dùng từ chối hoặc hết giờ,
panel giữ mạng hiện tại. Nếu đồng ý, panel ghi nhớ mạng cũ, đổi mạng và
chờ phiên Lumio Link `auth_ok` mới trong 90 giây. Nếu hết hạn, panel tự
quay về mạng cũ và phát sự kiện khi kết nối lại. HA chờ xác nhận tối đa
35 giây, tính từ lúc gửi lệnh.

| Sự kiện trên Link | `data` trên Link | Sự kiện HA |
| --- | --- | --- |
| `wifi_change` | `status` là `confirmed`, `declined` hoặc `timeout`, cùng `request_id` là `id` của lệnh `set_wifi`. | `lumio_panel_wifi_change` |
| `wifi_applied` | `ssid` | `lumio_panel_wifi_applied` |
| `wifi_reverted` | `ssid_old` | `lumio_panel_wifi_reverted` |
| `paired_with` | `ha_name` | Panel có thể dùng tên HA để hiển thị trạng thái ghép nối. |

Ba sự kiện Wi-Fi trên bus HA chứa `device_id` của panel và trường trạng
thái hoặc SSID tương ứng. HA chỉ hoàn tất yêu cầu đổi Wi-Fi khi
`request_id` trong `wifi_change` khớp lệnh đang chờ.

## Mẫu đèn ARGB và âm thanh

HA lưu một bộ mẫu dùng chung cho các panel. Panel và người dùng HA gọi các
action dưới đây bằng tài khoản có quyền điều khiển toàn bộ entity. Có thể
sửa mẫu khi panel ngoại tuyến. Mỗi lần xác thực lại hoặc khi bộ mẫu thay đổi,
HA gửi danh sách mới nhất cho từng panel công bố `sync_templates`.

| Action | Dữ liệu |
| --- | --- |
| `lumio_panel.save_template` | `id`, `name`, `order`, `colors`, `speed` và `effect` tùy chọn. Dùng lại ID để sửa. `order` bắt đầu từ 0, vượt cuối danh sách thì thêm ở cuối. |
| `lumio_panel.delete_template` | `id` của mẫu cần xóa. |
| `lumio_panel.reorder_templates` | `ids` liệt kê toàn bộ ID theo thứ tự mới, mỗi ID đúng một lần. |

Ví dụ một mẫu hợp lệ

```json
{"id":"dawn","name":"Bình minh","order":0,"colors":[[255,128,0],[32,0,48]],"effect":null,"speed":50}
```

Mỗi kênh RGB là số nguyên từ 0 tới 255, tốc độ từ 0 tới 100. HA đánh lại
vị trí liên tiếp sau mỗi lần sửa. Giới hạn 47 KiB cho danh sách JSON thu gọn
(ký tự ngoài ASCII được escape) dành đủ chỗ cho chữ ký trong khung Link.
Công tắc hiệu ứng âm thanh của mỗi panel gửi `config` với `sfx` boolean
và hiển thị trạng thái do panel xác nhận.

## Ghép nối và quyền API HA

- Panel là server và quảng bá `_lumio-panel._tcp`. HA là client. Khi tự
  quét, người dùng chọn HA trên panel. Panel ghi nhớ `base_url` và `uuid`
  để nhận diện HA đã chọn, rồi hiện mã 6 số và QR.
- Trên WSS, cùng một khung `pair` nhận `secret_kind` bằng `code` hoặc
  `qr`, mặc định là `code`. HA gửi `proof` là hex của
  `HMAC_SHA256(key=ASCII(secret), msg=nonce_bytes || ASCII(fp))`, kèm
  `client`. Bí mật QR là 16 byte ngẫu nhiên, mã hóa base64url bỏ padding.
- Mã 6 số và bí mật QR cùng có hạn 10 phút. Panel hiển thị đếm ngược và
  cho phép làm mới. Khi sai 5 lần, panel đổi cả hai bí mật. HA giới hạn
  tần suất thử trong config flow. Nhánh ghép cũ theo giao thức gốc có thể
  có giới hạn khác.
- QR mở `https://my.home-assistant.io/redirect/config_flow_start/?domain=lumio_panel&lumio_id=<device_id>&lumio_secret=<qr_secret>`.
  Nếu trang chuyển hướng chỉ chuyển `domain`, chọn panel đã phát hiện
  trong HA và nhập mã 6 số hiển thị dưới QR.
- Sau `auth_ok`, nếu panel công bố `ha_credentials`, HA cấp một user
  riêng có quyền người dùng thường cho panel. HA dùng
  `homeassistant.helpers.network.get_url(hass, prefer_external=False)`
  để lấy URL. Panel lưu token dài hạn bằng `AuthStore` để `HaClient`
  gọi API. Ghép lại xoay vòng token. Khi hủy ghép hoặc xóa config entry,
  HA thu hồi token và xóa user. OAuth/PKCE vẫn là phương án dự phòng
  trên panel.

## Trường nhạy cảm trên WS đã ký

Với `tls=0`, hai đầu dùng khóa panel cấp trước để ký khung. Trường
`set_wifi.password`, `set_pin.pin` và `ha_credentials.token` được mã
hóa riêng bằng AES-256-GCM trước khi ký khung. WSS dùng TLS với fingerprint
đã ghim để bảo vệ các trường này.

- HA gửi nonce ngẫu nhiên 16 byte dạng base64url trong header
  `X-Lumio-Nonce`. Panel gửi nonce riêng trong `hello` đã ký. Mỗi khung
  JSON ngoài chứa `protected`, `payload` và `signature` dưới dạng
  base64url bỏ padding. `protected` mã hóa JSON `{"alg":"HS256"}`.
  `signature` là HMAC-SHA256 trên ASCII `protected.payload`, dùng khóa
  panel. `payload` mã hóa JSON UTF-8 chứa `from` (`client` hoặc `panel`),
  `client_nonce`, `nonce`, `seq`, `iat` (giây Unix) và `message`.
  Kiểm chữ ký, chiều gửi, hai nonce, số thứ tự kế tiếp và độ lệch thời
  gian tối đa 30 giây trước khi xử lý. `seq` bắt đầu từ 1 theo mỗi chiều.
  Khung `auth` đã ký chỉ chứa `type` trong `message`.
- Khóa AES dài 32 byte, sinh bằng HKDF-SHA256 từ 32 byte khóa panel đã
  giải mã. Salt là hai nonce phiên đã giải mã, theo thứ tự
  `client_nonce || nonce`. Info là ASCII `Lumio Link v1 control`.
- Nonce GCM là `seq` của khung gửi, mã hóa thành số nguyên big-endian
  12 byte. AAD là ASCII `<cmd>.<field>`. Plaintext dùng UTF-8.
- Thay giá trị trường bằng `{"nonce":"…","ciphertext":"…"}`. Cả hai
  chuỗi dùng base64url bỏ padding. `ciphertext` gồm ciphertext nối với
  thẻ xác thực GCM dài 16 byte. Hai đầu xác thực khung trước khi xử lý.

Vector công khai để đối chiếu. Khóa panel là các byte `00` đến `1f`,
nonce client là `20` đến `2f`, nonce panel là `30` đến `3f`.
Với `seq=3`, AAD `set_pin.pin` và chuỗi UTF-8 `test` làm đầu vào
cho phép mã hóa, nhận nonce `AAAAAAAAAAAAAAAD` và ciphertext
`HRfo_E5V4YouvjEOzu-0Hcj-yn4`. Vector chỉ kiểm tra phép mã hóa.
