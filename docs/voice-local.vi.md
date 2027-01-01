# Giọng nói cho Lumio: nhận giọng Google AI + đọc giọng Piper cục bộ

English: [voice-local.md](voice-local.md).

Pipeline giọng nói của Lumio dùng **nhận giọng (STT) Google AI** và **đọc giọng (TTS) Piper** chạy ngay trên Home Assistant của bạn qua Wyoming. Nhận giọng cục bộ bằng add-on Whisper chỉ dùng được trên máy có CPU mạnh.

| Phần | Bộ xử lý | Mô hình hoặc giọng | Máy chủ |
| --- | --- | --- | --- |
| STT (nên dùng) | Nhận giọng Google AI | — | mọi máy; cần Internet |
| STT (tùy chọn, cục bộ) | add-on Whisper (Wyoming, faster-whisper) | `small-int8`, `language: vi` | chỉ máy CPU mạnh |
| TTS | Piper (Wyoming) | `vi_VN-vais1000-medium` | mọi máy |

Home Assistant hiện mục sửa chữa **Cài nhận và đọc giọng cho Lumio** cho tới khi có một bộ đọc giọng cục bộ (Wyoming) và một bộ nhận giọng bất kỳ. Bộ nhận giọng đám mây cũng được tính; mục sửa chữa tự biến mất ngay khi đủ hai bộ, không cần khởi động lại hay tải lại.

## Vì sao không mặc định nhận giọng cục bộ

Đo ngày 01/12/2026 trên máy ảo Home Assistant OS (qemux86-64):

| Model add-on Whisper | Kết quả |
| --- | --- |
| `vinai/PhoWhisper-small` (transformers) | add-on bị dừng vì hết RAM |
| `vinai/PhoWhisper-base` (transformers) | treo quá 120 giây |
| `small-int8` (faster-whisper) | nhận đúng tiếng Việt, 38 giây |
| `base-int8` (faster-whisper) | sai chữ, 22 giây |

Chỉ dùng nhận giọng cục bộ khi máy chủ đọc xong câu 2 giây trong 5 giây trở xuống với `small-int8`.

## Các bước

Trên Home Assistant OS, phần hỏi sau khi ghép (**Cài nhanh và kiểm tra** trong cấu hình của panel) tự làm bước 1, bước 2 và cài câu gọi. Tự làm bằng tay thì:

1. **Piper**: cài add-on Piper (hoặc container `wyoming-piper`), chọn giọng `vi_VN-vais1000-medium`, khởi động. Home Assistant tự phát hiện qua tích hợp Wyoming. Dùng wyoming-piper 2.0.0 trở lên (hoặc 1.6.0 chạy với `--streaming`): Piper đọc câu đầu trong lúc phần sau còn đang được viết, nên panel trả lời sớm hơn.
2. **Nhận giọng**: cài nhận giọng Google AI. Máy CPU mạnh có thể thay bằng add-on Whisper với:

   ```yaml
   model: small-int8
   language: vi
   ```

3. Để giọng ở **Tự động** (mặc định), Lumio tự chọn Piper khi Piper có giọng cho ngôn ngữ của trợ lý (`vi_VN-vais1000-medium` hoặc `en_US-lessac-medium` nếu Piper có); không có thì dùng Google Translate, rồi Gemini. Piper sẵn sàng muộn hơn, hoặc bị gỡ, thì Lumio tự đổi giọng, không cần lưu lại cài đặt. Giọng bạn tự chọn được giữ nguyên.
4. Tùy chọn, nhận giọng nhanh hơn: cài tích hợp **Google Cloud** có nhận giọng, chọn mô hình `latest_short` trong tùy chọn của nó, rồi bật **Nhận giọng Google Cloud** ở trang trợ lý của Lumio, phần **Cài đặt thêm**. Công tắc này chỉ hiện khi đã có tích hợp đó; mặc định tắt.

## Chọn giọng

Mở trang của màn (**Lumio** trên thanh bên, hoặc **Truy cập** ở trang thiết bị) › **Âm thanh** › **Giọng đọc và trợ lý**. Danh sách có mọi giọng mà các bộ đọc giọng của bạn có cho ngôn ngữ của trợ lý. **Nghe** đọc một câu ngay trên thiết bị bạn đang cầm và không lưu gì; chạm vào giọng để chọn.

| Bộ đọc giọng | Giọng | Tốc độ |
| --- | --- | --- |
| Piper | Ít giọng tiếng Việt, nhiều giọng tiếng Anh. Chạy ngay trong nhà | Nhanh nhất |
| Gemini | 30 giọng nói được mọi ngôn ngữ; Home Assistant 2026.11.3 trở lên có thêm giọng bản xứ (40 giọng tiếng Việt ở bản 2026.12.4) | Khoảng 2,9 tới 4,6 giây mỗi câu ngắn, đo ba giọng, mỗi giọng một lần, trên bản 2026.12.4 |
| Google Cloud | Các giọng của tích hợp Google Cloud, nếu bạn đã cài | Chưa đo |
| Google Dịch | Một | 0,2 tới 0,8 giây mỗi câu |

Giọng Piper dùng lần đầu phải tải về, nên lần nghe đầu có thể chưa có tiếng; đợi một phút rồi bấm **Nghe** lại. Gỡ bộ đọc giọng của giọng đang chọn thì trợ lý quay về **Tự động**.

## Câu gọi

Bộ nghe "Okay Nabu" là **openWakeWord**, chạy trên Home Assistant của bạn, không chạy trên panel. Khi bật câu gọi, panel gửi tiếng từ micro tới Home Assistant lúc màn hình sáng và không phát gì. Tắt trong cấu hình của panel trên Home Assistant, hoặc trên panel ở **Cài đặt › Âm thanh › Trợ lý giọng nói**. Mỗi panel đang nghe tốn khoảng một phần ba nhân CPU của máy chủ.

- **Home Assistant OS**: bật **Trả lời khi tôi gọi “Okay Nabu”** trong **Cài nhanh và kiểm tra**, Lumio tự cài openWakeWord.
- **Home Assistant Container**: không có kho ứng dụng. Chạy [wyoming-openwakeword](https://github.com/rhasspy/wyoming-openwakeword) bằng container, rồi thêm **Wyoming Protocol** ở **Cài đặt › Thiết bị & dịch vụ** với địa chỉ và cổng của nó (mặc định `10400`). Có là Lumio dùng ngay.

Mô hình câu gọi đi kèm openWakeWord theo giấy phép CC BY-NC-SA 4.0 (không dùng cho mục đích thương mại). Lumio không kèm openWakeWord hay mô hình của nó.

## Giấy phép


- **Piper** (`OHF-Voice/piper1-gpl`) dùng GPL-3.0. Piper chạy thành dịch vụ Wyoming riêng; Lumio không đóng gói, không liên kết và không phát hành mã Piper. Bản cũ `rhasspy/piper` dùng MIT. Mỗi giọng có giấy phép riêng trong `MODEL_CARD`; kiểm `vi_VN-vais1000-medium` trước khi dùng thương mại.
- **Add-on Whisper** (`wyoming-faster-whisper`) và các model Whisper của OpenAI: MIT.
- **Nhận giọng Google AI** gửi âm thanh lên Google; xem điều khoản của Google.

Bản thân Lumio chỉ lưu các tên trên làm gợi ý.
