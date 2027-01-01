# Trợ lý giọng nói Lumio: cấu hình mẫu (PLAN-038)

Phần "não" mặc định cho trợ lý Gemini (khóa Google AI Studio). Nguồn: `custom_components/lumio_panel/voice_defaults.py` (`default_profile`, hợp đồng C-005).

## Mặc định

- **Tên gọi:** `Lumio` (vi và en). Quy tắc chứa `{name}`, được thay bằng tên khách đặt.
- **Quy tắc (prompt):** chỉ điều khiển thiết bị đã chia sẻ; trả lời tối đa 2 câu, không markdown; không bịa trạng thái, không chắc thì hỏi lại; hỏi phòng khi mơ hồ; xác nhận trước khi mở khoá hoặc tắt hết; không nói ra mật khẩu, PIN, khoá API.
- **Khôi phục mẫu:** `default_profile(lang)` trả `{name, language, prompt}` gốc; HA gọi qua `lumio_panel.configure_voice` với `reset: true`, hoặc mục **Lấy lại quy tắc mẫu của Lumio** ở trang trợ lý, phần **Cài đặt thêm**.

## Thực thể chia sẻ cho Assist

`suggested_exposed(hass)` gợi ý entity thuộc các domain: light, switch, fan, cover, climate, media_player, scene, script, sensor, binary_sensor, input_boolean, vacuum, humidifier, water_heater. Bỏ entity bị tắt, bị ẩn hoặc là entity chẩn đoán/cấu hình.

Khoá cửa, báo động và camera **không** chia sẻ mặc định; khách tự bật trong HA: *Cài đặt → Trợ lý giọng nói → Chia sẻ (Expose)*. Entity khai báo bằng YAML không có `unique_id` không nằm trong gợi ý.

## Câu mẫu

| Câu | Kết quả |
|---|---|
| "Bật đèn phòng khách" / "Turn on the living room light" | Điều khiển trực tiếp |
| "Nhiệt độ phòng ngủ bao nhiêu?" | Đọc cảm biến đã chia sẻ |
| "Tắt hết đèn" | Hỏi xác nhận rồi tắt |
| "Chào buổi sáng" | Blueprint `voice_good_morning.yaml` bật ngữ cảnh đã chọn |

## Blueprint `voice_good_morning.yaml`

Trigger `conversation` với danh sách câu tuỳ chọn (`[từ]` là tuỳ chọn), bật một `scene`/`script` rồi trả lời một câu. Câu trigger được xử lý trước khi gửi tới Gemini nên chạy nhanh và không tốn lượt gọi API.

## Hội thoại liên tục (PLAN-039)

- Quy tắc mẫu nhắc trợ lý nhớ thiết bị và phòng ở lượt trước ("tắt nó đi"), chỉ hỏi lại khi cần và kết thúc câu hỏi bằng "?" để panel nghe tiếp.
- Blueprint `voice_end_session.yaml`: khi người dùng nói "cảm ơn", "thôi", "xong rồi", "stop", "thank you"…, trợ lý đáp một câu ngắn ("Không có gì!") rồi gọi `lumio_panel.end_voice_session` (C-006) để panel đóng phiên, không mở mic lại. Chọn panel trong blueprint hoặc để trống cho mọi panel. Câu được xử lý tại chỗ, không gọi Gemini.
- Cú pháp câu: `(a|b)` là chọn một, `[từ]` là tuỳ chọn. Mỗi câu phải có ít nhất một từ bắt buộc.

## Câu lệnh tiếng Việt Bắc–Nam (PLAN-050 B19)

File `custom_sentences/vi/lumio_panel.yaml` thêm câu cho Assist cả kiểu Bắc và kiểu Nam. Chép vào `/config/custom_sentences/vi/` rồi khởi động lại HA.

| Việc | Kiểu Bắc | Kiểu Nam |
|---|---|---|
| Bật/tắt đèn | "bật đèn phòng khách nhé", "tắt hộ đèn bếp" | "mở đèn phòng khách nha", "tắt giùm đèn bếp" |
| Quạt | "bật quạt phòng ngủ" | "mở dùm cái quạt phòng ngủ đi" |
| Điều hoà | "bật điều hoà phòng ngủ", "để điều hoà 26 độ nhé" | "mở máy lạnh phòng ngủ", "chỉnh máy lạnh 25 độ" |
| Rèm | "hạ rèm phòng khách", "kéo rèm lên" | "đóng màn phòng khách", "kéo màn xuống" |
| Cảnh | "bật cảnh Đi ngủ" | "chạy ngữ cảnh Đi ngủ giùm" |
| Hỏi trạng thái | "đèn bếp đang bật không", "điều hoà thế nào" | "đèn bếp đang mở hông", "máy lạnh sao rồi" |

- Câu nào cũng phải có loại thiết bị (đèn, quạt, máy lạnh, rèm, cảnh). Vì vậy "mở ..." không bao giờ mở khoá cửa.
- "kéo rèm" không kèm "lên/xuống" là câu mơ hồ nên không có trong file; trợ lý Gemini sẽ hỏi lại.
