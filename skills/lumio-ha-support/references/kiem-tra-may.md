# Màn có hỏng phần nào không: tự kiểm tra, chụp màn hình

Mở tệp này khi: khách nghi loa, micro, camera, cảm ứng hay Wi-Fi của màn bị lỗi, hoặc cần ảnh màn để gửi kèm báo lỗi.

Cả hai cần ứng dụng 1.2.1 và tiện ích 0.9.0.

## Tự kiểm tra máy

Phải có người đứng trước màn: Cài đặt › Máy và cập nhật › Thông tin máy › **Tự kiểm tra máy**. Chưa đầy một phút. Khách vuốt khắp màn, nghe ba tiếng bíp, nói hoặc vỗ tay, nhìn camera. Home Assistant không ra lệnh chạy từ xa được.

Kết quả xem ở trang của màn › Máy và cập nhật › **Kiểm tra máy**, hoặc cảm biến **Tự kiểm tra**: đạt, cần xem lại, lỗi, bỏ qua.

| Phần | Cần xem lại thì |
|---|---|
| Cảm ứng | Lau mặt kính, chạy lại. Vẫn một vùng không nhận: lỗi phần cứng, làm báo cáo. |
| Loa, micro | Tăng âm lượng, xem lỗ loa và lỗ mic có bị che. |
| Camera | Xem công tắc camera trong Cài đặt, rồi tới cửa camera. |
| Wi-Fi | Sóng yếu: xem `mang-homelab.md`. |
| Home Assistant | Xem `ghep-man.md`. |
| Nguồn điện | Xem `nguon-dien.md`. |
| Nhiệt độ | Tắt camera và cảnh động ở màn chờ, xem khe thoáng sau lưng. |

Tiếng và hình của bài kiểm không lưu, không gửi đi.

## Bộ nhớ trong

Cài đặt › Máy và cập nhật › Thông tin máy › **Bộ nhớ trong** (ứng dụng 1.2.1): còn trống bao nhiêu, máy ghi bao nhiêu mỗi ngày. Số ghi có sau khi máy chạy đủ một ngày.

- Còn dưới 1 GB: có thể không tải được bản cập nhật. Bỏ bớt ảnh màn chờ, theme, gói thẻ đã tải.
- Ghi quá 3 GB mỗi ngày: khởi động lại màn, vài ngày sau xem lại. Vẫn cao thì làm báo cáo. Mức 3 GB là ước lượng của Lumio, không phải giới hạn của chip.

## Chụp màn hình

Trang của màn › Máy và cập nhật, hoặc nút **Chụp màn hình** ở trang thiết bị. Chỉ quản trị viên. Chỗ nhập PIN, mã ghép và ô mật khẩu đã bị che; màn báo cho người đứng trước biết. Home Assistant chỉ giữ ảnh gần nhất trong bộ nhớ.

Không chụp được: màn đang tắt (bật sáng rồi thử lại), hoặc ứng dụng cũ hơn 1.2.1.

Trước khi gửi ảnh đi, khách xem lại: ảnh vẫn có tên phòng, tên thiết bị và hình camera nếu đang mở.
