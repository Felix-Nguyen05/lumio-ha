# Cập nhật màn Lumio: ROM, ứng dụng, lỗi cập nhật

Mở tệp này khi: có bản ROM mới, cập nhật thất bại, mã E1 tới E5, màn quay về bản cũ, khách hỏi màn đang chạy bản nào, vì sao V1s Ver 1 chưa thấy bản 1.2.2, hỏi về chương trình Beta, màn tự cài bản mới ban đêm.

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

## Lumio 1.2.2: đời nào cập nhật bằng cách nào

| Đời máy | Lên 1.2.2 |
|---|---|
| V1s Ver 2, P1 (4G) Ver 1, P1 (4G) Ver 2 | Qua mạng, từ ROM 1.0.0 trở lên; hoặc bằng cáp |
| **V1s Ver 1** | **Chỉ nạp bằng cáp**, chưa cập nhật qua mạng |

- V1s Ver 1 không được mời bản 1.2.2 là đúng, không phải lỗi của màn hay Home Assistant. Đừng tìm cách ép cài.
- Nạp bằng cáp **xóa hết cài đặt trên màn**. Khuyên khách V1s Ver 1 cứ dùng tiếp bản đang có và chờ. Cần 1.2.2 ngay thì lưu cài đặt của màn trước (`sao-luu-doi-may.md`), rồi làm theo `nap-may-flasher.md`.
- Không chắc đời máy: LumioFlasher và công cụ `cable` đều ghi tên đời.
- Lúc phát hành, 1.2.2 mới chạy thử trong máy ảo, chưa chạy trên màn thật nào. **Nói câu này trước khi khách bấm cập nhật**, và để màn điều khiển khóa cửa, báo động cập nhật sau cùng.
- Các điều trên có thể đã đổi: đọc trang phát hành của 1.2.2 trước khi trả lời.

## Lỗi và mã

| Báo gì | Nghĩa là, làm gì |
|---|---|
| E1 | Chưa cài được, màn vẫn dùng bản trước. Thử lại sau; vẫn lỗi thì nạp bằng cáp. |
| E2, E3 | Lỗi lúc khôi phục bản trước. Màn chạy không ổn thì nạp bằng cáp. |
| E4 | Dở dang vì không đọc được bộ nhớ. Màn chạy không ổn thì nạp bằng cáp. |
| E5 | Chưa cập nhật qua mạng được. Nạp bằng cáp một lần, sau đó như thường. |
| Màn Lumio chưa có giờ đúng | Vừa mất điện. Nối Internet, màn tự thử lại đêm tới. |
| Bản này cần ROM mới hơn trên màn Lumio | Nạp bằng cáp một lần. |
| Cũ hơn ROM đang cài | Màn từ chối lùi bản. Bình thường. |
| Không xác định được đời máy | Cập nhật ứng dụng trên màn rồi thử lại. |
| Chưa có bản ROM cho màn Lumio này | Chờ bản phát hành. Màn vẫn dùng bình thường. |
| Hết thời gian chờ xác nhận | Chờ 10 phút, xem bản đang chạy trên màn trước khi bấm lại. |
| Không đủ chỗ cho bản ROM Lumio mới | Giải phóng ổ của máy **Home Assistant**, 6 giờ sau nó tự tải. Màn cũng tự tải qua Internet được. |

## "Đã quay về ROM …"

Màn tự bảo vệ: bản mới không cài được, không khởi động được, chạy không ổn hoặc mất liên kết thì về bản trước và **không cài lại bản đó**. Nhà vẫn dùng bình thường, chờ bản sau. Nên làm báo cáo gửi đội Lumio.

## "App Lumio trên màn quá cũ để điều khiển"

Ứng dụng trên màn chỉ có tính năng cơ bản. Cập nhật ROM của màn.

## Kênh ổn định và Beta

Cấu hình của màn › **Nguồn cập nhật**. Nhà đang ở thì để **ổn định**. Mục "vẫn dùng kênh cập nhật …": khởi động lại màn. Để trống ô token GitHub; khách không cần token.

## Chương trình Beta

Khác với mục Nguồn cập nhật ở trên. Trên màn: Cài đặt › **Máy và cập nhật** › **Chương trình Beta**. Tắt sẵn, khách tự bật sau khi đọc: bản Beta sẽ có nhiều lỗi, màn có thể treo hoặc phải nạp lại bằng cáp, và màn gửi toàn bộ nhật ký hệ thống (đã che mật khẩu, tên Wi-Fi) về Lumio. Màn duy nhất điều khiển khóa cửa hay báo động thì khuyên đừng bật. Đừng rủ khách tham gia.

Từ Lumio 1.2.2, màn đang tham gia **tự cài ROM mới ban đêm**, cả bản Beta lẫn bản chính thức:

- Màn báo trước số bản, giờ cài, điểm mới. Ba nút: **Đã hiểu**, **Để hôm khác** (bỏ đúng đêm đó, mai báo lại), **Cài ngay**.
- Cài trong **Khung giờ tự cài** ở trang Cập nhật của màn; mục đó đang Tắt thì từ 2 giờ tới 5 giờ sáng. Chỉ khởi động lại khi mười phút không ai dùng, không gọi, không báo động.
- Bản mới chạy không ổn thì màn tự về bản trước, báo cho khách và không tự cài lại bản đó.
- Không muốn tự cài nữa: **Rời chương trình** ở cùng trang. Bản đang cài ở lại tới khi có bản chính thức mới hơn; Lumio xóa nhật ký của màn trong 24 giờ sau khi màn có mạng.

Màn **không tham gia** thì vẫn phải có người bấm mới cập nhật ROM. Màn đã tham gia mà còn chạy 1.2.1 cũng phải tự bấm. Phần tự cài này mới kiểm trên máy tính, chưa thử trên màn thật.
