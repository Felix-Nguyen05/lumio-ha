# Thông báo lên màn, nhắn chữ, gọi phòng, chuông cửa

Mở tệp này khi: khách muốn màn báo khi có chuyện, đọc thành tiếng, nhắn từ màn này sang màn kia, gọi giữa các phòng, chuông cửa hiện camera.

## Cách nào cho việc nào

| Muốn | Dùng | Ứng dụng |
|---|---|---|
| Dòng thông báo thường | `notify.send_message` tới thực thể nhắn lên màn, hoặc `lumio_panel.send_notification` | mọi bản |
| Báo khẩn, kêu cả ban đêm | `lumio_panel.send_notification` với `priority: critical` | màn có hỗ trợ |
| Chỉ ghi vào danh sách, không kêu | `priority: silent` | màn có hỗ trợ |
| Đọc thành tiếng | `lumio_panel.speak`, hoặc `tts.speak` tới loa của màn | mọi bản |
| Chữ lớn giữa màn, chờ có người chạm Đã xem | **Nhắn chữ** trên màn hoặc ở trang Màn Lumio | 1.2.0 |
| Nói chuyện hai chiều | **Gọi phòng** | 1.2.1, cả hai màn |
| Hiện camera | `lumio_panel.show_camera` | màn có hỗ trợ |

`tag` giống nhau thì thông báo sau thay thông báo trước, ví dụ `door.front`. Đừng dùng `critical` cho chuyện thường: nó kêu cả trong giờ đêm.

## Gọi phòng

Bật ở **Cài đặt › Kết nối** trên **cả hai** màn, mặc định tắt. Gọi từ bảng kéo xuống, thẻ Gọi phòng, hoặc nói "gọi phòng bếp". Micro bên kia chỉ mở khi có người bấm **Nghe**. Mỗi lúc một bên nói. Tiếng không ra khỏi nhà và không được lưu.

Gọi không được: một màn chưa bật, ứng dụng cũ hơn 1.2.1, hoặc màn đang ngoại tuyến.

## Thông báo không thấy hoặc không kêu

- Giờ đêm của màn: thông báo thường im lặng. Cần kêu thì `critical`.
- Hàng đợi tối đa 3, trùng nội dung thì gộp.
- Âm lượng màn bằng 0.
- "Không có bộ đọc giọng nào đọc được tin này": cài Piper hoặc Google Translate text-to-speech.
- Báo lỗi "Panel chưa hỗ trợ thông báo khẩn": cập nhật màn.

## Chuông cửa

Tự động hóa: khi nút chuông được bấm thì bật màn, mở camera, đọc một câu. Mẫu có trong `tu-dong-hoa.md`.

## Báo khói, gas, rò nước

Luôn hiện trên màn, kể cả khi cảm biến chưa có phòng. Đây là lớp nhắc thêm, **không thay cho thiết bị báo cháy có còi riêng**.
