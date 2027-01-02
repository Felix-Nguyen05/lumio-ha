# Trợ lý giọng nói trên màn

Mở tệp này khi: bật trợ lý, trợ lý không trả lời, trả lời chậm, đổi giọng, gọi "Okay Nabu" không được, khách hỏi lời nói đi đâu.

## Cài

Cấu hình của màn › **Cài nhanh và kiểm tra** › dán khóa Google AI Studio. Khóa miễn phí, lấy tại `aistudio.google.com`, người dùng từ 18 tuổi. Khách **tự dán vào ô của Home Assistant**, không gửi khóa vào chat. Lumio tự tạo trợ lý và đường nối giọng nói. Trên Home Assistant OS còn tự cài openWakeWord và Piper.

Không dùng trợ lý thì mọi phần khác vẫn chạy. Muốn nói qua lại liên tục như gọi điện (Gemini Live, từ ứng dụng 1.2.2): `tro-chuyen-truc-tiep.md`.

## Dùng

Chạm nút micro trên màn rồi nói: "tắt hết đèn", "nhiệt độ phòng ngủ bao nhiêu", "để điều hòa 26 độ". Hỏi tiếp được trong vài giây sau câu trả lời.

Trợ lý chỉ thấy thiết bị đã **chia sẻ với Assist**: Cài đặt › Trợ lý giọng nói › Lộ diện (Expose). Khóa cửa, báo động, camera không chia sẻ sẵn. Nói tên thiết bị đúng như trong Home Assistant; đặt thêm tên gọi khác (bí danh) nếu nhà quen gọi khác.

## Hẹn giờ bằng giọng nói

Cần tiện ích 0.9.0, ứng dụng 1.2.1 và **Home Assistant 2026.12 trở lên**. Nói với màn nào thì màn đó đếm và kêu: "hẹn giờ 10 phút", "hẹn giờ một tiếng rưỡi", "nhắc tôi sau nửa tiếng", "thêm 5 phút", "còn bao lâu", "hủy hẹn giờ". Đặt tên ("hẹn giờ luộc trứng 7 phút") thì cần trợ lý Gemini của Lumio.

- Đồng hồ đếm ngược ở cạnh dưới màn chính, chạm để tạm dừng hoặc hủy. Hết giờ kêu tối đa 3 phút, chạm **Tắt** để dừng.
- Mất kết nối hay khởi động lại đều không mất hẹn giờ.
- Trợ lý nói không hẹn giờ được: xem phiên bản Home Assistant trước, rồi tới ứng dụng trên màn.
- Tự động hóa dùng thực thể **Hẹn giờ** của màn.

## Thông báo cho cả nhà

"Thông báo cả nhà xuống ăn cơm": xem `thong-bao-nhan-goi.md`.

## Biết trợ lý đang làm gì

Từ tiện ích 0.9.0, mỗi màn đã cài trợ lý có thực thể **Trợ lý** (`assist_satellite`): đang chờ, đang nghe, đang xử lý, đang trả lời. Dùng để giảm tiếng tivi lúc có người nói với màn.

## Trợ lý không trả lời hoặc báo lỗi

| Báo gì | Làm gì |
|---|---|
| Giọng nói chưa thiết lập | Chưa có khóa: làm Cài nhanh và kiểm tra. |
| Google từ chối khóa | Chép lại khóa đủ ký tự. |
| Không kết nối được Google AI | Mạng của máy Home Assistant, hoặc khóa hết hạn mức trong ngày. |
| Mục Google Gemini này là của bạn nên Lumio không sửa | Khóa đã có mục Gemini riêng. Sửa quy tắc ở mục đó, hoặc dùng khóa khác. |
| Mục đó chưa có trợ lý hội thoại | Thêm conversation agent trong mục Google Gemini, rồi lưu lại ở Lumio. |
| Trợ lý chưa sẵn sàng | Home Assistant vừa khởi động, chờ một phút. |
| Nghe được nhưng "không tìm thấy thiết bị" | Chưa chia sẻ với Assist hoặc nói khác tên. |

## Gọi "Okay Nabu" không được

1. Đã bật câu gọi cho **màn đó** chưa. Mặc định tắt.
2. Màn hình phải đang sáng.
3. Home Assistant có bộ nghe chưa: Home Assistant OS thì mục Sửa chữa có nút cài openWakeWord; bản Container thì chạy `wyoming-openwakeword` rồi thêm **Wyoming Protocol** với địa chỉ và cổng 10400.
4. Lumio **chưa có câu gọi riêng**: "Okay Lumio" không có tác dụng, chọn câu có sẵn. Tiện ích 0.10.0 trở lên nhận câu gõ tay, chỉ khi nhà đã có bộ nghe **Alkove** nối qua Wyoming Protocol, chạy với `--any-word`. Câu từ hai tiếng và 8 ký tự trở lên, như "Xin chào Lumio". Lumio không kèm bộ này; nó chưa học tiếng Việt, mới đo bằng giọng máy và lúc nghe lúc không. Khách thường thì khuyên dùng câu có sẵn.
5. Mỗi màn đang nghe tốn khoảng một phần ba nhân CPU của máy Home Assistant.
6. Từ Lumio 1.2.1, màn có công tắc **Chờ câu gọi kiểu nhẹ, đỡ nóng máy** (Cài đặt › Âm thanh › Trợ lý giọng nói, mặc định tắt, thử nghiệm). Đang bật mà gọi khó nghe thì tắt đi rồi thử lại.

## Trả lời chậm

Chậm nhất thường là giọng đọc. Để **Tự động**: Lumio chọn Piper, rồi Google Dịch, rồi Gemini.

| Giọng | Mỗi câu ngắn |
|---|---|
| Piper | Nhanh nhất, chạy trong nhà |
| Google Dịch | 0,2 tới 0,8 giây |
| Gemini | 2,9 tới 4,6 giây, tự nhiên hơn, tính vào hạn mức |

Nhận giọng trong nhà (Whisper) chỉ hợp với máy CPU mạnh: trên máy ảo nhỏ, một câu ngắn mất hơn 20 giây.

## Đổi giọng

Trang của màn › **Âm thanh** › Giọng đọc và trợ lý. Bấm **Nghe** để thử, chạm để chọn. Giọng Piper dùng lần đầu phải tải, chờ một phút rồi nghe lại.

## Mở khóa, mở cổng bằng giọng nói

Tắt sẵn. Quản trị viên bật cho từng màn ở Lumio › Giọng nói, rồi chọn từng thiết bị. Nhắc khách: người đứng ngoài cửa sổ cũng nói được.

## Lời nói đi đâu

Lời nói với trợ lý, cùng tên và trạng thái thiết bị đã chia sẻ, đi từ Home Assistant tới Google. Khóa miễn phí thì Google được dùng để cải tiến sản phẩm và có thể có người đọc; khóa trả phí thì không. Giọng Piper chạy trong nhà. Đội Lumio không nhận lời nói. Xem `rieng-tu-bao-mat.md`.

## Câu lệnh kiểu Bắc và Nam

Tiện ích có kèm tệp câu lệnh: "mở đèn", "tắt giùm", "máy lạnh", "kéo màn". Câu nào cũng phải có loại thiết bị, nên "mở…" không bao giờ mở khóa cửa.
