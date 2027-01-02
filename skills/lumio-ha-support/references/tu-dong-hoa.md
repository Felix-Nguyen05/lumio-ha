# Tự động hóa với màn Lumio: bản mẫu, hành động, ví dụ

Mở tệp này khi: khách muốn nhà tự làm việc gì đó, hỏi blueprint có sẵn, cần tên hành động `lumio_panel.*`.

## Nguyên tắc

- Hỏi rõ bốn điều: khi nào, điều kiện gì, làm gì, khi nào thì thôi. Viết lại một câu cho khách xác nhận rồi mới tạo.
- Ưu tiên bản mẫu có sẵn, rồi tới trình tạo tự động hóa. Dùng `entity_id` hoặc khu vực, hạn chế template.
- Đèn theo chuyển động dùng chế độ `restart`.
- Thiết bị nguy hiểm khi bật vắng người (bếp, lò sưởi, bơm, cổng, khóa): chỉ tự **tắt** hoặc **khóa**, không tự bật hay mở.
- Tạo xong thì chạy thử với khách, rồi cho biết chỗ tắt nó.

`design` có sẵn gợi ý tự động hóa theo thiết bị của từng phòng, khách tích chọn là tạo. `undo` gỡ được.

## Bản mẫu (blueprint) đi kèm Lumio

Cài đặt › Tự động hóa và cảnh › Bản thiết kế. Lumio chép sẵn khi Home Assistant khởi động.

| Tệp | Việc | Cần |
|---|---|---|
| `night_hours.yaml` | Giờ đêm giảm sáng rồi tắt màn, sáng bật lại | |
| `presence_wake.yaml` | Có người trước màn thì sáng | Camera của màn |
| `door_open_banner.yaml` | Cửa mở quá N phút thì báo | Cảm biến cửa |
| `alarm_triggered.yaml` | Báo động kêu: báo khẩn, sáng màn, mở camera, đọc thông báo | `alarm_control_panel` |
| `away_all_off.yaml` | Không còn ai ở nhà thì tắt đèn, công tắc các phòng đã chọn | Người dùng có định vị |
| `auto_update.yaml` | Tự cập nhật tiện ích ban đêm | Cài qua Marketplace |
| `screensaver_context.yaml` | Đổi kiểu màn chờ theo một thực thể | |
| `voice_good_morning.yaml` | Nói "chào buổi sáng" thì chạy một cảnh | Trợ lý giọng nói |
| `voice_end_session.yaml` | Nói "cảm ơn", "thôi" thì kết thúc trò chuyện | Trợ lý giọng nói |

## Trigger và điều kiện của màn

Trong trình tạo tự động hóa chọn **Thiết bị › màn Lumio**.
- Trigger: có người / không còn người, vào / thoát màn chờ, chạm thẻ, chạy ngữ cảnh, giữ mở khóa, đổi trang, sai mã PIN, quá nhiệt, đã cài cập nhật, đã khôi phục bản cũ.
- Điều kiện: có người, đang ở màn chờ, đang khóa kiosk, đang quá nhiệt.
- Hành động: gửi thông báo, cảnh báo khẩn, bật màn, tắt màn, mở trang, đọc thông báo, đổi kiểu màn chờ.

## Mọi hành động `lumio_panel.*`

Hầu hết chỉ tài khoản quản trị gọi được; tự động hóa thì luôn gọi được. Tài khoản thường chỉ gọi được `speak`, `broadcast`, `send_notification`, `show_camera`. Gần như hành động nào cũng nhận màn qua `device_id`.

| Hành động | Việc |
|---|---|
| `send_notification` | Thông báo, có `title`, `message`, `priority`, `tag` |
| `speak` | Đọc một câu (`message`, `language`) |
| `broadcast` | Báo cho cả nhà: hiện chữ lớn và đọc to (`message` tối đa 200 ký tự; bỏ trống màn là mọi màn). Tiện ích 0.9.0 |
| `show_camera` | Bật màn và mở camera (`entity_id`) |
| `set_layout` | Đặt bố cục trang |
| `set_card_tap` | Thẻ nào chạm thì mở trang lớn. Ổ cắm, công tắc không mở thì chạm là bật tắt (ứng dụng 1.2.2) |
| `set_simple_mode` | Chế độ đơn giản 4 tới 6 ô |
| `set_screensaver`, `add_screensaver_image`, `remove_screensaver_image` | Màn chờ và ảnh |
| `set_wallpaper`, `add_wallpaper_image`, `remove_wallpaper_image` | Hình nền màn chính |
| `set_maintenance` | Khóa màn khi sửa chữa |
| `set_settings_visible`, `set_edit_visible`, `set_kiosk`, `reset_pin` | Khóa và quyền trên màn |
| `backup_config`, `restore_config` | Lưu và khôi phục cài đặt màn |
| `copy_settings`, `undo_copy` | Chép cài đặt sang màn khác |
| `configure_voice`, `end_voice_session` | Trợ lý giọng nói |
| `alarm_disarm` | Tắt báo động bằng mã đã lưu |
| `install_rom`, `set_channel`, `reboot` | Cập nhật, khởi động lại màn. `reboot` cần ứng dụng 1.2.2; màn từ chối trong 5 phút đầu sau khi bật, lúc đang cập nhật hay báo động |
| `save_template`, `delete_template`, `reorder_templates` | Mẫu màu đèn dùng chung |
| `send_feedback`, `delete_analytics_data` | Phản hồi, xóa số liệu |

Trường đầy đủ: Công cụ › Hành động trong Home Assistant.

## Ví dụ: có người bấm chuông

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.chuong_cua
    to: "on"
actions:
  - action: lumio_panel.show_camera
    data:
      device_id: <mã thiết bị của màn>
      entity_id: camera.cua_truoc
  - action: lumio_panel.speak
    data:
      device_id: <mã thiết bị của màn>
      message: "Có người bấm chuông cửa"
mode: single
```

Mã thiết bị của màn: chọn bằng ô **Thiết bị** trong trình sửa rồi xem YAML.

## Ví dụ: máy giặt xong thì báo cả nhà

Ổ cắm đo điện của máy giặt về gần 0 W trong 3 phút. Cần tiện ích 0.9.0.

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.may_giat_cong_suat
    below: 5
    for: "00:03:00"
actions:
  - action: lumio_panel.broadcast
    data:
      message: Máy giặt xong rồi
mode: single
```

## Ngữ cảnh trên màn

Trang Ngữ cảnh của màn lấy `scene.*` và `script.*`. Muốn chỉ hiện vài cái: gắn nhãn `lumio` cho chúng. Có một cái mang nhãn là các cái khác ẩn.

## Tự động hóa không chạy

Mở nó › **Dấu vết** để xem dừng ở bước nào. Hay gặp: điều kiện thời gian, thiết bị `unavailable`, đặt sai trạng thái `on`/`open`, tự động hóa đang tắt, chế độ `single` đang bận.
