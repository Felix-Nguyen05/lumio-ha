# Cập nhật màn Lumio: ROM, ứng dụng, lỗi cập nhật

Mở tệp này khi: có bản ROM mới, cập nhật thất bại, mã E1 tới E5, màn quay về bản cũ, khách hỏi màn đang chạy bản nào.

## Ba thứ có số bản riêng

| | Nằm ở | Cập nhật bằng |
|---|---|---|
| Tiện ích Lumio Panel | Home Assistant | Marketplace, xem `cai-cap-nhat-tien-ich.md` |
| ROM Lumio | Trên màn | Home Assistant hoặc trang Cập nhật trên màn, từ ROM 1.0.0 |
| Ứng dụng Lumio Panel và Lumio Core | Trên màn | Đi cùng ROM |

Bản mới nhất: `https://github.com/Felix-Nguyen05/lumio-releases/releases`. Đọc trang đó trước khi trả lời "bản mới nhất là gì".

## Cập nhật ROM

- Từ Home Assistant: thực thể cập nhật **ROM** của màn, hoặc trang Màn Lumio để làm lần lượt nhiều màn. Home Assistant tải xong gói (khoảng 300 tới 700 MB) rồi mới hiện bản mới, hỏi lại mỗi 6 giờ.
- Trên màn: Cài đặt › **Máy và cập nhật** › **Cập nhật**.
- Cài đặt và cách xếp thẻ giữ nguyên. Màn tự khởi động lại. **Không rút nguồn** khi có hai bánh răng.
- Làm từng màn một, lúc có người ở nhà. Hỏi khách trước, kể cả khi họ đã đồng ý sửa các lỗi khác.
- ROM 0.5.7 trở xuống: nạp bằng cáp với LumioFlasher, xem `nap-may-flasher.md`.

Từng đời máy đã thử tới đâu ghi ở trang phát hành của bản đó. Nói đúng như trang ghi.

## Lỗi và mã

| Báo gì | Nghĩa là, làm gì |
|---|---|
| E1 | Chưa cài được, màn vẫn dùng bản trước. Thử lại sau; vẫn lỗi thì nạp bằng cáp. |
| E2, E3 | Lỗi lúc khôi phục bản trước. Màn chạy không ổn thì nạp bằng cáp. |
| E4 | Dở dang vì không đọc được bộ nhớ. Màn chạy không ổn thì nạp bằng cáp. |
| E5 | Chưa cập nhật qua mạng được. Nạp bằng cáp một lần, sau đó như thường. |
| Panel chưa có giờ đúng | Vừa mất điện. Nối Internet, màn tự thử lại đêm tới. |
| Bản này cần ROM mới hơn trên panel | Nạp bằng cáp một lần. |
| Cũ hơn ROM đang cài | Màn từ chối lùi bản. Bình thường. |
| Không xác định được đời máy | Cập nhật ứng dụng trên màn rồi thử lại. |
| Chưa có bản ROM cho panel này | Chờ bản phát hành. Màn vẫn dùng bình thường. |
| Hết thời gian chờ xác nhận | Chờ 10 phút, xem bản đang chạy trên màn trước khi bấm lại. |
| Không đủ chỗ cho bản ROM Lumio mới | Giải phóng ổ của máy **Home Assistant**, 6 giờ sau nó tự tải. Màn cũng tự tải qua Internet được. |

## "Đã quay về ROM …"

Màn tự bảo vệ: bản mới không cài được, không khởi động được, chạy không ổn hoặc mất liên kết thì về bản trước và **không cài lại bản đó**. Nhà vẫn dùng bình thường, chờ bản sau. Nên làm báo cáo gửi đội Lumio.

## "App panel quá cũ để điều khiển"

Ứng dụng trên màn chỉ có tính năng cơ bản. Cập nhật ROM của màn.

## Kênh ổn định và Beta

Cấu hình của màn › **Nguồn cập nhật**. Nhà đang ở thì để **ổn định**. Mục "vẫn dùng kênh cập nhật …": khởi động lại màn. Để trống ô token GitHub; khách không cần token.
