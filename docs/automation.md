# Tự động hóa với Lumio Panel

Hợp đồng kỹ thuật: [automation-contract.md](automation-contract.md). Mọi tính năng mới tự bật khi panel báo hỗ trợ; panel cũ vẫn chạy phần cơ bản.

## Thông báo

- `notify.<panel>_message_on_the_panel` (`notify.send_message`): thông báo thường, mọi panel. Màn ghép từ 0.6.0 trở về trước giữ `notify.<panel>_notification`.
- `lumio_panel.send_notification`: thêm `priority` và `tag`.
  - `priority: critical`: banner đỏ, không tự ẩn, **luôn kêu**, kể cả trong giờ đêm. Panel chưa hỗ trợ sẽ báo lỗi chứ không lặng lẽ hạ xuống mức thường.
  - `priority: silent`: không banner, không kêu, chỉ vào danh sách thông báo (bảng kéo xuống). Panel cũ hiện như thông báo thường.
  - `tag`: cùng nhãn thì thay thông báo cũ (ví dụ `door.front`). Panel cũ bỏ qua nhãn.
  - Thông báo thường im lặng trong giờ đêm của panel. Hàng đợi tối đa 3, trùng nội dung thì gộp.

```yaml
action: lumio_panel.send_notification
data:
  device_id: 0123456789abcdef
  title: Cửa trước
  message: Đang mở 5 phút
  priority: critical
  tag: door.front
```

## Trigger, điều kiện, hành động theo thiết bị

Trong trình tạo automation, chọn **Thiết bị → panel Lumio**.

| Loại | Mục | Ghi chú |
|---|---|---|
| Trigger | Có người / Không còn người | Theo cảm biến chuyển động camera của panel |
| Trigger | Vào / Thoát màn chờ | Theo cảm biến `screen` |
| Trigger | Chạm thẻ, Chạy ngữ cảnh, Giữ mở khoá, Đổi trang | Cần app hỗ trợ `panel_events_v2`. Lọc theo `entity_id` hoặc `page` |
| Trigger | Sai mã PIN, Quá nhiệt, Đã cài cập nhật, Đã khôi phục bản cũ | Mọi panel |
| Điều kiện | Có người, Đang ở màn chờ, Đang khoá kiosk, Đang quá nhiệt | |
| Hành động | Gửi thông báo, Cảnh báo khẩn, Bật màn, Tắt màn, Mở trang, Đọc thông báo | Cảnh báo khẩn và Mở trang chỉ hiện khi panel hỗ trợ. Trang: `home`, `scenes` hoặc `area_id` của khu vực HA (vd. `phong_khach`) |
| Hành động | Đổi kiểu màn chờ | Chỉ hiện khi panel hỗ trợ màn chờ tùy biến (cap `saver_config`). Chọn `scene`, `classic`, `photo`, `minimal` hoặc `dashboard`; `photo` cần thư viện có ảnh |

## Blueprint mẫu

Chép thư mục `blueprints/automation/lumio_panel/` vào `config/blueprints/automation/`, hoặc nhập từng file bằng URL `source_url` trong file.

| File | Việc |
|---|---|
| `night_hours.yaml` | Vào giờ đêm thì giảm sáng, sau đó tắt màn; sáng thì bật lại |
| `presence_wake.yaml` | Có người trước panel thì bật màn (tuỳ chọn khung giờ) |
| `door_open_banner.yaml` | Cửa mở quá N phút thì hiện banner, thường hoặc khẩn |
| `alarm_triggered.yaml` | Báo động chuyển `triggered` thì mọi panel đã chọn: cảnh báo khẩn (banner đỏ, luôn kêu), bật màn, mở camera cửa (tuỳ chọn, `lumio_panel.show_camera`), đọc thông báo. Bước panel không hỗ trợ được bỏ qua |
| `away_all_off.yaml` | Không còn ai ở nhà (`zone.home` = 0) thì tắt đèn, công tắc ở các khu vực đã chọn và báo panel |
| `auto_update.yaml` | Tới giờ chạy (mặc định 03:00) mà thực thể cập nhật tiện ích (thường `update.lumio_panel`, cần cài qua Marketplace) đang báo bản mới thì cài, chờ tối đa 15 phút, khởi động lại Home Assistant nếu bật rồi báo bản đã cài khi Home Assistant lên lại (không khởi động lại thì báo ngay bản cũ → mới). Cài lỗi hoặc quá hạn: chỉ thông báo, không khởi động lại. Báo lỗi kèm lý do ngắn (lỗi khi cài / quá thời gian chờ). Không chạy khi đang sao lưu/khôi phục (cảm biến Backup Manager state) hoặc đang cài bản cập nhật khác |
| `screensaver_context.yaml` | Đổi kiểu màn chờ theo một thực thể: bật (hoặc có người ở nhà) dùng một kiểu, tắt dùng kiểu khác. Theo giờ thì chọn helper **Lịch** (`schedule`). Ví dụ có khách thì `photo`, đi ngủ thì `minimal`. Thực thể `unavailable`/`unknown`, chỉ đổi thuộc tính (vd. GPS) hoặc panel đang mất kết nối thì giữ nguyên. Mặc định khi bật là `classic`; `photo` cần ít nhất 1 ảnh |

### Action màn chờ (quản trị)

- `lumio_panel.set_screensaver` (`device_id`, `config`, `clock_style`): gửi một patch C-019, ví dụ `{"preset": "photo"}` hoặc `{"background": {"dim": 50}}`. `clock_style` (`digital`, `analog`, `solar`, `lunar`, `bold`) đổi mặt đồng hồ; panel chưa hỗ trợ trả `unsupported`. Không nêu `revision` thì HA tự điền bản đang có. Trả `{"revision": n}`.
- `lumio_panel.add_screensaver_image` (`device_id`, `media_content_id`, tùy chọn `use`: `image` hoặc `album`): lấy ảnh từ Media cục bộ của HA, chuẩn hóa (JPEG ≤ 600 KB, vừa 1280×720, bỏ metadata), lưu và thêm vào thư viện ảnh của panel. Trả `{"id", "revision"}`.
- `lumio_panel.remove_screensaver_image` (`device_id`, `image_id`): bỏ ảnh khỏi thư viện; hết ảnh thì nền về màu.
- Lỗi thường gặp: `panel_offline` (panel mất kết nối), `saver_stale` (vừa có người sửa trên panel: đọc lại rồi làm lại), `unsupported` (panel chưa cập nhật), `library_full` (24 ảnh, không kể ảnh chỉ giữ cho bản sao lưu), `too_large`, `unsupported_type`.

## Ngữ cảnh

Trang **Ngữ cảnh** của panel lấy `scene.*` và `script.*` từ HA.

- Gắn nhãn HA tên **`lumio`** cho ngữ cảnh muốn hiện. Khi có ít nhất một entity mang nhãn, panel chỉ hiện các entity đó, xếp theo tên. Chưa gắn nhãn nào thì panel hiện như cũ.
- Muốn biết người dùng chạy ngữ cảnh nào từ panel, dùng trigger **Chạy ngữ cảnh**. Không nên dùng trigger trạng thái của `scene.*` vì nó không cho biết ai bấm.
- Cần app hỗ trợ lọc nhãn (đề xuất P-3). Trên panel chưa cập nhật, nhãn không có tác dụng.

## Sao lưu cấu hình panel (T-139)

- Panel tự đẩy bản sao lưu (bố cục, cài đặt không bí mật) lên HA tại `config/lumio_panel/backups/<panel>.json`.
- `lumio_panel.backup_config`: yêu cầu panel sao lưu ngay, trả `saved_at`.
- `lumio_panel.restore_config`: panel tải bản sao lưu từ HA và áp dụng, trả `restored` (số mục). Chưa có bản sao lưu → lỗi `backup_missing`.
- HA giữ hai bản sao lưu gần nhất có nội dung khác nhau. Lỡ sao lưu nhầm thì gọi `lumio_panel.restore_config` với `previous: true` để khôi phục bản ngay trước bản mới nhất. Hai bản sẽ đổi chỗ: gọi lại với `previous: true` thì về bản vừa thay. Đang chạy mà gọi thêm → lỗi `busy`. Chỉ có một bản → lỗi `backup_previous_missing`, bản đó giữ nguyên.
- Ngoài hai bản này, HA còn tự giữ bản lưu theo ngày, có tệp tải về và khớp lại thiết bị khi đổi máy hoặc đổi Home Assistant: trang Màn Lumio, mục Sao lưu (C-060).
- Panel khôi phục xong thì HA hiện một thông báo có giờ sao lưu của bản vừa khôi phục. Bản lưu từ trước khi HA ghi giờ thì thông báo không có giờ.
- Cả hai cần quyền quản trị và panel hỗ trợ (`backup_now`/`restore_backup`).
