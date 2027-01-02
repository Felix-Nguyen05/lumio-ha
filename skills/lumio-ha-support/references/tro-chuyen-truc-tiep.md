# Trò chuyện trực tiếp với Gemini Live

Mở tệp này khi: khách muốn nói qua lại liên tục với trợ lý, hỏi Gemini Live, không bật được công tắc Trò chuyện trực tiếp, màn báo hết 30 phút hay hết lượt, hỏi tốn bao nhiêu tiền.

Cần ứng dụng 1.2.2, tiện ích mới hơn 0.9.0 và khóa Google đã nhập (`tro-ly-giong-noi.md`). **Tắt sẵn**, mỗi màn bật riêng. Vẫn là một trợ lý: bật thì nói liên tục với Gemini, tắt thì trợ lý thường trả lời như trước.

Nói thật với khách: phần này mới kiểm trên máy tính, chưa chạy với khóa Google thật, chưa chạy trên màn thật. Đừng hứa nhanh hay hay hơn trợ lý thường.

## Nói với khách trước khi bật

1. **Tiếng nói được gửi tới Google**, kèm tên và trạng thái thiết bị đã chia sẻ với Assist. Khóa miễn phí: Google dùng để cải tiến, có thể có người đọc.
2. **Tính tiền vào khóa Google của khách**: ước tính 0,02 tới 0,04 USD một cuộc ngắn, theo giá Google công bố ngày 02/01/2027. Giá có thể đã đổi, xem trang giá của Google.
3. **Chỉ dành cho người từ 18 tuổi**, theo điều kiện của Google. Trẻ em hay dùng màn đó thì đừng bật.

Lần đầu khách phải **tự đọc và tự bấm** "Tôi từ 18 tuổi, bật". Không bấm thay, không tìm đường vòng.

## Bật, tắt

Đổi một chỗ thì các chỗ kia đổi theo:

- Home Assistant: trang của màn › **Âm thanh** › Giọng đọc và trợ lý › **Trò chuyện trực tiếp**.
- Trên màn: **Cài đặt › Âm thanh › Trợ lý giọng nói**, hoặc ô **Trò chuyện trực tiếp** ở bảng kéo xuống (bấm bút chì để thêm ô).
- Tự động hóa: công tắc `switch` **Âm thanh · Trò chuyện trực tiếp** của màn, chỉ dùng được sau lần đồng ý đầu tiên. Hợp để tắt theo giờ.

## Dùng

- Nút micro và câu gọi đều mở cuộc trò chuyện. Xong câu này màn nghe luôn câu sau; im lặng một lúc thì tự đóng.
- Màn đang trả lời thì không nghe. Muốn ngắt: chạm đâu trên màn cũng được, rồi nói.
- Vẫn bật đèn, mở nhạc, hỏi nhiệt độ. Khóa, cửa, cổng theo đúng cài đặt của trợ lý thường.
- **Giọng trò chuyện**: theo giọng trợ lý, hoặc chọn riêng một trong 30 giọng. Nghe thử lần đầu mỗi giọng dùng một lượt của khóa.
- Giới hạn: mỗi cuộc 5 phút, cả nhà 30 phút mỗi ngày, hai màn nói cùng lúc. Chưa chỉnh được.

## Báo gì, làm gì

| Báo gì | Làm gì |
|---|---|
| Không thấy mục này | Ứng dụng cũ hơn 1.2.2, hoặc tiện ích chưa mới. Cập nhật cả hai |
| Cần khóa Google trước | Cấu hình của màn › **Cài nhanh và kiểm tra**, khách tự dán khóa |
| Chưa bật được trò chuyện trực tiếp. Lần đầu… | Đang bật bằng công tắc trong Home Assistant mà chưa đồng ý lần nào. Bật trên màn hoặc ở trang của màn |
| Chỉ dùng được khi Nút micro gọi Trợ lý Lumio | Trên màn, cùng trang đó, mục **Nút micro gọi**: chọn Trợ lý Lumio |
| Chưa nối được Google | Trợ lý thường đã trả lời câu đó. Hỏng hai lần liền thì nghỉ 5 phút. Lặp lại: xem mạng của máy Home Assistant |
| Khóa Google hết lượt, hoặc mục "Gemini Live đã hết lượt" ở Sửa chữa | Nghỉ 1 giờ rồi tự thử lại. Gặp thường xuyên: xem hạn mức của khóa trong Google AI Studio, hoặc tắt |
| Đã nói đủ 5 phút | Chạm **Nói tiếp** |
| Hôm nay đã dùng hết 30 phút | Tính chung cả nhà, mai dùng lại. Trợ lý thường vẫn trả lời |
| Hai màn khác đang trò chuyện | Chờ một màn nói xong |
| Mất kết nối giữa chừng | Lệnh có dấu tích đã chạy xong, đừng nói lại lệnh đó |
