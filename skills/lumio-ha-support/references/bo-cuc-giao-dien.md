# Xếp giao diện: dashboard, trang phòng, Trang chính của màn, chủ đề

Mở tệp này khi: khách muốn sắp lại giao diện, xin ý tưởng theo phòng, thêm trang Lumio, đổi chủ đề, chép giao diện sang màn khác. Ý tưởng theo thói quen từng phòng xem `goi-y-tung-phong.md`.

## Làm giao diện theo phòng bằng công cụ

`design` đọc thiết bị của từng phòng, vẽ ba phương án cho mỗi phòng và mở trang cho khách chọn:
- **Theo lúc dùng**: nhóm theo ngữ cảnh, ví dụ Xem phim, Đi ngủ.
- **Ít nút, nút to**: cho người lớn tuổi, trẻ nhỏ, khách.
- **Đủ mọi thứ**: mọi thiết bị của phòng.

Khách chọn từng phòng, ghi thêm mong muốn, tích tự động hóa muốn có, rồi bấm làm. Công cụ tạo một dashboard **mới**, không đè lên dashboard khách đang có, và có `undo`.

- Xem trước nhà có gì: `design --look`. Chỉ vài phòng: `--rooms "Phòng khách,Bếp"`.
- Khách mô tả riêng: viết ý tưởng của bạn thành tệp JSON và chạy `design --plan tệp.json`; khuôn nằm trong SKILL.md. Chỉ dùng thiết bị có thật trong kết quả `--look`.
- **Luôn vẽ trước, khách chọn rồi mới làm.** Khách nói "làm luôn đi" thì vẫn mở phác thảo, chỉ cần một lần bấm.

Nhiều thiết bị chưa có phòng hoặc tên khó hiểu thì xếp trước bằng `rooms`, xem `phong-ten-thiet-bi.md`.

## Trang chính của màn Lumio

Trang phác thảo có mục chọn màn và phòng để xếp Trang chính của màn đó. Công cụ nhớ cách xếp cũ và `undo` trả lại được.

Bằng tay: dashboard Lumio › **Thiết bị** › chọn màn ở đầu trang › Thêm, Bỏ, kéo thứ tự › **Lưu lên màn**. Ngay trên màn: bánh răng › **Giao diện** › **Mở**, kéo để đổi chỗ, chạm để đổi cỡ.

Lỗi "Bố cục trên màn vừa được đổi ở nơi khác": có người vừa sửa trên màn. Tải lại rồi làm lại, đừng ép.

## Thêm dashboard Lumio vào thanh bên

Nút **Thêm trang Lumio vào thanh bên** ở cuối bước ghép màn. Bằng tay: Cài đặt › Bảng điều khiển › Thêm bảng điều khiển › nhóm Bảng điều khiển cộng đồng › **Lumio**. Chưa thấy thì tải lại trang. Vẫn không có thì tạo dashboard trống, mở Trình soạn thảo cấu hình thô, dán:

```yaml
strategy:
  type: custom:lumio
```

## Dashboard Lumio có những trang nào

| Trang | Dùng để |
|---|---|
| Nhà | Việc cần để ý (khói, gas, rò nước, cửa mở, khóa chưa khóa, pin yếu), Hay dùng, ngữ cảnh, phòng, thứ đang bật, tắt cả phòng hay cả nhà có nút Bật lại |
| Phòng | Điều khiển từng phòng |
| Màn Lumio | Mọi màn: tình trạng, cập nhật, áp dụng chung, chép cài đặt, sao lưu, bảo trì, nhắn chữ |
| Thiết bị | Chọn thẻ cho màn (quản trị) |
| Kho giao diện | Chủ đề, bộ tiếng, bộ thẻ, màn chờ (quản trị) |
| Hướng dẫn | Tám việc hay hỏi, có ảnh |

## Trang Lumio trống hoặc báo lỗi

- "Chưa có khu vực nào": tạo phòng và gán thiết bị.
- "Timeout waiting for strategy element": lên tiện ích 0.7.0 trở lên, tải lại bằng Ctrl+F5.
- Mục **Hay dùng** trống: mới cài thì chưa có số liệu, bấm một thiết bị hai lần là có.
- Dashboard chỉ hiện lỗi sau khi gỡ tiện ích: xóa dashboard đó.

## Chủ đề, màu, bộ tiếng, bộ thẻ

- Kho giao diện: biểu tượng bảng màu trên cùng dashboard Lumio. Xem thử, áp dụng cho một màn hay cả nhà, có **Hoàn tác**. Bộ thẻ, màn chờ và mục Theo dịp cần ứng dụng 1.2.0.
- Màu nhấn: trang của màn › Giao diện, 16 màu, thêm Sắc độ và Đậm nhạt.
- Khóa cửa, báo động, khói, gas, rò nước luôn giữ hình của máy, bộ thẻ nào cũng vậy.
- Muốn theme **Lumio** cho cả Home Assistant: `configuration.yaml` cần `frontend: themes: !include_dir_merge_named themes`. Đang dùng `!include_dir_named` thì không có.

## Chép giao diện sang màn khác

Trang Màn Lumio › **Chép sang…** › chọn màn và phần cần chép: bố cục, màu, màn chờ, hình nền. Có xem trước, có **Hoàn tác** trong 7 ngày. Tên, phòng, âm lượng, PIN, Wi-Fi, ngôn ngữ không đổi. Ảnh thêm ngay trên màn nhận mà bị xóa thì không lấy lại được.

## Chế độ đơn giản cho khách, người già

Trang của màn › Giao diện › Chế độ đơn giản: 4 tới 6 ô lớn. Tự động hóa: `lumio_panel.set_simple_mode`.
