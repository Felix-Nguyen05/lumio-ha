# Camera trên màn Lumio

Mở tệp này khi: camera không hiện, hình giật, chỉ có ảnh tĩnh, camera chạy pin hao nhanh, muốn mở camera khi có chuông.

## Camera phải chạy trong Home Assistant trước

Màn chỉ hiện `camera.*` có trong Home Assistant. Mở thực thể đó trên máy tính: không có hình ở đó thì sửa ở Home Assistant, không phải ở màn.

- Tìm tích hợp của hãng, hoặc **ONVIF**, hoặc **Generic Camera** với đường RTSP.
- Tên và mật khẩu camera khách gõ vào Home Assistant, không gửi vào chat. Đường RTSP thường chứa mật khẩu: đừng đưa vào báo cáo.
- Nhiều hãng phải bật RTSP/ONVIF trong ứng dụng điện thoại của hãng và đặt mật khẩu riêng.

## Chỉ có ảnh, không có video

Cấu hình của màn › **Video camera** là số camera Home Assistant chuyển đổi cùng lúc, tính cho cả nhà: 0 tới 8, mặc định 2. Đặt 0 là chỉ xem ảnh. Cần ứng dụng 1.0.0.

Chuyển đổi video tốn CPU của máy Home Assistant. Raspberry Pi thì để 1 hoặc 2, và chọn luồng phụ (độ phân giải thấp, H.264) của camera.

## Camera chạy pin

Cấu hình của màn › **Camera trên panel**: chọn camera chỉ tải hình khi chạm. Camera có cảm biến pin được chọn sẵn. Để nó tải liên tục là nhanh hết pin.

## Hình giật, chậm, lúc có lúc không

1. Wi-Fi của camera yếu, hoặc camera và màn cùng chen một bộ phát.
2. Camera gửi H.265: đổi luồng phụ sang H.264.
3. Giảm còn 720p, 10 tới 15 hình mỗi giây.

## Trang camera

Trang tự chia ô theo số camera. Thêm hoặc bỏ một thẻ rồi lưu là chuyển sang tự xếp.

## Camera của chính màn

Từ ứng dụng 1.2.1, mỗi lần ảnh của camera này được gửi tới Home Assistant, mép trên màn hiện "Camera đang gửi hình" khoảng 12 giây. Khách hỏi vì sao hiện: có thẻ, tự động hóa hoặc người đang xem camera của màn. Tắt dấu ở Cài đặt › Màn hình › Cảm biến.

Màn cũng có camera, dùng để phát hiện chuyển động và chụp ảnh. Bật tắt bằng công tắc Camera ở trang của màn. Camera này dựa trên ảnh chụp, không phải RTSP liên tục. Máy treo trong phòng ngủ thì nên tắt.
