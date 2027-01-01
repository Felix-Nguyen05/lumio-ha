# Tiền điện theo bậc thang EVN

Mở tệp này khi: khách muốn xem tiền điện trên màn, số tiền không khớp hóa đơn, EVN đổi giá, mục sửa chữa về VAT.

## Bật

Cài đặt › Thiết bị & dịch vụ › Lumio Panel › **Cấu hình** của màn › **Tiền điện (EVN)**:
1. Chọn một cảm biến **điện năng** (Wh, kWh, MWh) của cả nhà. Chỉ có công suất thì tạo bộ đếm, xem `the-nang-luong.md`.
2. Bậc giá dạng `giới hạn:giá`, đồng/kWh chưa VAT, giới hạn tăng dần, bậc cuối để trống giới hạn. Ô có sẵn bậc giá sinh hoạt áp dụng từ 01/11/2026 (QĐ 2892/QĐ-BCT): `100:1901, 200:2289, 400:2894, 700:3456, :3844`.
3. VAT theo hóa đơn.

Màn hiện điện dùng 24 giờ, 30 ngày qua và tiền tháng này ở trang Năng lượng.

## Không khớp hóa đơn

- Kỳ ghi chỉ số của EVN không trùng đầu tháng dương lịch.
- Cảm biến chỉ đo một phần nhà, hoặc đo thiếu lúc mất mạng.
- Nhà dùng nhiều hộ chung công tơ thì định mức bậc thang nhân theo số hộ: nhân giới hạn từng bậc.
- Giá kinh doanh, sản xuất khác giá sinh hoạt: thay bậc giá theo hóa đơn.
- VAT hoặc bậc giá đã đổi: **lấy số trên hóa đơn mới nhất**, đừng lấy theo trí nhớ của trợ lý.

Đây là số ước tính để theo dõi, không thay cho hóa đơn.

## Mục sửa chữa "Kiểm tra VAT của tiền điện"

Mức giảm VAT 8 % có hạn đến hết 31/12/2026. Xem VAT trên hóa đơn lập từ 01/01/2027 rồi chọn. Chưa có hóa đơn thì để mục đó lại.

## "Bậc giá phải là các cặp giới hạn:giá"

Sai dạng. Dùng dấu hai chấm trong mỗi cặp, dấu phẩy giữa các cặp, không dấu chấm ngăn hàng nghìn, tối đa 10 bậc, như ví dụ ở trên.

## Bảng Năng lượng của Home Assistant có tiền riêng

Bảng đó chỉ nhân một giá cố định cho mỗi kWh, không có bậc thang. Muốn theo bậc thang thì dùng mục của Lumio.
