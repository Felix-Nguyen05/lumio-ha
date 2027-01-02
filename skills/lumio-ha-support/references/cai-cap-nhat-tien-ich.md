# Cài, cập nhật, tự cập nhật, gỡ tiện ích Lumio Panel

Mở tệp này khi: khách chưa có tiện ích Lumio trong Home Assistant, muốn lên bản mới, muốn tự cập nhật ban đêm, hoặc cài bị lỗi.

Theo tiện ích 0.10.0, kho công khai `https://github.com/Felix-Nguyen05/lumio-ha`, giấy phép Apache-2.0.

## Cần có gì

- Home Assistant **2026.11.0 trở lên**, tài khoản quản trị. Cũ hơn thì cập nhật Home Assistant trước.
- Không cần card hay tiện ích bên thứ ba nào (button-card, Mushroom, card-mod…).
- Khu vực (phòng) đã tạo và thiết bị đã gán phòng, để thẻ tự lên đúng trang.

## Cài bằng công cụ

`check` ra mục `lumio.install` › khách đồng ý trong `review` › `fix`. Công cụ cài qua Marketplace của Home Assistant rồi kiểm lại phiên bản. Lần cài mới không cần khởi động lại; lần cập nhật thì cần.

## Marketplace đòi nhận cảnh báo hoặc nối GitHub

Home Assistant chỉ cho chủ nhà bấm hai bước này, trợ lý không bấm thay. Công cụ dừng lại và đưa đường dẫn:
1. Mở Cài đặt › Marketplace, đọc và nhận cảnh báo về tiện ích cộng đồng.
2. Nối GitHub: màn hình hiện một mã, mở trang GitHub được chỉ, nhập mã. Tài khoản GitHub miễn phí là đủ.
3. Quay lại, chạy `review` và `fix` lần nữa.

## Cài bằng tay qua Marketplace

1. Cài đặt › Marketplace › Add from link › `https://github.com/Felix-Nguyen05/lumio-ha`, loại Integration.
2. Chọn Cài đặt trên trang Lumio Panel. Khởi động lại nếu mục Sửa chữa yêu cầu.

Từ Home Assistant 2026.11, Marketplace thay cho HACS. Add from link chính là Custom repositories trước đây.

## Cài từ tệp ZIP

Dùng khi không có Marketplace. Tải `lumio_panel.zip` ở trang Releases của kho, giải nén nội dung vào `/config/custom_components/lumio_panel/` sao cho `manifest.json` nằm ngay trong thư mục đó, rồi khởi động lại. Cài kiểu này thì **không được báo bản mới và không tự cập nhật được**. Chuyển sang Marketplace sau vẫn giữ nguyên màn đã ghép.

## Kiểm phiên bản

`check --only lumio` cho biết bản đang chạy và bản mới nhất. Xem bằng tay: Cài đặt › Thiết bị & dịch vụ › Lumio Panel.

## Tự cập nhật ban đêm

Mục `lumio.auto_update` hỏi khách có bật không, **giờ nào** (mặc định 03:00) và có khởi động lại Home Assistant sau khi cài không. Công cụ tạo một tự động hóa từ blueprint "Lumio · Tự cập nhật tiện ích":
- Chỉ chạy khi có bản mới. Không chạy khi đang sao lưu, khôi phục hoặc đang cài bản khác.
- Chờ cài tối đa 15 phút. Cài lỗi thì chỉ báo, không khởi động lại.
- Khởi động lại làm nhà thông minh dừng vài phút. Tránh giờ có tự động hóa quan trọng.
- Tắt hoặc đổi giờ: Cài đặt › Tự động hóa và cảnh › mục Lumio đó; hoặc `undo` nếu vừa tạo.

Chỉ dùng được khi cài qua Marketplace, vì cần thực thể `update.lumio_panel`.

## Cập nhật xong mà vẫn báo bản cũ

Chưa khởi động lại Home Assistant. Khởi động lại rồi tải lại trang bằng Ctrl+F5. Ứng dụng điện thoại: Cài đặt › Ứng dụng đồng hành › Gỡ lỗi › Đặt lại bộ nhớ đệm giao diện.

## Cập nhật tiện ích ngay trên màn Lumio

Màn có ứng dụng 1.2.1 trở lên: Cài đặt › Máy và cập nhật › Cập nhật, có hỏi mã PIN. Cập nhật xong phải bấm thêm Khởi động lại Home Assistant.

## Gỡ tiện ích

1. Để màn đang bật. Thiết bị & dịch vụ › Lumio Panel › ba chấm › Xóa từng màn.
2. Marketplace › Lumio Panel › Gỡ (cài ZIP thì xóa thư mục `custom_components/lumio_panel`), rồi khởi động lại.
3. Xóa dashboard Lumio ở Cài đặt › Bảng điều khiển; Lumio không tự xóa.

## Lỗi hay gặp khi cài

| Báo gì | Làm gì |
|---|---|
| Không thấy Lumio trong Marketplace | Kho chưa nằm trong danh mục mặc định: dùng Add from link. |
| "Integration not found" sau khi chép ZIP | Sai chỗ giải nén: `manifest.json` phải nằm ngay trong `lumio_panel`. Khởi động lại. |
| Không có `update.lumio_panel` | Cài bằng ZIP. Cài lại qua Marketplace. |
| Lỗi 403 hay rate limit của GitHub | Chờ một giờ, kiểm mục nối GitHub trong Marketplace. |
