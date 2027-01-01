# Màn chờ, hình nền, đồng hồ, ảnh gia đình

Mở tệp này khi: khách muốn đổi màn chờ, đưa ảnh lên, màn quá sáng ban đêm, màn chờ không hiện thời tiết.

## Đổi màn chờ

Trang của màn (dashboard Lumio › Màn Lumio › chọn màn) › **Màn hình** / **Màn chờ**. Năm mẫu:

| Mẫu | Mã | Hợp với |
|---|---|---|
| Kính & kim loại | `scene` | Phòng khách, cảnh động |
| Cổ điển | `classic` | Mọi nơi |
| Ảnh | `photo` | Khung ảnh gia đình, cần ít nhất một ảnh |
| Tối giản | `minimal` | Phòng ngủ |
| Bảng tin | `dashboard` | Bếp, lối vào: thời tiết, cảm biến |

Kiểu đồng hồ: Số, Kim, Cung mặt trời, Âm lịch, Số lớn (màn có hỗ trợ).

## Đưa ảnh lên

- Tải từ điện thoại hay máy tính, hoặc chọn trong Media của Home Assistant (thư mục `/media`). JPEG, PNG, WebP, dưới 15 MB và 40 megapixel.
- Tối đa **24 ảnh** một màn. Đổi ảnh mỗi 10 giây tới 1 giờ.
- Ảnh từ Google Photos hay dịch vụ khác: tải về rồi thêm.

## Màn sáng quá khi ngủ

Mục **Sáng và đêm**: đèn nền ban ngày 5 tới 40 %, ban đêm chọn chỉ đồng hồ hoặc tối hơn. Tắt hẳn màn theo giờ thì dùng blueprint giờ đêm, xem `tu-dong-hoa.md`.

## Thiếu thời tiết hoặc không khí

- Thời tiết: cần một thực thể `weather.*`. Thêm tích hợp Met.no (có sẵn, miễn phí).
- AQI: cần cảm biến có `device_class: aqi`, không có thì dòng đó ẩn.
- Khối đặt ở vùng mà mẫu không vẽ thì không hiện; trang có cảnh báo.

## Báo lỗi khi sửa màn chờ

| Báo gì | Làm gì |
|---|---|
| Màn chờ trên panel vừa đổi | Bấm Tải lại rồi sửa lại. |
| Panel đã có 24 ảnh | Xóa bớt một ảnh. |
| Ảnh quá lớn, không được hỗ trợ | Đổi sang JPEG nhỏ hơn 15 MB. |
| Panel hết chỗ chứa ảnh | Xóa bớt ảnh. |

## Đổi màn chờ theo lúc

Blueprint `screensaver_context.yaml`: có khách thì hiện ảnh, đi ngủ thì tối giản. Tự viết thì dùng `lumio_panel.set_screensaver` với `config: {preset: minimal}`.

## Hình nền màn chính

Trang của màn › Giao diện › Hình nền, chỉnh Độ mờ và Độ tối để chữ dễ đọc.
