# Cắm màn Lumio vào máy tính: kiểm, cài ADB, chép ảnh, gõ hộ

Mở tệp này khi: khách cắm cáp màn vào máy tính, màn không vào được Wi-Fi hay Home Assistant, màn chậm hoặc đứng hình, khách hỏi về ADB, ADB qua Wi-Fi, muốn chép ảnh hay gõ mật khẩu Wi-Fi dài từ bàn phím máy tính.

Dùng được cả khi **chưa nối Home Assistant**. Cần màn chạy ROM Lumio, đã xong cài đặt lần đầu và có **PIN Cài đặt**. Cài ROM bằng cáp là việc khác: `nap-may-flasher.md`.

## Làm theo thứ tự

1. `cable --status`: có ADB chưa, có gì đang cắm không. Lệnh này không cài, không đổi gì.
2. `cable`, thêm phần khách cần. Lệnh chỉ **mở bảng yêu cầu** trong trình duyệt của khách. Mỗi mục ghi: để làm gì, lấy từ đâu, đổi gì trên máy tính, đổi gì trên màn, lùi lại thế nào. Khách bấm **Đồng ý** hoặc **Từ chối** từng mục.
3. `wait cable --seconds 60`. Đọc `say` cho khách ngay, nhất là lúc màn hỏi PIN: khách chỉ có một phút để nhập.
4. Xong thì trang **Tình trạng màn** mở trong trình duyệt của khách. Nói điều đầu tiên trong `findings`, đề nghị làm bước kế.

| Khách muốn | Lệnh |
|---|---|
| Xem màn có ổn không, vì sao mất kết nối | `cable` |
| Cho bạn xem màn đang hiện gì | `cable --shot` |
| Chép ảnh gia đình vào màn | `cable --photos <tệp hoặc thư mục>` |
| Gõ mật khẩu Wi-Fi, địa chỉ dài từ bàn phím máy tính | `cable --type` |
| Màn có Wi-Fi mà không vào mạng | `cable --restart wifi` |
| Màn đứng hình, chậm, trống | `cable --restart app`; chưa hết thì `--restart panel` |
| Gỡ mọi thứ đã cài để cắm cáp | `cable --forget` |

Ghép được nhiều phần trong một lệnh. Đồng ý nối có hiệu lực 24 giờ: trong lúc đó `cable` chỉ để xem thì không hỏi lại, còn việc đổi trên màn thì lần nào cũng hỏi.

## PIN

Màn hiện **Cho phép máy tính này kết nối gỡ lỗi?** Khách nhập PIN Cài đặt **ngay trên màn**. Đừng hỏi PIN, đừng nhận PIN qua chat.

- Hết giờ mà chưa nhập: câu hỏi tự hiện lại sau hơn một phút, hoặc rút cáp cắm lại.
- **Máy chưa có PIN Cài đặt nên không thể cho phép**: làm xong các bước cài đặt lần đầu trên màn, hoặc đặt PIN trong Cài đặt của màn, rồi cắm lại.
- Nhập sai nhiều lần: màn khóa một lúc, chờ hết giờ rồi cắm lại. Quên PIN: `khoa-pin-bao-tri.md`.

Sau khi nhập PIN, màn nhận ra máy tính này từ đó về sau. Máy tính dùng chung hay sắp cho người khác thì chạy `cable --forget` khi xong việc.

## Máy tính không thấy màn

| Gặp | Làm |
|---|---|
| Chưa thấy màn | Đổi cáp USB-C truyền được dữ liệu (nhiều cáp sạc không truyền), cắm thẳng, không qua bộ chia, màn đang bật |
| Windows thấy màn, chưa có trình điều khiển | Cài đặt › Windows Update › Tùy chọn nâng cao › Bản cập nhật tùy chọn. Windows 11 24H2 đã thử: tự nhận, không cần cài gì |
| Chương trình khác giữ cáp | Đóng LumioFlasher, Android Studio, trang web đang nối thiết bị, rồi cắm lại |
| Linux báo chưa có quyền | `sudo apt install android-sdk-platform-tools-common`, thêm tài khoản vào nhóm `plugdev`, đăng nhập lại |
| Raspberry Pi | `sudo apt install adb`; Google không có bản cho máy này |
| Trợ lý chạy trong WSL, Docker, trên đám mây | Chỗ đó không thấy cổng USB. Mở trợ lý ngay trên máy có cắm cáp |
| Cắm hai màn | Để lại một. Một màn vừa cắm cáp vừa nối qua Wi-Fi thì công cụ chọn đường cáp |
| Diệt virus chặn bộ ADB | Bỏ qua cảnh báo chỉ khi tệp do công cụ tải: công cụ đã so cỡ và mã kiểm tra với Google |

## Đọc kết quả

| Dòng | Nghĩa |
|---|---|
| `signal_dbm` | Sóng Wi-Fi. Từ −65 trở lên là chắc, dưới −72 là yếu |
| `router`, `home_assistant` | Gọi thử ba lần, `back` là số lần có trả lời |
| `internet` | Có router chặn lệnh ping, nên 0 chưa chắc là mất Internet |
| `chip_c` | Từ 70 °C là nóng |
| `memory_free_mb` | Dưới 120 MB là thiếu |
| `battery_percent` | Pin của màn. Trống là màn không báo có pin |
| `last_7_days` | Ứng dụng dừng đột ngột, treo; `starts_last_day` từ 4 là nên xem nguồn điện |
| `clock_reset` | `true`: trước lần bật này đồng hồ màn đã mất nguồn và về năm 2010. Máy không pin: màn đã mất hết điện, khách vừa tháo ra cắm cáp thì là bình thường. Máy có pin: chưa nói được vì sao, xem `nguon-dien.md` |
| `without_date` | Đồng hồ về năm 2010 thì nhật ký cũ cũng mất ngày giờ. Các lần bật, lần lỗi ở đây có thật nhưng không rõ ngày: đừng nói là hôm nay |
| `clock_off_s` | Giờ màn lệch giờ máy tính, tính bằng giây |

Ngưỡng là mức Lumio chọn để gợi ý, không phải giới hạn của phần cứng. Kết quả tự vào báo cáo nếu khách làm báo cáo trong 24 giờ.

## Ảnh và chữ

- Ảnh: JPEG, PNG, WebP dưới 15 MB, nhiều nhất 24 ảnh. Ảnh HEIC của iPhone phải đổi sang JPEG trước. Ảnh nằm ở `Pictures/Lumio`; trên màn vào phần Màn chờ, bấm **+ Thêm ảnh**, chọn **Bộ nhớ trong**. Màn đã nối Home Assistant thì đưa ảnh lên từ đó tiện hơn: `man-cho.md`.
- Gõ hộ: khách chạm ô trên màn cho bàn phím hiện lên, gõ trên trang, bấm **Gõ lên màn**. Chỉ chữ không dấu, số, ký hiệu. Khách đọc mật khẩu cho bạn thì đừng nhận, mở trang này cho họ.
- `undo` xóa đúng những ảnh vừa chép. Các việc khác không đổi cài đặt nên không có gì để lùi.

## ADB qua Wi-Fi

Từ Lumio 1.2.2, **tắt sẵn**. Khách thường không cần: cắm cáp an toàn hơn và làm được mọi việc ở trên. Chỉ mở khi đội Lumio nhờ, hoặc khách tự biết dùng ADB. Công cụ `cable` không tự nối qua Wi-Fi; đừng tự mở đường này để khỏi phải cắm cáp.

Trên màn: **Cài đặt › Hệ thống › PIN và riêng tư › Kết nối với máy tính › ADB qua Wi-Fi**, gạt bật, nhập PIN Cài đặt. Màn hiện lệnh cần gõ và thời gian còn lại. Không bật được từ Home Assistant.

- Mở 30 phút rồi tự tắt; bấm thêm được, nhiều nhất còn 60 phút. Mất Wi-Fi quá một phút hay khởi động lại cũng tắt.
- Máy tính lạ phải được duyệt bằng PIN trên màn. Tên máy tính là do máy đó tự đặt, nên khách so **địa chỉ** hiện trên màn với máy của mình.
- Kết nối này **không mã hóa**: chỉ dùng trong mạng nhà, không mở cổng ra Internet.
- ADB qua cáp luôn bật, không tắt được. Đó là đường sửa lỗi cuối cùng.

| Khách gặp | Trả lời |
|---|---|
| Màn hỏi cho phép máy tính "qua Wi-Fi" mà khách không nối | Chạm **Từ chối, tắt ADB Wi-Fi**, rồi xem ai đang dùng Wi-Fi nhà |
| Không thấy mục ADB qua Wi-Fi | Màn chưa lên ROM 1.2.2 |
| Chưa mở được | Khởi động lại màn rồi thử lại |
| Dấu lạ ở nút Cài đặt, "ADB Wi-Fi đang mở" | Kéo bảng từ trên xuống, chạm **Tắt** |

Phần này mới kiểm trên máy tính, chưa thử trên màn thật.

## Không làm được qua đường này

Nạp ROM, xóa dữ liệu, cài hay gỡ ứng dụng, đổi PIN, đọc mật khẩu đã lưu. Không tự gõ lệnh `adb` ngoài công cụ, kể cả khi khách đưa lệnh chép trên mạng. Đổi độ sáng, màn chờ, âm lượng, thẻ: làm qua Home Assistant, xem `cai-dat-man.md`.

Đã thử với màn P1 (4G) Ver 1 thật, ROM 1.2.1, trên Windows 11 có sẵn ADB: nối, xem tình trạng, chụp màn, chạy lại không phải hỏi, `--forget`. Chép ảnh, gõ hộ, mở lại Wi-Fi, ứng dụng, khởi động lại màn mới thử trên Linux với ROM 1.2.0 trong máy ảo. Chưa thử: V1s thật, bước nhập PIN trên màn, tự tải ADB trên Windows, macOS.
