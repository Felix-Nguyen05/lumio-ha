# Lộ trình Lumio Panel

[English](roadmap.md) · [Nhật ký thay đổi](../CHANGELOG.vi.md) · [Các bản phát hành](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [README](../README.vi.md)

Tích hợp Lumio Panel cho Home Assistant đang ở đâu, đang làm gì và sau đó là gì.

| | |
|---|---|
| **Phiên bản hiện tại** | [0.10.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.10.0), phát hành 03/01/2027 |
| **Yêu cầu** | Home Assistant Core 2026.11.0 trở lên |
| **Bản mới tới bạn bằng cách nào** | Home Assistant báo ở **Cài đặt → Cập nhật** khi Lumio Panel được cài từ Marketplace |
| **Cập nhật ROM qua Home Assistant** | Mở cho cả bốn đời máy đang chạy ROM 1.0.0 trở lên, cần Lumio Panel 0.6.0 trở lên. V1s Ver 2 đã thử trên máy thật; V1s Ver 1, P1 (4G) Ver 1 và P1 (4G) Ver 2 mới thử trong máy ảo |
| **Trang cập nhật lúc** | 03/01/2027, theo từng bản phát hành |

## Đang làm, kế tiếp, sau này

**Đang làm** là việc đang được viết hoặc kiểm thử. **Kế tiếp** là việc đã lên kế hoạch, làm ngay sau đó. **Sau này** là ý tưởng chúng tôi định làm; thứ tự có thể đổi. Không mục nào có ngày hẹn: một mục được phát hành khi qua kiểm thử.

| Mảng | 🔨 Đang làm | ⏭️ Kế tiếp | 💡 Sau này |
|---|---|---|---|
| **Thiết bị trong mạng nhà** | Chạy thử với thiết bị Tuya thật và biến tần Luxpower thật | | |
| **Dashboard và ô xem trước** | | Ô xem trước dùng cảm biến chất lượng không khí và số liệu trong nhà của chính panel | Nền đổi theo thời điểm trong ngày |
| **Tính năng trên panel** | | | Popup chuông cửa và cổng trên panel<br>Ghép nối bằng mã QR trên tem máy |
| **Phân phối** | Vào danh mục mặc định của Marketplace (HACS), đang chờ duyệt | | |

## Vừa phát hành

| Phiên bản | Ngày | Thay đổi |
|---|---|---|
| [0.10.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.10.0) | 03/01/2027 | Nút Gọi giúp trên màn; chỉnh được mọi thẻ, trong Home Assistant hoặc trên màn; mức pin và trạng thái sạc của màn; khởi động lại cả màn từ Home Assistant chạy được; chạm thẻ ổ cắm, công tắc là bật tắt ngay. Phần lớn cần Lumio Panel 1.2.2 |
| [0.9.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.9.0) | 01/01/2027 | Báo khói, gas, khí CO, rò nước lặp lại tới khi có người bấm Đã biết; hẹn giờ bằng giọng nói; thông báo cho cả nhà; thực thể Trợ lý cho mỗi màn; tự kiểm tra máy, chụp màn hình của panel; thẻ Điện mặt trời tự sắp, chỉnh trong Home Assistant hoặc trên màn; thử nghiệm: một hay nhiều biến tần Luxpower do màn đọc thẳng, thiết bị Tuya trong mạng nhà |
| [0.8.1](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.8.1) | 01/01/2027 | Màn không còn bị đòi ghép lại khi địa chỉ mạng của nó chuyển sang màn khác |
| [0.8.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.8.0) | 01/01/2027 | Sao lưu từng màn để đổi máy hoặc đổi Home Assistant; gọi thoại giữa các màn; danh sách giọng trợ lý, nghe thử rồi mới chọn; thêm được nhiều loại thẻ hơn; chọn thẻ nào chạm vào thì mở toàn màn hình; cập nhật tiện ích ngay trên màn; màn chính tự xếp không còn thẻ bị cắt ở mép. Nhiều mục cần Lumio Panel 1.2.1 |
| [0.7.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.7.0) | 01/01/2027 | Mỗi màn có trang quản lý riêng, chọn bằng hình; chép cài đặt và nhắn chữ giữa các màn; chế độ bảo trì; trợ lý giọng nói tự cài, trả lời nhanh hơn, chọn được câu gọi có sẵn; mục Hay dùng ở trang Nhà; trang Hướng dẫn và ảnh minh họa; nhiệt độ của máy; trang Lumio không còn lúc mở được lúc không |
| [0.6.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.6.0) | 31/12/2026 | Trang Nhà và trang Màn Lumio, quản lý mọi panel một chỗ; thiết bị chưa gán phòng không tự lên màn chính, có công tắc Cho phép tất cả; kho giao diện có thêm bộ tiếng; Tắt tất cả không còn tắt nhầm màn Lumio; cổng và gara giữ nút một giây mới mở |
| [0.5.21](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.21) | 27/12/2026 | Nhận ra Lumio Core 1.0.0, không mời bản cập nhật mà panel chưa cài được; chính sách riêng tư nói rõ mục đăng ký máy với Lumio |
| [0.5.20](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.20) | 27/12/2026 | Trang Thiết bị trong bảng điều khiển Lumio; mở khóa, cửa, cổng bằng giọng nói tắt sẵn, quản trị viên cho phép mới dùng được; câu nói không còn bị bỏ qua không trả lời; panel nạp lại lấy lại được cài đặt và ảnh |
| [0.5.19](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.19) | 25/12/2026 | Panel này không còn đổi được bố cục hay cài đặt nhạy cảm của panel khác; tiền điện theo 5 bậc giá sinh hoạt áp dụng từ 01/11/2026; thẻ camera chạy pin chỉ tải hình khi chạm (Lumio Panel 1.0.0) |
| [0.5.18](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.18) | 24/12/2026 | Panel ở nhà nhiều thiết bị không còn nối rồi ngắt liên tục; panel nhận đúng cổng và địa chỉ Home Assistant đang dùng |
| [0.5.17](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.17) | 24/12/2026 | Lumio không còn tự tạo dashboard, không đụng theme và mục Google Gemini của bạn; thẻ cập nhật không còn đứng ở "đang cài" |
| [0.5.16](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.16) | 22/12/2026 | Lumio Core chỉ cập nhật cùng ROM |
| [0.5.15](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.15) | 22/12/2026 | Sửa phần mô tả của hành động hình nền |
| [0.5.14](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.14) | 22/12/2026 | Dashboard không còn hiện lỗi gốc của Home Assistant; bố cục lưới mịn, hình nền màn chính và hai công tắc thanh bên cho Lumio Panel 0.5.6 |
| [0.5.13](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.13) | 11/12/2026 | Cập nhật ROM nhận biết Sunmi P1 (4G) |
| [0.5.12](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.12) | 05/12/2026 | Giọng Nhanh dùng Piper cục bộ; tùy chọn nhận giọng Google Cloud |
| [0.5.11](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.11) | 05/12/2026 | Lệnh giọng nói tiếng Việt nhanh hơn: độ sáng, tốc độ quạt, rèm, nhiệt độ phòng |
| [0.5.10](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.10) | 05/12/2026 | Thẻ không còn lỗi khi lần vẽ đầu thiếu dữ liệu |
| [0.5.9](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.9) | 05/12/2026 | Cập nhật hệ thống đi theo đời bo của từng panel |
| [0.5.8](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.8) | 05/12/2026 | Thẻ dashboard làm ít việc hơn mỗi lần trạng thái đổi |
| [0.5.7](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.7) | 04/12/2026 | Dashboard Lumio hiện bản đang cài và nút **Cập nhật ngay** |
| [0.5.6](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.6) | 04/12/2026 | Thông báo "đã cập nhật" còn sau khi khởi động lại; blueprint và câu lệnh Assist đi kèm Lumio Panel tự lên bản mới; bấm chạy tay khi không có bản mới thì không còn khởi động lại Home Assistant |
| [0.5.5](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.5) | 04/12/2026 | Ô xem trước màn hình chờ vẽ đồng hồ Số lớn đúng cỡ như trên panel |
| [0.5.4](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.4) | 04/12/2026 | Ô đồng hồ lớn không còn đè lên cột thời tiết khi dùng phông chữ rộng |
| [0.5.3](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.3) | 04/12/2026 | Thẻ phòng vừa bề rộng điện thoại; ô dễ đọc ở theme sáng; ô xem trước sát với panel hơn |
| [0.5.2](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.2) | 04/12/2026 | Blueprint tự cập nhật; màn hình trống và màn hình lỗi theo kiểu Lumio; theme chỉ áp cho dashboard Lumio |
| [0.5.1](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.1) | 04/12/2026 | Sửa lỗi kiểm tra của `set_screensaver` |
| [0.5.0](https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.5.0) | 04/12/2026 | Mặt đồng hồ và cảnh cho màn hình chờ; thông báo cập nhật ROM rõ ràng |
| 0.4.0 | 03/12/2026 | Màu chủ đề; màn hình chờ tùy biến |

Mọi bản phát hành, với đầy đủ chi tiết, có trong [nhật ký thay đổi](../CHANGELOG.vi.md).

## Dòng thời gian

```mermaid
timeline
    title Lumio Panel cho Home Assistant
    section Đã phát hành
        0.4 : Màu chủ đề : Màn hình chờ tùy biến
        0.5.0 : Mặt đồng hồ và cảnh : Thông báo cập nhật ROM
        0.5.2 : Blueprint tự cập nhật : Màn hình trống và lỗi
        0.5.3 đến 0.5.5 : Thẻ phòng trên điện thoại : Tương phản theme sáng : Ô xem trước khớp panel
        0.5.6 : Thông báo sau khởi động lại : Blueprint tự lên bản mới
        0.5.7 : Cập nhật ngay trên dashboard
        0.5.8 : Thẻ dashboard nhẹ hơn
        0.5.9 : Cập nhật hệ thống theo đời bo
        0.5.10 : Thẻ chịu được dữ liệu thiếu
        0.5.11 : Lệnh giọng nói tiếng Việt nhanh hơn
        0.5.12 : Giọng Piper cục bộ : Tùy chọn nhận giọng Google Cloud
        0.5.13 : Kênh ROM Sunmi P1 (4G)
        0.5.14 : Dashboard mở được ở mọi thẻ : Bố cục lưới mịn : Hình nền màn chính
        0.5.17 : Bạn tự thêm dashboard : Mục Gemini của bạn được giữ nguyên
        0.5.18 : Panel giữ kết nối ở nhà lớn : Theo đúng cổng Home Assistant
        0.5.19 : Panel không chiếm quyền nhau : Giá điện mới : Camera chạy pin được nghỉ
        0.5.20 : Trang Thiết bị : Giọng nói không tự mở cửa : Nạp lại vẫn lấy lại cài đặt
        0.6.0 : Trang Nhà và Màn Lumio : Lọc thiết bị chưa gán phòng : Bộ tiếng
        0.7.0 : Trang riêng của từng màn : Trợ lý tự cài : Chế độ bảo trì : Nhắn chữ giữa các màn
        0.8.0 : Sao lưu để đổi máy : Gọi thoại giữa các màn : Chọn giọng trợ lý
        0.9.0 : Báo động tới khi có người bấm : Hẹn giờ bằng giọng nói : Thông báo cho cả nhà
        0.10.0 : Nút Gọi giúp : Chỉnh từng thẻ : Pin của màn
    section Đang làm
        Phân phối : Vào danh mục mặc định
        Thiết bị trong nhà : Thử với Tuya và biến tần thật
    section Kế tiếp
        Đã lên kế hoạch : Cảm biến của panel trong ô xem trước
    section Sau này
        Ý tưởng : Popup chuông cửa : Nền theo thời điểm : Ghép nối bằng QR
```

## Cách chúng tôi phát hành

- **Một bản sửa, một phiên bản.** Bản sửa nào xong thì phát hành riêng bản đó, không chờ việc khác.
- **Kiểm thử trước khi phát hành.** Mỗi phiên bản qua trọn bộ kiểm thử và một lượt kiểm tra độc lập trước khi công bố.
- **Ghi chú phát hành nói rõ thay đổi.** Mỗi bản liệt kê phần sửa lỗi, cải tiến và tính năng mới.
- **Bạn quyết định.** Home Assistant báo khi có phiên bản mới. Tự động cài là tùy chọn, qua blueprint tự cập nhật.

```mermaid
flowchart LR
    A[Ý tưởng hoặc báo lỗi] --> B[Đã lên kế hoạch]
    B --> C[Đang làm]
    C --> D[Kiểm thử và soát lại]
    D -->|đạt| E[Phát hành thành phiên bản riêng]
    D -->|chưa đạt| C
    E --> F[Home Assistant báo có bản mới]
```

## Cho chúng tôi biết bạn cần gì

Mở một issue tại [trang báo lỗi](https://github.com/Felix-Nguyen05/lumio-ha/issues) để báo sự cố hoặc đề xuất tính năng. Báo cáo có số phiên bản tích hợp và ảnh chụp màn hình sẽ được xử lý nhanh nhất.
