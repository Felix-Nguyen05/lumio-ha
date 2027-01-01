# Lumio Panel

Lumio Link connects a panel to Home Assistant over your local network. Each
panel appears as one device. You can adjust its backlight, send a notification,
monitor connection status, and check for app and Core updates.

Full reference (supported devices and functions, installation and configuration
parameters, data updates, use cases, examples, known limitations,
troubleshooting): [English](../../docs/reference.md) ·
[Tiếng Việt](../../docs/reference.vi.md).

## Install and pair

1. Use Home Assistant Core 2026.11.0 or later. Connect the panel or Lumio
   simulator to the same local network as Home Assistant.
2. Open [Lumio Panel in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Felix-Nguyen05&repository=lumio-ha&category=integration)
   as a Home Assistant administrator. To find it manually, open **Settings →
   Marketplace → Add from link** and enter `https://github.com/Felix-Nguyen05/lumio-ha`.
   Follow the GitHub device sign-in prompt if shown, select **Install**, and
   restart Home Assistant if requested.
3. On the panel, open **Pair with Home Assistant**. Scan the QR code, or open
   **Settings → Devices & services** in Home Assistant. If prompted, select
   the discovered panel and enter the six digits below its QR code. For a panel advertising
   the signed WebSocket mode, enter its pre-provisioned key when prompted.
4. If discovery misses a TLS panel, choose **Add integration → Lumio Panel**,
   enter the panel address and port (default `8766`), then enter the pairing
   code. Open the new device to try the backlight control.
5. Answer the two questions that follow: the room, and the voice assistant (it needs a
   free Google AI Studio key; you can skip it). Lumio sets up the rest and lists what
   works.

To get the **Lumio** dashboard, click **Add the Lumio page to the sidebar** at the end of
those questions. Or open [Dashboards](https://my.home-assistant.io/redirect/lovelace_dashboards/),
choose **Add dashboard**, then **Lumio** under **Community dashboards** (reload the
page if it is not listed). Or paste this in the raw configuration editor of a new
dashboard:

```yaml
strategy:
  type: custom:lumio
```

The theme is written to `/config/themes/lumio_panel.yaml`. Home Assistant reads it
through `themes: !include_dir_merge_named themes` under `frontend:` in
`configuration.yaml`, which the default configuration has. Without that line the Lumio
dashboard uses the same colours built into its cards.
Compatible panels expose appearance, screensaver, volume and sound effects
controls on their device page, alongside backlight and firmware updates.
Under **Administration**, admins can lock panel Settings and choose whether holding
the logo for five seconds and entering the PIN opens Settings. Other users see the
lock status. A dashboard created by release 0.5.16 or earlier keeps working; manage
it in **Settings → Dashboards**.
Each compatible panel receives its own non-admin HA API account after pairing.
Pairing again rotates its token. Deleting the entry revokes access even if the panel is offline.

## Connect via MQTT (optional)

MQTT is off by default on supported panels. Connect Home Assistant's built-in
**MQTT** integration to your existing broker and enable discovery. On the panel,
unlock **Settings → Connections → MQTT** with the PIN and enable MQTT. Enter
the broker host, port and credentials. Enable TLS if your broker uses it
(typically port **8883**) and enter the certificate's SHA-256 fingerprint if
it is self-signed. Match Home Assistant's discovery prefix (default
`homeassistant`), select **Test connection**, then find the panel under
**Settings → Devices & services → MQTT**.

| | Lumio Link | MQTT |
| --- | --- | --- |
| Setup | Install **Lumio Panel** and pair directly. | Connect the built-in **MQTT** integration and panel to the same broker. |
| Everyday use | Panel controls, sensors, notifications and the Lumio dashboard. | 14 discovered entities for sensors, everyday controls and notifications. |
| Pairing, administration and OTA | Use the paired connection for setup, Wi-Fi, PIN, kiosk, Settings access and firmware updates. | Limited to documented sensors and everyday controls. |

Lumio Link remains the primary connection. Both can be enabled on one panel.
[MQTT topics and examples](../../docs/mqtt.en.md)

## Actions

Choose a Lumio Panel device for `device_id` when calling an action in Home
Assistant. The selected panel must support the action.

| Action | Fields and behavior |
| --- | --- |
| `lumio_panel.speak` | Reads `message` (up to 500 characters) using offline speech. Optional `language` is `vi` (default) or `en`. The caller needs control permission on a panel entity. |
| `lumio_panel.set_settings_visible` | Admin only. Set `visible` to show or hide Settings. On supported panels, optional `escape` (default `true`) controls access by holding the logo for five seconds and entering the PIN. |
| `lumio_panel.set_kiosk` | Admin only. Set `enabled` to `true` to lock, or `false` to unlock temporarily for `minutes` (1–60, default 10). |
| `lumio_panel.set_simple_mode` | Admin only. Turn the simple (guest) screen on or off with `enabled`; optional `tiles` picks 4–6 lights, covers, climate, fans, switches, media players, scenes or scripts. Also available as the *Simple mode* switch on newer panels. |
| `lumio_panel.set_maintenance` | Admin only. `enabled: true` starts maintenance mode, with an optional `reason` (one line, up to 120 characters) and `until` (expected end, only shown); `enabled: false` ends it. The Settings PIN on the panel ends it, too. Also available as the *Maintenance mode* switch. |
| `lumio_panel.copy_settings` | Admin only. Copies the layout, theme colour, screensaver and wallpaper from `source_device_id` to up to 8 panels in `target_device_id`. `parts` picks what to copy. Only a preview by default; set `dry_run: false` to copy. Returns what became of each part, and why. |
| `lumio_panel.undo_copy` | Admin only. Returns one panel to its settings from before the last copy, within 7 days. If the panel was edited after the copy nothing changes, unless `force: true` is set. |
| `lumio_panel.reset_pin` | Admin only. Requires a new PIN to be set on the panel the next time Settings is opened. Only `device_id` is required. |
| `lumio_panel.set_screensaver` | Admin only. Sends `config`, a screensaver patch such as `{"preset": "photo"}` or `{"background": {"dim": 50}}`. Returns the new `revision`. |
| `lumio_panel.add_screensaver_image` | Admin only. Adds a local Media image (`media_content_id`) to the panel's photo library; optional `use` is `image` or `album`. |
| `lumio_panel.remove_screensaver_image` | Admin only. Removes `image_id` from the photo library. |
| `lumio_panel.set_wallpaper` | Admin only. Home screen wallpaper (panel 0.5.6+): `type` (`default`, `color`, `image`, `album`, `saver`), `color` `#RRGGBB`, `image`, `blur` 0-20, `dim` 0-80 %. Photos are always darkened at least 55 %. For per-page or day/night wallpapers, change the type from an automation. |
| `lumio_panel.add_wallpaper_image` | Admin only. Adds a local Media image (`media_content_id`), or an `image_id` uploaded to `/api/lumio_panel/wallpaper/<panel>`, to the wallpaper photos; optional `use` is `image` or `album`. |
| `lumio_panel.remove_wallpaper_image` | Admin only. Removes `image_id` from the wallpaper photos; with nothing left to show the wallpaper goes back to `default`. |

To change Wi-Fi or set a PIN, open **Settings → Devices & services → Lumio Panel
→ Configure** and select the corresponding form. Confirm Wi-Fi changes on
the panel within 30 seconds. The panel restores its previous network if it
cannot reconnect to Lumio Link within 90 seconds after switching.

## Remove a panel

Keep the panel online so Home Assistant can revoke its pairing. In **Settings
→ Devices & services → Lumio Panel**, open the menu next to the entry for
that panel, select **Delete** and confirm. If it was offline during removal,
clear the old pairing on the panel before pairing again. To uninstall the
integration software as well, remove its remaining entries, then remove
Lumio Panel from **Settings → Marketplace** and restart if prompted.

## Tiếng Việt

Lumio Link kết nối panel với Home Assistant qua mạng nội bộ. Mỗi panel xuất
hiện dưới dạng một thiết bị để bạn chỉnh đèn nền, gửi thông báo, xem tình
trạng kết nối, hoặc kiểm tra bản cập nhật ứng dụng và Core.

### Cài đặt và ghép nối

1. Dùng Home Assistant Core từ 2026.11.0 và kết nối panel hoặc bộ giả lập
   Lumio vào cùng mạng nội bộ với Home Assistant.
2. Đăng nhập Home Assistant bằng tài khoản quản trị rồi mở
   [Lumio Panel trong Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Felix-Nguyen05&repository=lumio-ha&category=integration).
   Bạn cũng có thể mở **Cài đặt → Marketplace → Add from link** và nhập
   `https://github.com/Felix-Nguyen05/lumio-ha`. Làm theo hướng dẫn kết nối GitHub bằng mã thiết
   bị nếu được hỏi, chọn **Cài đặt** rồi khởi động lại nếu có yêu cầu.
3. Trên panel, mở **Ghép với Home Assistant**. Quét QR hoặc mở **Cài đặt →
   Thiết bị & dịch vụ** trong Home Assistant. Nếu được hỏi, chọn panel vừa
   được phát hiện rồi nhập sáu chữ số dưới QR. Với panel quảng bá chế độ WebSocket
   có ký, nhập khóa đã cấp trước cho panel khi được hỏi.
4. Nếu Home Assistant chưa phát hiện panel dùng TLS, chọn **Thêm tích hợp →
   Lumio Panel**, nhập địa chỉ và cổng của panel (mặc định `8766`), sau đó
   nhập mã ghép. Mở thiết bị vừa thêm để thử chỉnh đèn nền.
5. Trả lời hai câu hỏi tiếp theo: phòng đặt panel và trợ lý giọng nói (cần khóa Google
   AI Studio miễn phí, bỏ qua được). Lumio tự làm phần còn lại rồi liệt kê phần nào đã
   chạy.

Để có dashboard **Lumio**, bấm **Thêm trang Lumio vào thanh bên** ở cuối phần hỏi đó.
Hoặc mở [trang Dashboard](https://my.home-assistant.io/redirect/lovelace_dashboards/),
chọn **Thêm bảng điều khiển** (Add dashboard), rồi chọn **Lumio** ở nhóm **Bảng điều
khiển cộng đồng** (Community dashboards); chưa thấy thì tải lại trang. Hoặc chọn
**Bảng điều khiển mới từ đầu** và dán vào trình soạn thảo cấu hình thô:

```yaml
strategy:
  type: custom:lumio
```

Panel tương thích có các điều khiển giao diện, màn chờ, âm lượng và hiệu ứng âm thanh
trên trang thiết bị, cùng điều khiển đèn nền và cập nhật phần mềm.
Theme được ghi vào `/config/themes/lumio_panel.yaml`; Home Assistant đọc tệp này qua
dòng `themes: !include_dir_merge_named themes` dưới `frontend:` trong
`configuration.yaml` (cấu hình mặc định đã có). Thiếu dòng đó, dashboard Lumio dùng
đúng bộ màu ấy có sẵn trong các thẻ.
Trong **Quản trị**, quản trị viên có thể khóa Cài đặt trên panel và chọn có cho
phép mở bằng cách giữ logo 5 giây rồi nhập PIN. Người dùng thường thấy trạng
thái khóa. Dashboard do bản 0.5.16 trở về trước tạo vẫn chạy; quản lý nó trong
**Cài đặt → Dashboard**.
Mỗi panel hỗ trợ được cấp một tài khoản API HA riêng với quyền người dùng thường.
Ghép lại sẽ thay token. Xóa mục tích hợp sẽ thu hồi quyền kể cả khi panel ngoại tuyến.

### Kết nối qua MQTT (tùy chọn)

MQTT mặc định tắt trên panel hỗ trợ tính năng này. Kết nối tích hợp **MQTT**
có sẵn của Home Assistant với broker và bật tự phát hiện. Trên panel, nhập
PIN để mở **Cài đặt → Kết nối → MQTT** rồi bật MQTT. Nhập host, cổng và
thông tin đăng nhập broker. Bật TLS nếu broker dùng TLS (thường là cổng
**8883**) và nhập fingerprint SHA-256 nếu chứng chỉ tự ký. Đặt prefix
discovery giống Home Assistant (mặc định `homeassistant`), chọn **Kiểm tra
kết nối**, rồi tìm panel trong **Cài đặt → Thiết bị & dịch vụ → MQTT**.

| | Lumio Link | MQTT |
| --- | --- | --- |
| Thiết lập | Cài **Lumio Panel** và ghép trực tiếp. | Kết nối tích hợp **MQTT** có sẵn và panel với cùng một broker. |
| Sử dụng hằng ngày | Điều khiển panel, đọc cảm biến, gửi thông báo và dùng dashboard Lumio. | Tự phát hiện 14 thực thể cảm biến, điều khiển và thông báo. |
| Ghép nối, quản trị và OTA | Dùng kết nối đã ghép để thiết lập, quản lý Wi-Fi, PIN, kiosk, quyền mở Cài đặt và cập nhật firmware. | Giới hạn ở các cảm biến và lệnh điều khiển hằng ngày đã công bố. |

Lumio Link vẫn là kết nối chính. Một panel có thể bật cả hai kết nối.
[Topic và lệnh MQTT mẫu](../../docs/mqtt.md)

### Hành động

Chọn thiết bị Lumio Panel cho trường `device_id` khi gọi hành động trong
Home Assistant. Thiết bị đã chọn phải hỗ trợ hành động tương ứng.

| Hành động | Trường và cách hoạt động |
| --- | --- |
| `lumio_panel.speak` | Đọc `message` (tối đa 500 ký tự) bằng giọng ngoại tuyến. `language` tùy chọn nhận `vi` (mặc định) hoặc `en`. Người gọi cần quyền điều khiển một entity của panel. |
| `lumio_panel.set_settings_visible` | Dành cho quản trị viên. Dùng `visible` để hiện hoặc ẩn Cài đặt. Với panel hỗ trợ, `escape` tùy chọn (mặc định `true`) cho phép mở Cài đặt bằng cách giữ logo 5 giây rồi nhập PIN. |
| `lumio_panel.set_kiosk` | Dành cho quản trị viên. Đặt `enabled` thành `true` để khóa hoặc `false` để mở tạm trong `minutes` (1–60 phút, mặc định 10). |
| `lumio_panel.set_simple_mode` | Dành cho quản trị viên. Bật hoặc tắt màn hình đơn giản (khách) bằng `enabled`; `tiles` (tùy chọn) chọn 4–6 đèn, rèm, điều hòa, quạt, công tắc, trình phát media, ngữ cảnh hoặc script. Panel mới có thêm công tắc *Chế độ đơn giản*. |
| `lumio_panel.set_maintenance` | Dành cho quản trị viên. Bật chế độ bảo trì bằng `enabled: true`, kèm `reason` (một dòng, tối đa 120 ký tự) và `until` (giờ dự kiến xong, chỉ để hiện) nếu muốn; `enabled: false` để tắt. Mã PIN Cài đặt trên màn cũng tắt được. Có thêm công tắc *Chế độ bảo trì*. |
| `lumio_panel.copy_settings` | Dành cho quản trị viên. Chép bố cục, màu chủ đề, màn chờ và hình nền từ `source_device_id` sang tối đa 8 màn trong `target_device_id`. `parts` chọn phần cần chép. Mặc định chỉ xem trước; đặt `dry_run: false` để chép thật. Trả về từng phần được chép hay không và vì sao. |
| `lumio_panel.undo_copy` | Dành cho quản trị viên. Đưa một màn về như trước lần chép gần nhất, trong 7 ngày. Màn đã được sửa sau khi chép thì không đổi gì, trừ khi đặt `force: true`. |
| `lumio_panel.reset_pin` | Dành cho quản trị viên. Yêu cầu đặt PIN mới tại panel ở lần mở Cài đặt kế tiếp. Chỉ cần `device_id`. |
| `lumio_panel.set_screensaver` | Dành cho quản trị viên. Gửi `config`, phần thiết lập màn chờ cần đổi, ví dụ `{"preset": "photo"}` hoặc `{"background": {"dim": 50}}`. Trả `revision` mới. |
| `lumio_panel.add_screensaver_image` | Dành cho quản trị viên. Thêm ảnh Media cục bộ (`media_content_id`) vào thư viện ảnh của panel; `use` tùy chọn là `image` hoặc `album`. |
| `lumio_panel.remove_screensaver_image` | Dành cho quản trị viên. Bỏ `image_id` khỏi thư viện ảnh. |
| `lumio_panel.set_wallpaper` | Dành cho quản trị viên. Hình nền màn chính (panel 0.5.6 trở lên): `type` (`default`, `color`, `image`, `album`, `saver`), `color` `#RRGGBB`, `image`, `blur` 0–20, `dim` 0–80 %. Ảnh luôn được làm tối ít nhất 55 %. Muốn nền theo trang hay ngày/đêm thì đổi kiểu bằng automation. |
| `lumio_panel.add_wallpaper_image` | Dành cho quản trị viên. Thêm ảnh Media cục bộ (`media_content_id`), hoặc `image_id` đã tải lên `/api/lumio_panel/wallpaper/<panel>`, vào ảnh hình nền; `use` tùy chọn là `image` hoặc `album`. |
| `lumio_panel.remove_wallpaper_image` | Dành cho quản trị viên. Bỏ `image_id` khỏi ảnh hình nền; hết ảnh để hiện thì hình nền về `default`. |

Để đổi Wi-Fi hoặc đặt PIN, mở **Cài đặt → Thiết bị & dịch vụ → Lumio Panel
→ Cấu hình** rồi chọn biểu mẫu tương ứng. Xác nhận đổi Wi-Fi trên panel
trong 30 giây. Panel khôi phục mạng cũ nếu không kết nối lại được với
Lumio Link trong 90 giây kể từ khi đổi mạng.

### Gỡ panel

Giữ panel trực tuyến để Home Assistant có thể hủy ghép nối. Trong **Cài đặt
→ Thiết bị & dịch vụ → Lumio Panel**, mở menu cạnh mục của panel cần gỡ, chọn
**Xóa** và xác nhận. Nếu lúc gỡ panel đang ngoại tuyến, hãy xóa ghép nối cũ
trên panel trước khi ghép lại. Để gỡ cả phần mềm tích hợp, xóa các mục panel
còn lại, sau đó gỡ Lumio Panel trong **Cài đặt → Marketplace** và khởi động
lại nếu được yêu cầu.
