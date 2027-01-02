# Camera trên màn Lumio

Mở tệp này khi: camera không hiện, hình giật, chỉ có ảnh tĩnh, camera chạy pin hao nhanh, muốn mở camera khi có chuông; hoặc camera của chính màn cho ảnh tối, chói, ngược, hay màn không tự sáng khi có người tới.

## Camera phải chạy trong Home Assistant trước

Màn chỉ hiện `camera.*` có trong Home Assistant. Mở thực thể đó trên máy tính: không có hình ở đó thì sửa ở Home Assistant, không phải ở màn.

- Tìm tích hợp của hãng, hoặc **ONVIF**, hoặc **Generic Camera** với đường RTSP.
- Tên và mật khẩu camera khách gõ vào Home Assistant, không gửi vào chat. Đường RTSP thường chứa mật khẩu: đừng đưa vào báo cáo.
- Nhiều hãng phải bật RTSP/ONVIF trong ứng dụng điện thoại của hãng và đặt mật khẩu riêng.

## Chỉ có ảnh, không có video

Cấu hình của màn › **Video camera** là số camera Home Assistant chuyển đổi cùng lúc, tính cho cả nhà: 0 tới 8, mặc định 2. Đặt 0 là chỉ xem ảnh. Cần ứng dụng 1.0.0.

Chuyển đổi video tốn CPU của máy Home Assistant. Raspberry Pi thì để 1 hoặc 2, và chọn luồng phụ (độ phân giải thấp, H.264) của camera.

## Camera chạy pin

Cấu hình của màn › **Camera trên màn**: chọn camera chỉ tải hình khi chạm. Camera có cảm biến pin được chọn sẵn. Để nó tải liên tục là nhanh hết pin.

## Hình giật, chậm, lúc có lúc không

1. Wi-Fi của camera yếu, hoặc camera và màn cùng chen một bộ phát.
2. Camera gửi H.265: đổi luồng phụ sang H.264.
3. Giảm còn 720p, 10 tới 15 hình mỗi giây.

## Trang camera

Trang tự chia ô theo số camera. Thêm hoặc bỏ một thẻ rồi lưu là chuyển sang tự xếp.

## Camera của chính màn

Từ ứng dụng 1.2.1, mỗi lần ảnh của camera này được gửi tới Home Assistant, mép trên màn hiện "Camera đang gửi hình" khoảng 12 giây. Khách hỏi vì sao hiện: có thẻ, tự động hóa hoặc người đang xem camera của màn. Tắt dấu ở Cài đặt › Màn hình › Cảm biến.

Màn cũng có camera, dùng để phát hiện chuyển động và chụp ảnh. Bật tắt bằng công tắc Camera ở trang của màn. Camera này dựa trên ảnh chụp, không phải RTSP liên tục. Máy treo trong phòng ngủ thì nên tắt.

### Ảnh tối hoặc chói

Từ ứng dụng 1.2.2 và tiện ích mới hơn 0.9.0 có mục **Độ sáng camera**: trang của màn › Màn hình › Camera và cảm biến, hoặc trên màn ở Cài đặt › Màn hình › Cảm biến. Hai nơi luôn giống nhau.

- **Tự động**, có sẵn: phòng tối thì camera tự lấy thêm sáng. Cứ để vậy, trừ khi khách chê hình.
- **Chỉnh tay**: giữ một mức cả ngày lẫn đêm.

| Mức | Khi nào |
|---|---|
| Tối nhất | Camera nhìn thẳng ra nắng gắt |
| Hơi tối | Nhìn ra cửa sổ, hình chói |
| Vừa | Như ban ngày |
| Sáng | Phòng ít đèn; ban ngày có thể chói |
| Sáng nhất | Phòng rất tối; hình chậm, người đi nhanh bị nhòe. Không thấy mức này là màn chưa lên ROM 1.2.2 |

Tự động hóa: `select` **Camera · Độ sáng** và **Camera · Mức sáng khi chỉnh tay**. Đổi mức lúc đang Tự động thì màn chỉ ghi nhớ.

### Ảnh bị ngược

Ứng dụng cũ hơn 1.2.2 gửi ảnh lộn ngược. Từ 1.2.2 ảnh nằm ngang, đúng chiều, và lật theo **Lật màn hình 180°**. Khách từng xoay ảnh trong Double Take, CompreFace hay thẻ dashboard thì bỏ phần xoay đó, không thì ảnh lại ngược. Cập nhật rồi mà vẫn ngược hay nghiêng: hỏi camera có nằm đúng ổ sau kính không, rồi đóng gói báo cáo gửi đội Lumio.

### Màn không tự sáng khi có người tới

Cài đặt › Màn hình › Ban đêm và tắt màn › **Tự tắt màn hình** › "Camera mở lại màn khi" (hiện ra khi đã bật Tự tắt màn hình): Không dùng, Có chuyển động, Thấy khuôn mặt. Camera dò người ngay trong màn, không lưu hình, không nhận ra là ai.

| Khách nói | Trả lời |
|---|---|
| Ban đêm không sáng | Ứng dụng cũ hơn 1.2.2 không thấy trong phòng tối. Từ 1.2.2 thấy được khi còn chút ánh sáng; tối đen hẳn thì phải chạm, vì camera không có đèn hồng ngoại |
| Tự sáng khi không có ai | Hay do tivi đang chiếu trong phòng tối hoặc rèm bay. Chọn **Thấy khuôn mặt**, hoặc Không dùng |
| Không bao giờ sáng | Xem công tắc Camera có bật không, rồi chạy **Tự kiểm tra máy**: `kiem-tra-may.md` |

Nói thật với khách: phần phòng tối và chiều ảnh mới kiểm trên máy tính, chưa xem trên màn thật. Đừng hứa chắc.
