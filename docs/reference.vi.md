# Tham chiếu Lumio Panel

Tiếng Anh: [reference.md](reference.md). Cách cài và ghép nối nằm trong [README](../README.vi.md).

## Thiết bị hỗ trợ

- Panel Lumio: phần cứng Sunmi V1s (bo J2 và J3) chạy ROM Lumio cùng app Lumio và Lumio Core. Mỗi config entry ghép một panel.
- Bộ giả lập Lumio trong `simulator/` hoạt động như một panel để thử trên PC.
- Panel có app Lumio cũ (chỉ Lumio Link v1) vẫn ghép nối và báo trạng thái nhưng không có điều khiển. Home Assistant hiện mục sửa chữa cho tới khi cập nhật app.

Không hỗ trợ máy tính bảng, điện thoại Android khác hay trình duyệt kiosk.

## Chức năng hỗ trợ

| Nền tảng | Thực thể | Ghi chú |
| --- | --- | --- |
| Đèn | Đèn nền | Bật, tắt, độ sáng. |
| Cảm biến | Màn hình, pin, tín hiệu Wi-Fi (mặc định tắt), mạng Wi-Fi, lần khởi động, nhiệt độ vùng, nguồn điện, điện áp nguồn | Pin chỉ có với pin thật; nguồn điện và điện áp khi panel có báo. |
| Cảm biến nhị phân | Chuyển động, quá nhiệt, hiện Cài đặt, thoát Cài đặt, đã đặt PIN, chờ đặt lại PIN, khóa kiosk | Mục chẩn đoán nằm trong nhóm chẩn đoán. |
| Nút | Đánh thức, khởi động lại app, khởi động lại panel | |
| Thông báo | Thông báo trên panel | Tiêu đề và nội dung. |
| Trình phát media | Loa panel | TTS và âm thanh từ nguồn media của Home Assistant. |
| Camera | Camera panel | Ảnh chụp qua Lumio Link; điều khiển bằng công tắc, chọn chế độ và số khung hình. |
| Danh sách chọn | Chủ đề, chủ đề màn chờ, bố cục, kiểu bố cục, mật độ, trang mặc định, chế độ camera | |
| Công tắc | Màn chờ, hiệu ứng âm thanh, camera, gửi số liệu sử dụng định kỳ, gửi báo cáo lỗi từng lần | |
| Giá trị số | Âm lượng, thời gian chờ màn chờ, số khung hình camera | |
| Cập nhật | App Lumio, Lumio Core, ROM Lumio | Kênh ổn định hoặc beta, mirror công khai hoặc kho riêng. |
| Sự kiện | Chạm trên panel | Chạm thẻ, bật cảnh, giữ để mở khóa, đổi trang. |

Hành động, device trigger, condition và device action có trong [automation.md](automation.md). Thiết lập trợ lý giọng nói có trong [automation-voice.md](automation-voice.md).

## Thông số khi cài đặt

| Ô | Ý nghĩa |
| --- | --- |
| Panel | Panel tìm thấy qua zeroconf (`_lumio-panel._tcp`). Chọn không để tự nhập địa chỉ. |
| Máy chủ | IP hoặc tên máy của panel, ví dụ `192.0.2.57`. |
| Cổng | Cổng Lumio Link, mặc định `8766`. |
| Mã | Mã ghép 6 số hoặc QR trên panel. Mã hết hạn sau ít phút. |
| Khóa | Chỉ dùng cho panel được cấp khóa trước. Để trống khi dùng mã. |

**Cấu hình lại** đổi máy chủ và cổng của cùng panel. **Ghép nối lại** (xác thực lại) hỏi mã mới khi panel không còn nhận thông tin đã lưu.

## Thông số cấu hình

Mở **Cài đặt › Thiết bị & dịch vụ › Lumio Panel › Cấu hình**.

| Bước | Thông số |
| --- | --- |
| Nguồn cập nhật | Kênh phát hành (ổn định hoặc beta). Token GitHub chỉ đọc cho kho riêng; để trống dùng mirror công khai. |
| Đặt PIN panel | 4 đến 8 số để mở Cài đặt trên panel. |
| Cấu hình Wi-Fi | Tên mạng, bảo mật (WPA, mở, WEP), mật khẩu, mạng ẩn. Panel hỏi xác nhận và quay lại mạng cũ nếu mạng mới lỗi. |
| Dashboard Lumio | Hiện hoặc tạo lại dashboard `/lumio`. |
| Trợ lý giọng nói Lumio | Khóa API Google, tên trợ lý, quy tắc, ngôn ngữ (vi hoặc en), giọng nhanh hoặc tự nhiên. |
| Trợ lý nâng cao | Tên giọng tự nhiên, gói giọng offline, hội thoại nối tiếp và thời gian chờ, độ im lặng kết thúc câu, số lượt tối đa, thời gian nhớ hội thoại, tiếng báo, câu đánh thức. |
| Bảo mật · báo động | Mã báo động lưu sẵn cho `alarm_disarm`, hoặc xóa để panel luôn hỏi mã. |
| Tiền điện (EVN) | Cảm biến điện năng (kWh), bậc giá sinh hoạt EVN dạng `giới hạn:giá` (đồng/kWh chưa VAT), VAT %. Panel có hỗ trợ nhận điện năng 24 giờ / 30 ngày và tiền điện tháng này. |

Pipeline giọng nói (nhận giọng Google AI, đọc giọng Piper `vi_VN-vais1000-medium` cục bộ): xem [voice-local.vi.md](voice-local.vi.md).

Chu kỳ cập nhật không chỉnh được.

## Cập nhật dữ liệu

- Panel đẩy trạng thái qua Lumio Link (WebSocket trên TLS, `local_push`). Home Assistant ping mỗi 15 giây và kết nối lại sau 1, 2, 5, 10, rồi mỗi 15 giây.
- Thực thể báo không khả dụng khi mất kết nối và tự trở lại khi kết nối lại. Home Assistant ghi log một lần khi mất và một lần khi có lại.
- Bản firmware được kiểm mỗi 6 giờ và khi đổi tùy chọn kênh. Gói tải về được kiểm chữ ký và SHA-256 trước khi panel cài.
- Số tổng ẩn danh theo ngày, chỉ khi chủ panel đã đồng ý trên panel, được thu mỗi giờ.

## Tình huống sử dụng

- Mỗi phòng một panel gắn tường với dashboard `/lumio`, đèn, cảnh và camera.
- Chuông cửa hoặc báo động: hiện camera trên mọi panel và đọc cảnh báo (`show_camera`, blueprint "báo động kích hoạt").
- Chế độ đêm: giảm đèn nền, bật màn chờ khi đi ngủ, đánh thức màn khi có chuyển động.
- Trợ lý giọng nói tiếng Việt hoặc tiếng Anh với câu đánh thức "Okay Lumio".
- Bảo trì nhiều panel: cài cập nhật app, Core và ROM từ Home Assistant, sao lưu và khôi phục cài đặt panel.

## Ví dụ

Đánh thức màn và báo khi có người bấm chuông:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.front_door_ding
    to: "on"
actions:
  - action: button.press
    target:
      entity_id: button.living_room_panel_wake
  - action: lumio_panel.show_camera
    data:
      device_id: 0123456789abcdef0123456789abcdef  # device ID của panel
      entity_id: camera.front_door
  - action: tts.speak
    target:
      entity_id: tts.google_translate_vi_com
    data:
      media_player_entity_id: media_player.living_room_panel_speaker
      message: "Có người bấm chuông cửa"
```

Chạy script khi chạm thẻ trên panel, dùng thực thể sự kiện:

```yaml
triggers:
  - trigger: state
    entity_id: event.living_room_panel_panel_touch
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'card_tapped' }}"
actions:
  - action: script.movie_mode
```

Thêm ví dụ và bốn blueprint kèm sẵn trong [automation.md](automation.md).

## Giới hạn đã biết

- Chỉ chạy trong mạng nội bộ. Home Assistant và panel phải kết nối trực tiếp; không có máy chủ trung gian trên cloud.
- Tự phát hiện cần mDNS giữa panel và Home Assistant. Một số router và cầu mạng máy ảo chặn mDNS (máy ảo Home Assistant nối mạng qua macvtap cần bật `trustGuestRxFilters` cho card mạng); xem [troubleshooting.md](troubleshooting.md). Luôn thêm được panel bằng địa chỉ.
- Panel cần địa chỉ Home Assistant nội bộ (Cài đặt › Hệ thống › Mạng) để gọi ngược lại.
- Camera dựa trên ảnh chụp, không phải luồng RTSP liên tục.
- Trợ lý giọng nói cần khóa API Google cho giọng cloud. Gói giọng offline chỉ dùng để đọc câu trả lời.
- Điều khiển phụ thuộc phiên bản app Lumio. App cũ hiện mục sửa chữa và chỉ có thực thể cơ bản.
- Panel nạp lại có danh tính mới; ghép lại sẽ đề nghị thay entry cũ để giữ entity ID.

## Khắc phục sự cố

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tự phát hiện panel | Thêm bằng địa chỉ. Kiểm multicast trên router hoặc cầu mạng máy ảo ([troubleshooting.md](troubleshooting.md)). |
| Mục sửa chữa "panel khác trả lời" | Router đã cấp địa chỉ mới cho panel. Đọc địa chỉ ở Cài đặt › Thông tin trên panel rồi dùng **Cấu hình lại**. |
| Mã ghép bị từ chối | Mã hết hạn nhanh. Mở lại màn ghép trên panel và nhập mã mới. |
| Thực thể không khả dụng | Panel tắt, ngủ mất Wi-Fi hoặc ở mạng khác. Tự trở lại khi kết nối lại. Sau 30 phút có mục sửa chữa mời gửi báo cáo. |
| Mục "App panel quá cũ" | Cài bản cập nhật app Lumio từ thực thể cập nhật của panel. |
| Mục "GitHub từ chối token" | Tạo token chỉ đọc mới và nhập ở **Cấu hình › Nguồn cập nhật**, hoặc xóa để dùng mirror công khai. |
| Cập nhật lỗi hoặc bị hoàn tác | Xem kết quả lần cuối của thực thể cập nhật; panel giữ bản cũ. Gửi báo cáo từ mục sửa chữa hoặc tab Phản hồi. |
| Chẩn đoán | **Tải xuống chẩn đoán** ở trang thiết bị. Thông tin đăng nhập và dữ liệu cá nhân đã được xóa. |

## Tác giả

© 2026 Felix Nguyễn (Nguyễn Tiến Thành) · [felixnguyen.tech](https://felixnguyen.tech/gioi-thieu/). Giấy phép Apache-2.0, xem [LICENSE](../LICENSE) và [NOTICE](../NOTICE).
