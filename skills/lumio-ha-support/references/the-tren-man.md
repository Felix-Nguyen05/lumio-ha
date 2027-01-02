# Từng loại thẻ trên màn Lumio: cần gì, bản nào, vì sao không hiện

Mở tệp này khi: khách hỏi màn có thẻ gì, thẻ nào cần thiết bị gì, một thiết bị không lên màn, thẻ trống, muốn đổi cỡ thẻ. Cách xếp trang xem `bo-cuc-giao-dien.md`. Thẻ năng lượng xem `the-nang-luong.md`.

Cột "Ứng dụng" là bản Lumio Panel thấp nhất **trên màn** (không phải bản tiện ích). Xem bản đang chạy ở trang Màn Lumio, dòng Ứng dụng. Bản ghi ở đây mà chưa có trên trang Releases thì nói thật là chưa phát, đừng hứa ngày.

## Thẻ điều khiển thiết bị

| Thẻ | Thiết bị trong Home Assistant | Làm được gì | Ứng dụng |
|---|---|---|---|
| Đèn | `light` | Bật tắt, độ sáng, màu nếu đèn có | mọi bản |
| Ổ cắm, công tắc | `switch`, `input_boolean` | Bật tắt; hình đổi theo tên như "Quạt trần", "Bình nóng lạnh" | mọi bản |
| Điều hòa | `climate` | Nhiệt độ, chế độ, quạt | mọi bản |
| Quạt | `fan` | Bật tắt, tốc độ | mọi bản |
| Rèm, cửa cuốn, cổng | `cover` | Lên, dừng, xuống. Cổng và cửa phải **giữ một giây** mới mở | mọi bản |
| Khóa cửa | `lock` | Khóa, giữ để mở | mọi bản |
| Loa, TV | `media_player` | Phát, dừng, âm lượng | mọi bản |
| Camera | `camera` | Ảnh và video, xem `camera.md` | mọi bản |
| Báo động | `alarm_control_panel` | Bật, tắt bằng mã | mọi bản |
| Ngữ cảnh | `scene`, `script` | Chạy một chạm, có trang riêng | mọi bản |
| Ô kéo số | `input_number` | Kéo để chỉnh | mọi bản |
| Máy lọc ẩm, tạo ẩm | `humidifier` | Bật tắt, mức ẩm | 1.0.0 |
| Máy cắt cỏ, còi | `lawn_mower`, `siren` | Tự lên màn như đèn | 1.2.1 |
| Nút bấm, danh sách chọn, ô số, hẹn giờ | `button`, `select`, `number`, `timer` và các biến trợ giúp tương ứng | Chỉ hiện ở chỗ bạn đặt, không tự lên màn | 1.2.1 |
| Người trong nhà, lịch, việc cần làm, chuông cửa | `person`, `calendar`, `todo`, sự kiện chuông | Chỉ hiện ở chỗ bạn đặt | 1.2.1 |

## Thẻ cảm biến

- Bản nào cũng có: nhiệt độ, độ ẩm, công suất, điện năng; cửa, cửa gara, mở/đóng, chuyển động.
- 1.2.1 trở lên: mọi loại cảm biến còn lại.
- Khói, gas, CO, rò nước **luôn hiện**, kể cả khi chưa gán phòng, và luôn giữ hình cảnh báo gốc.
- Cảm biến phải có `device_class` đúng thì mới nhận ra loại. Cảm biến tự viết bằng template: đặt Loại thiết bị và đơn vị trong phần cài đặt của nó.

## Thẻ riêng của Lumio

| Thẻ | Hiện gì | Cần | Ứng dụng |
|---|---|---|---|
| Đồng hồ, thời tiết | Giờ, ngày, thời tiết | Một thực thể `weather.*` | mọi bản |
| Cả nhà | Đếm đèn, điều hòa, khóa, camera, cổng, rèm, quạt đang bật hay mở | Có ít nhất một thiết bị loại đó | 1.2.0 |
| Mặt đồng hồ | Đồng hồ lớn nhiều kiểu | | 1.2.0 |
| Lịch âm | Ngày âm lịch | | 1.2.0 |
| Đếm ngược | Tới Tết, Trung thu, Giáng sinh, chín ngày lễ khác hoặc ngày riêng | Ngày riêng đặt trên máy | 1.2.0 |
| Điện mặt trời, Điện nhà dùng | Xem `the-nang-luong.md` | Cảm biến công suất | 1.0.0 |
| Điện mặt trời kiểu Tự sắp | Các số khách tự chọn và xếp, xem `chinh-the-dien-mat-troi.md` | Cảm biến của từng số | 1.2.1 |
| Gọi phòng | Gọi sang màn khác | Hai màn, bật ở Cài đặt › Kết nối | 1.2.1 |

## Cỡ thẻ

Ô lưới. Mặc định: đèn và báo động rộng 2 cao 1; rèm, điều hòa, camera rộng 2 cao 2; còn lại 1 × 1. Đổi cỡ: chạm thẻ trong chế độ sửa trên màn, hoặc nút Cỡ ở trang Thiết bị. Trang dùng lưới mịn (12 hoặc 24 cột) thì sửa trong trình sửa bố cục.

Giới hạn: 256 thẻ mỗi trang, 512 thẻ cả màn, 64 trang tự xếp.

## Chạm thẻ: mở trang lớn hay bật tắt

Từ ứng dụng 1.2.1 khách chọn được, mục "Chạm thẻ để mở toàn màn hình":
- Cả nhóm: trang của màn › Giao diện › Màn chính. Trên màn: Cài đặt › Giao diện › Màn chính.
- Từng thẻ: trang Thiết bị, chạm thẻ trong "Thẻ trên trang"; hoặc sửa thẻ đó ngay trên màn. Thẻ đặt riêng thắng cả nhóm.
- Tự động hóa: `lumio_panel.set_card_tap`.

| Mục này | Chạm vào thẻ |
|---|---|
| Bật | Mở trang lớn |
| Tắt | Không có gì, chỉ các nút trên thẻ dùng được |
| Tắt, thẻ ổ cắm hay công tắc, ứng dụng 1.2.2 | Bật tắt thiết bị |

Ứng dụng 1.2.2 **tắt sẵn** mục này cho nhóm Ổ cắm, công tắc; các nhóm khác vẫn mở trang lớn. Ai đã tắt từ 1.2.1 thì nay chạm ổ cắm cũng là bật tắt. Khách vừa cập nhật mà hỏi:
- "Chạm ổ cắm không mở to nữa": đúng như vậy. Muốn như cũ thì bật lại cho nhóm hoặc cho thẻ đó.
- "Chạm nhầm là tắt mất tủ lạnh, router, bể cá": bật mục này cho riêng thẻ đó, chạm nhầm chỉ mở trang lớn. Nút trên thẻ vẫn tắt được; chưa yên tâm thì bỏ thẻ khỏi màn.
- Công tắc của cổng, cửa cuốn: vẫn phải giữ nút 1 giây, chạm thẻ không mở cổng.

## Vì sao màn không hiện thiết bị

| Màn ghi gì | Lý do | Cách làm |
|---|---|---|
| Không tự lên Trang chủ | Chưa gán phòng | Gán ở Cài đặt › Khu vực, hoặc bật **Cho phép tất cả** ở trang Màn Lumio |
| Chưa có phòng nên chỉ đặt được ở Trang chủ | Như trên | Gán phòng |
| Mục này đang ẩn trong Home Assistant | Thực thể bị ẩn | Mở thực thể, bật Hiển thị |
| Mục kỹ thuật chỉ để xem | Là mục chẩn đoán hoặc cấu hình | Không đưa lên được. Cần thật thì tạo cảm biến template |
| Mục này không có mã riêng | Khai bằng YAML thiếu `unique_id` | Thêm `unique_id` vào YAML |
| Dùng thẻ Thời tiết của Lumio thay cho mục này | `weather.*` có thẻ riêng | Thêm thẻ Thời tiết |
| Nhà đang dùng nhãn lumio cho ngữ cảnh | Có nhãn thì chỉ hiện cảnh mang nhãn | Gắn nhãn `lumio` cho cảnh đó |
| Màn chưa hiện được mục này | Ứng dụng trên màn chưa có loại thẻ này | Cập nhật màn, xem `cap-nhat-rom.md` |
| Đã tắt trong Home Assistant | Thực thể bị vô hiệu hóa | Bật lại ở Thiết bị & dịch vụ |
| Thiết bị không còn | Đã gỡ hoặc đổi mã | Bỏ thẻ, thêm lại thiết bị mới |

## Màn mình tự xếp không thấy thiết bị mới

Trang đã tự xếp thì Lumio không đụng vào. Thêm ở trang Thiết bị, hoặc trả trang về "Để máy tự xếp".

## Thẻ hiện "Không khả dụng"

Thiết bị mất kết nối ở Home Assistant, không phải lỗi của màn. Xem `device.offline` trong `loi-home-assistant.md`.

## Bấm thẻ không ăn, hoặc số nhảy về mức cũ

Màn gửi lệnh tới Home Assistant rồi hiện lại trạng thái Home Assistant trả về. Nhảy về mức cũ (quạt điều hòa, nhiệt độ, độ sáng, rèm) nghĩa là Home Assistant không nhận được trạng thái mới. Tìm xem hỏng ở đoạn nào:

1. Mở đúng thiết bị đó trong **Home Assistant** và chỉnh y như vậy.
2. Ở đó **cũng nhảy về**: lỗi nằm ở thiết bị hoặc tích hợp của hãng, không phải ở màn. Xem thiết bị có ăn lệnh thật không (máy lạnh có đổi gió không), tải lại tích hợp, xem nhật ký, cập nhật tích hợp. Nhiều máy lạnh không cho đổi quạt ở chế độ Khô hoặc Tự động.
3. Ở đó **được, chỉ màn bị**: cập nhật ứng dụng trên màn và tiện ích Lumio, thử lại. Vẫn bị thì làm báo cáo, ghi thiết bị đó vào `about` để đội Lumio có hãng, model và các mức quạt của nó.
4. Ở đó được, màn cũng được nhưng **chậm vài giây**: thiết bị chạy qua đám mây của hãng, trạng thái về muộn.

## Thẻ trên trang Nhà và trang Phòng của dashboard

Dashboard Lumio trong Home Assistant dùng cùng hình và chữ với màn, không cần cài card nào. Biểu đồ 24 giờ cần Recorder. Xem `bo-cuc-giao-dien.md`.
