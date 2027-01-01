# Khóa màn, mã PIN, bảo trì, chế độ cho khách

Mở tệp này khi: quên mã PIN, khách hay trẻ em vào Cài đặt, cần khóa màn lúc sửa nhà, muốn thoát kiosk.

## Quên mã PIN Cài đặt

Quản trị viên Home Assistant làm một trong hai:
- Cấu hình của màn › **Đặt PIN panel** (4 tới 8 số).
- Hành động `lumio_panel.reset_pin`: lần mở Cài đặt kế tiếp màn bắt đặt PIN mới.

Khách tự gõ PIN mới, không đưa PIN vào chat.

## Ẩn Cài đặt trên màn

`lumio_panel.set_settings_visible` hoặc công tắc **Hiện Cài đặt trên màn** ở trang thiết bị. Chỉ quản trị viên đổi được. Giữ biểu tượng 5 giây rồi nhập PIN vẫn mở được, trừ khi đã tắt.

## Không cho sửa bố cục trên màn

Công tắc **Cho sửa trên màn**, hoặc `lumio_panel.set_edit_visible`.

## Kiosk

Màn chỉ chạy Lumio, không ra được Android. Cần ra tạm để bảo trì thì `lumio_panel.set_kiosk` mở khóa tạm.

## Chế độ bảo trì

Ứng dụng 1.2.0. Trang Màn Lumio › **Bảo trì**, ghi lý do và dự kiến bao lâu. Màn chỉ hiện trang Đang bảo trì; khói, gas, rò nước, báo động, chuông cửa vẫn hiện. Tắt ngay tại đó, hoặc trên màn chạm Tắt bảo trì rồi nhập PIN, kể cả khi mất Home Assistant.

## Chế độ đơn giản

4 tới 6 ô lớn cho khách, trẻ nhỏ, người già: `panel --recipe elder` mở trang cho khách xem trước, hoặc trang của màn › Giao diện.

## Mở cổng, cửa nhầm

Cổng, gara, khóa phải giữ một giây mới mở. Không có cách tắt việc giữ này, và đừng tìm cách vòng qua.

## Màn bị khóa từ xa

Màn đăng ký với Lumio có thể bị khóa từ xa (ví dụ máy báo mất). Trợ lý không mở được và không tìm cách vượt. Khách liên hệ đội Lumio.

## Lau màn, Wi-Fi cho khách

Cần ứng dụng 1.2.1. Cả hai có ô trong bảng kéo xuống (chưa thấy thì bấm bút chì để thêm).

- **Lau màn hình**: khóa chạm 30 giây rồi tự mở. Mở sớm: giữ yên một ngón 2 giây. Màn "không nhận chạm" mà có vòng đếm là đang ở chế độ này.
- **Wi-Fi cho khách**: Cài đặt › Kết nối, nhập tên và mật khẩu một lần, khách quét mã QR để vào mạng. Nên dùng mạng khách của bộ phát. Ai đứng trước màn cũng xem được mã, không hỏi PIN. Mật khẩu không nằm trong bản sao lưu, đổi máy phải nhập lại.
