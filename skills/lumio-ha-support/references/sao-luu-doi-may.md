# Sao lưu, đổi máy, đổi Home Assistant

Mở tệp này khi: màn hỏng phải thay, chuyển sang Home Assistant mới, lỡ xóa bố cục, muốn có bản lưu.

Hai loại bản lưu khác nhau: **của Home Assistant** (cả nhà) và **của từng màn Lumio** (cài đặt và cách xếp thẻ).

## Bản lưu của màn

Từ tiện ích 0.8.0, Home Assistant tự giữ bản lưu mỗi ngày và sau mỗi lần sửa. Bản đầu có khoảng 10 phút sau khi màn kết nối. Xem ở dashboard Lumio › **Màn Lumio** › **Sao lưu** (quản trị). Màn cần ứng dụng 1.1.0 trở lên.

Trong tệp có tên thiết bị và tên phòng. **Không có** PIN, mật khẩu Wi-Fi, mã truy cập, khóa trợ lý, và không có ảnh thêm ngay trên màn. Mục cần đồng ý như câu gọi trợ lý không tự bật lại.

## Màn hỏng, thay màn mới

Ghép màn mới, khi được hỏi "Dùng lại cài đặt của máy khác?" thì chọn màn cũ. Khoảng một phút là xong.

## Chuyển sang Home Assistant khác

1. Nhà cũ: Sao lưu › **Tải tệp về** cho từng màn.
2. Nhà mới: cài tiện ích, ghép màn, tạo phòng và thiết bị.
3. Nhà mới: Sao lưu › **Mở tệp đã tải**. Lumio dò theo chính thiết bị, rồi theo tên và phòng. Xem trước, chọn lại thứ chưa nhận ra, rồi khôi phục.
4. Không ưng thì **Hoàn tác**.

## Lỡ tay sửa hỏng bố cục

Mở Sao lưu, chọn bản trước lúc hỏng. Hoặc hành động `lumio_panel.restore_config` với `previous: true`.

| Báo gì | Nghĩa là |
|---|---|
| Chưa có bản sao lưu của màn Lumio này | Màn mới, chờ 10 phút hoặc gọi `backup_config`. |
| Chỉ có một bản, chưa có bản trước đó | Bỏ `previous`. |
| Màn chưa hỗ trợ sao lưu | Cập nhật màn. |

## Bản lưu của Home Assistant

Cài đặt › Hệ thống › Sao lưu: bật tự động hằng ngày, giữ 7 bản, thêm nơi lưu thứ hai. Tải **bộ khẩn cấp** chứa khóa mã hóa và cất ngoài máy đó.

Chuyển cả nhà sang máy mới: cài Home Assistant mới, ở màn đầu tiên chọn Khôi phục từ bản sao lưu. Cách này giữ luôn các màn đã ghép, chỉ cần địa chỉ mới cho màn nếu màn không tự tìm ra. Đừng để hai bản Home Assistant cùng chạy với cùng bộ Zigbee.

## Khôi phục bản sao lưu toàn bộ

Mọi thay đổi sau bản đó sẽ mất và Home Assistant khởi động lại. Luôn hỏi khách, nói rõ ngày của bản lưu. Chỉ hỏng một thứ thì sửa riêng thứ đó.
