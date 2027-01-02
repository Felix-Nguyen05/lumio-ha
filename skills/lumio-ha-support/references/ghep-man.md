# Ghép màn Lumio, màn mất kết nối, đổi địa chỉ

Mở tệp này khi: thêm màn mới, không thấy màn, mã bị từ chối, màn báo ngoại tuyến, cứ khoảng 30 phút lại rớt một lần, đổi router, dựng Home Assistant mới.

## Ghép một màn mới

1. Trên màn: máy mới hiện sẵn mã ở bước Home Assistant. Máy đang dùng: chạm bánh răng cuối cột trái › **Kết nối** › **Ghép nối với Home Assistant**. Màn hiện mã 6 số, địa chỉ, cổng `8766` và mã QR.
2. Trên Home Assistant: Cài đặt › Thiết bị & dịch vụ › **Thêm** ở thẻ Lumio Panel vừa được phát hiện. Không có thẻ thì Thêm bộ tích hợp › Lumio Panel, nhập địa chỉ và cổng.
3. Nhập mã 6 số, chọn phòng, chọn có dùng trợ lý giọng nói không. Để sau cũng được.
4. Trang cuối liệt kê phần đã chạy và phần còn thiếu, có nút thêm trang Lumio vào thanh bên. Mở lại lúc nào cũng được: **Cấu hình** của màn › **Cài nhanh và kiểm tra**.

Khách phải đứng trước màn để đọc mã, trợ lý không làm thay được bước này. Trợ lý mở giúp trang `/config/integrations/dashboard/add?domain=lumio_panel`.

## Home Assistant không tự thấy màn

Ghép bằng địa chỉ trước cho xong việc, rồi mới tìm lý do.
- Màn và Home Assistant phải cùng mạng. Hay sai: màn nối Wi-Fi khách, router bật cách ly thiết bị (AP isolation), hai mạng VLAN khác nhau.
- Tự tìm cần mDNS. Bật "IGMP snooping"/"multicast to unicast" trong router, tắt AP isolation.
- Home Assistant trong Docker phải chạy `network_mode: host`.
- Home Assistant OS trong máy ảo libvirt nối mạng kiểu macvtap: thêm `trustGuestRxFilters='yes'` cho card mạng, hoặc đổi sang bridge.
- Kiểm từ máy tính: `avahi-browse -r _lumio-panel._tcp` (Linux) hoặc ứng dụng Discovery (macOS). Thấy màn mà không thấy `_home-assistant._tcp` thì lỗi ở phía máy Home Assistant.

## Mã không được nhận

| Báo gì | Làm gì |
|---|---|
| Mã ghép nối sai | Nhập mã đang hiện trên đúng màn đó. |
| Thử sai quá nhiều lần, chờ 30 giây | Chờ 30 giây, lấy mã mới. |
| Mở mục Ghép nối trên màn rồi thử lại | Trang ghép trên màn đã đóng. Mở lại trang đó, để yên trong lúc nhập. |
| Phiên bản Lumio Link chưa được hỗ trợ | Ứng dụng trên màn quá cũ, xem `cap-nhat-rom.md`. |
| Màn Lumio này đã được thêm | Màn đã có trong Thiết bị & dịch vụ. Mất kết nối thì xem phần dưới. |
| QR mở nhầm Home Assistant khác | Điện thoại đang lưu nhà cũ. Nhập mã 6 số trên đúng Home Assistant. |

## Màn báo ngoại tuyến, thực thể không khả dụng

1. Màn có điện và còn hiện Lumio không. Wi-Fi trên màn còn nối không.
2. Vừa mất điện hay khởi động lại router: chờ 5 phút, Home Assistant tự nối lại.
3. Địa chỉ đổi: Home Assistant thường tự tìm lại sau vài phút. Quá 10 phút thì đọc địa chỉ trên màn ở Cài đặt › Máy và cập nhật › Thông tin máy, rồi trên Home Assistant mở Lumio Panel › ba chấm của màn › **Cấu hình lại** › nhập địa chỉ. Không cần mã mới.
4. Để khỏi lặp lại: đặt địa chỉ cố định cho màn trong router.
5. Nhà có hai màn trở lên mà màn bị đòi ghép lại sau khi router đổi số: lên tiện ích 0.8.1.
6. Màn nối rồi ngắt liên tục ở nhà nhiều thiết bị: tiện ích 0.5.18 trở lên; nhà khoảng 1.300 thiết bị trở lên cần thêm ứng dụng 0.5.7 trên màn.
7. Rớt đều khoảng 30 phút một lần rồi tự nối lại: xem phần dưới.

### Rớt đều khoảng 30 phút một lần

Mỗi lần dưới nửa phút rồi màn tự nối lại. Mở lịch sử của một cảm biến của màn trong Home Assistant, xem các lần "không khả dụng" có cách đều nhau không.

- **Ứng dụng 1.2.1, đã ghép loa Bluetooth mà loa đang tắt hay ở xa**: nhiều khả năng do màn đi tìm loa, việc này chiếm sóng Wi-Fi 2,4 GHz. Bật loa lên, hoặc tắt công tắc ở **Cài đặt › Âm thanh › Loa Bluetooth**, rồi theo dõi vài giờ. Hết rớt là đúng lỗi này; lên ứng dụng 1.2.2 thì bật lại được.
- **Chưa từng ghép loa**: không phải lỗi này, vì loa Bluetooth tắt sẵn. Xem các mục 1 tới 6 ở trên và sóng Wi-Fi chỗ treo màn.

Nói thật với khách: nhịp tìm loa đo trên màn thật khớp với nhịp rớt, nhưng bản sửa trong 1.2.2 chưa chạy trên màn thật. Lên 1.2.2 mà vẫn rớt đều thì đóng gói báo cáo gửi đội Lumio.

## "Một màn khác đang ở địa chỉ này"

Router đã đưa số cũ cho máy khác. Cứ để màn bật, Home Assistant tự tìm. Sau 10 phút vẫn còn thì Cấu hình lại như trên.

## Màn báo không nối được Home Assistant

Màn hiện lý do và mã lỗi. Hay gặp: Home Assistant chưa khai địa chỉ nội bộ. Mở Cài đặt › Hệ thống › Mạng, đặt địa chỉ mạng nội bộ đúng với máy. Với https xem `ket-noi-dang-nhap.md`.

## Yêu cầu ghép lại (xác thực lại)

Xảy ra khi màn được nạp lại hoặc quyền bị thu hồi. Kiểm đúng màn rồi nhập mã mới. Khi được hỏi "Màn mới hay thay cho màn cũ?", chọn **màn cũ** để giữ mã thực thể, tự động hóa và cài đặt. Chỉ chọn Màn mới khi màn chưa từng ghép ở đây.

## Chuyển màn sang Home Assistant mới

1. Màn báo "Đã thu hồi quyền truy cập" thì bấm **Ghép lại**. Nhà cũ vẫn chạy thì vào Cài đặt (PIN) › Kết nối › Ghép nối.
2. Trên Home Assistant mới, thêm Lumio Panel và nhập mã. Đừng quét QR bằng điện thoại còn lưu nhà cũ.
3. Muốn mang theo cài đặt và cách xếp thẻ: xem `sao-luu-doi-may.md`, làm trước khi tắt nhà cũ.

## Nhiều màn

Mỗi màn ghép một lần, thành một mục riêng. Trang **Màn Lumio** trong dashboard Lumio quản lý tất cả.
