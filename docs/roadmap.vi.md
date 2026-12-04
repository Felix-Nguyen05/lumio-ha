# Lộ trình Lumio Panel

[English](roadmap.md) · [Nhật ký thay đổi](../CHANGELOG.vi.md) · [README](../README.vi.md)

Trang này cho biết tích hợp Lumio Panel cho Home Assistant đang ở đâu và sắp làm gì. Mỗi bản sửa được phát thành một phiên bản riêng ngay khi qua kiểm thử, nên bảng dưới đây đổi thường xuyên. Các mục ở cột **Kế tiếp** và **Sau này** là dự định: thứ tự có thể đổi và chưa có ngày.

Cập nhật lần cuối: 04/12/2026 · phiên bản hiện tại: **0.5.5**

## Bảng lộ trình

| ✅ Đã phát hành | 🔨 Đang làm | ⏭️ Kế tiếp | 💡 Sau này |
|---|---|---|---|
| **0.5.5** Ô xem trước màn chờ vẽ đồng hồ Số lớn đúng cỡ panel<br>**0.5.4** Ô đồng hồ hết đè chữ với phông rộng (xếp dọc dưới 600 px)<br>**0.5.3** Thẻ phòng trên điện thoại hết đè chữ; ô dễ đọc ở theme sáng | Thông báo cập nhật còn sau khi khởi động lại; blueprint đi kèm tự lên bản mới | Ô xem trước dùng đúng cảm biến không khí và số trong nhà của panel | Popup chuông cửa và mở cổng trên panel |
| **0.5.2** Blueprint tự cập nhật; màn trạng thái trống và lỗi kiểu Lumio; theme chỉ áp cho dashboard Lumio | Dòng phiên bản và nút **Cập nhật ngay** trên dashboard Lumio | Kênh cập nhật ROM theo đời máy (V1s Ver 1, V1s Ver 2) | Nền thay đổi theo giờ trong ngày |
| **0.5.1** Sửa lỗi kiểm tra của `set_screensaver` | Vào danh mục mặc định của Marketplace (HACS), đang chờ duyệt | Thêm kiểm thử cho blueprint tự cập nhật | Quản lý album ảnh từ Home Assistant |
| **0.5.0** Kiểu đồng hồ và cảnh màn chờ; thông báo cập nhật ROM rõ ràng | | | Ghép nối bằng mã QR trên tem máy |

## Dòng thời gian

```mermaid
timeline
    title Lumio Panel cho Home Assistant
    section Đã phát hành
        0.4.0 : Màu chủ đề : Màn chờ tùy biến
        0.5.0 : Kiểu đồng hồ và cảnh : Thông báo cập nhật ROM
        0.5.1 : Sửa lỗi kiểm tra
        0.5.2 : Blueprint tự cập nhật : Màn trạng thái trống và lỗi : Theme chỉ cho dashboard Lumio
        0.5.3 : Sửa hiển thị trên điện thoại : Tương phản theme sáng : Ô xem trước sát panel hơn
        0.5.4 : Sửa ô đồng hồ với phông rộng
        0.5.5 : Cỡ đồng hồ Số lớn ở ô xem trước
    section Đang làm
        0.5.x : Chi tiết ô xem trước : Cập nhật ngay trên dashboard : Vào danh mục
    section Kế tiếp
        Dự định : Cảm biến của panel trong ô xem trước : Kênh ROM theo đời máy
    section Sau này
        Ý tưởng : Popup chuông cửa : Nền theo giờ : Quản lý album : Ghép bằng QR
```

## Một mục đi qua các bước nào

```mermaid
flowchart LR
    A[Ý tưởng hoặc báo lỗi] --> B[Lên kế hoạch]
    B --> C[Đang làm]
    C --> D[Kiểm thử và soát]
    D -->|đạt| E[Phát thành một phiên bản riêng]
    D -->|chưa đạt| C
    E --> F[Home Assistant báo có bản cập nhật]
```

## Cho chúng tôi biết bạn cần gì

Mở một issue tại [trang theo dõi lỗi](https://github.com/Felix-Nguyen05/lumio-ha/issues) để báo lỗi hoặc đề xuất tính năng. Báo cáo có ghi phiên bản tích hợp và ảnh chụp màn hình sẽ được xử lý nhanh nhất.
