# Màn chờ, hình nền, đồng hồ, ảnh gia đình

Mở tệp này khi: khách muốn đổi màn chờ, đưa ảnh lên, màn quá sáng ban đêm, màn chờ không hiện thời tiết, hỏi đèn ngủ hoặc báo thức trên màn.

## Đổi màn chờ

Làm giúp: `panel --panel "Tên màn"` mở trang chọn mẫu, đồng hồ, độ sáng ngày và đêm, có hình xem trước và nút Đồng ý. Chi tiết: `cai-dat-man.md`.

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
| Màn chờ vừa được đổi ngay trên màn | Bấm Tải lại rồi sửa lại. |
| Màn đã có 24 ảnh | Xóa bớt một ảnh. |
| Ảnh quá lớn, không được hỗ trợ | Đổi sang JPEG nhỏ hơn 15 MB. |
| Màn hết chỗ chứa ảnh | Xóa bớt ảnh. |

## Đổi màn chờ theo lúc

Blueprint `screensaver_context.yaml`: có khách thì hiện ảnh, đi ngủ thì tối giản. Tự viết thì dùng `lumio_panel.set_screensaver` với `config: {preset: minimal}`.

## Đèn ngủ và báo thức sáng dần

Cần ROM 1.2.1. Cài ngay trên màn: **Cài đặt › Màn hình › Đèn ngủ và báo thức**. Home Assistant chưa bật hay đặt giờ được hai thứ này.

- Đèn ngủ: cũng thêm được thành ô ở bảng kéo xuống. Chạm vào màn để hiện thanh sáng, màu, giờ tắt. "Tắt đèn" thì màn tối hẳn, chạm là sáng lại.
- Báo thức: màn sáng dần trước giờ reo rồi mới kêu, tối đa 10 phút. Không ai tắt thì để lại một thông báo "Báo thức đã reo".

| Khách nói | Trả lời |
|---|---|
| Không thấy sáng dần | Có người vừa chạm màn trong một phút trước đó thì màn chờ họ dùng xong. Hoặc "Sáng dần trong" đang là Không. |
| Chỉ sáng, không kêu | Bật "Kêu khi tới giờ". |
| Báo thức không chạy | Xem dòng "Reo lần tới". Ghi "Giờ của màn chưa đúng" thì nối Wi-Fi hoặc chỉnh giờ. |
| Reo một lần rồi thôi | Chưa chọn ngày nào trong tuần thì đúng là chỉ reo một lần. |

Máy phải có điện mới reo. Việc quan trọng thì nên đặt thêm báo thức trên điện thoại.

## Hình nền màn chính

Trang của màn › Giao diện › Hình nền, chỉnh Độ mờ và Độ tối để chữ dễ đọc.
