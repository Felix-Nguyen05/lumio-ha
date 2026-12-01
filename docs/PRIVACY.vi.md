# Chính sách quyền riêng tư của Lumio

`policy_version: 1` · hiệu lực 01/12/2026 · [English](PRIVACY.md)

Lumio là panel Home Assistant của Felix Nguyễn (Nguyễn Tiến Thành). Chính sách này gồm hai phần: **dữ liệu phân tích ẩn danh** (chỉ khi bạn đồng ý) và **phản hồi** (chỉ khi bạn bấm Gửi).

## Lựa chọn của bạn
- Panel hỏi một lần khi thiết lập: **Đồng ý** hoặc **Không đồng ý**. Không có lựa chọn chọn sẵn và không thu gì cho tới khi bạn chọn.
- Bạn tắt bất cứ lúc nào trong Cài đặt › Quyền riêng tư trên panel hoặc bằng công tắc *Chia sẻ dữ liệu phân tích ẩn danh* trên Home Assistant. Home Assistant được tắt, nhưng chỉ bật lại được với đúng phiên bản chính sách bạn đã đồng ý trên panel.
- Chính sách đổi thì số phiên bản tăng và panel hỏi lại. Home Assistant ngừng gửi cho tới khi bạn đồng ý bản mới.
- Phản hồi là việc riêng: mỗi lần bấm Gửi là một lần đồng ý, kể cả khi tắt phân tích. Khi tắt phân tích, chỉ gửi nội dung bạn viết và số phiên bản.

## Dữ liệu được thu (chỉ khi đồng ý)
- Mã cài đặt ngẫu nhiên của Home Assistant và mã panel suy ra từ đó. Không suy ra được số serial hay địa chỉ MAC.
- Phiên bản: app, core, ROM, bo mạch (J2/J3), Home Assistant, integration, ngôn ngữ.
- Tổng theo ngày: thời gian chạy, số phút sáng màn, số lần khởi động, số lần nối lại Link và số phút mất kết nối, mức sóng Wi-Fi, RAM trống, nhiệt độ cao nhất, số lần quá nhiệt.
- Số lần sử dụng theo ngày: loại trang đã mở (trang chủ, phòng, cảnh…), số lần chạm thẻ theo **loại** thiết bị (đèn, công tắc…), số lần chạy cảnh, phiên giọng nói và mã lỗi, số phút camera và màn chờ, số lần mở cài đặt.
- Lỗi: loại lỗi khi app dừng và các dòng stack Lumio/Android/Java (không bao giờ gửi nội dung thông báo lỗi), số lần "không phản hồi", mã kết quả cập nhật.
- Log, chỉ khi bạn tick "Kèm log" lúc gửi phản hồi: cảnh báo gần đây của Lumio và integration Lumio trên Home Assistant.

## Không bao giờ thu
Ảnh, khung hình camera, video, âm thanh hoặc ghi âm, văn bản giọng nói, nội dung thông báo, ảnh chụp màn hình; IP, MAC, tên Wi-Fi, địa chỉ Home Assistant, token, PIN, mật khẩu, khóa, số serial, IMEI, Android ID; tên thiết bị, entity ID, tên khu vực/phòng, tên người; vị trí, múi giờ, lịch, danh bạ; bố cục và mẫu của bạn; log của app khác hoặc của hệ thống.

Trước khi lưu hay gửi, cả panel và Home Assistant đều xóa địa chỉ IP/MAC, email, số điện thoại, URL, token, tên Wi-Fi, đường dẫn tệp và entity ID khỏi văn bản và log, và bỏ mọi trường không có trong danh sách trên.

## Mục đích
Tìm và sửa lỗi, quyết định cần cải tiến gì. Không dùng cho quảng cáo, không bán, không chia sẻ.

## Lưu ở đâu, bao lâu
1. Panel giữ tối đa 256 KB trong tối đa 7 ngày.
2. Home Assistant của bạn giữ tối đa 5 MB trong tối đa 30 ngày (`.storage/lumio_panel.analytics`, `/config/lumio_panel/feedback/`).
3. Mỗi ngày một lần, Home Assistant gửi số tổng tới relay của tác giả (Cloudflare Worker), relay lưu vào một kho GitHub **riêng** chỉ tác giả đọc được. Số liệu thô theo ngày bị xóa sau **30 ngày**; báo lỗi và phản hồi bị xóa sau **90 ngày**.

Nếu không tới được relay, báo cáo nằm trong hộp thư đi. Bạn tải được từ bảng điều khiển Lumio (Phản hồi › Tải báo cáo chưa gửi) và tự gửi.

## Xóa dữ liệu
- Tắt chia sẻ sẽ xóa bộ đệm trên panel và dữ liệu của panel đó trên Home Assistant.
- Action `lumio_panel.delete_analytics_data` (hoặc "Xóa dữ liệu đã thu" trên panel) xóa dữ liệu cục bộ. Không chọn panel thì còn yêu cầu relay xóa toàn bộ dữ liệu của nhà bạn và tạo mã ẩn danh mới.

## Căn cứ pháp lý
Sự đồng ý tự nguyện, cụ thể, rõ ràng và có thể rút lại của bạn (Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân; tương thích GDPR điều 7).

## Liên hệ
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
