# Thiết bị Tuya trong mạng nhà (thử nghiệm)

Mở tệp này khi: khách muốn đưa đèn, công tắc, rèm, điều hòa Tuya hoặc Smart Life vào Home Assistant qua Lumio, hoặc thiết bị Tuya không chạy.

Cần tiện ích 0.9.0 và ít nhất một màn Lumio đã ghép. Nói rõ với khách đây là phần **thử nghiệm**: mới chạy với thiết bị giả lập, chưa thử đủ thiết bị thật.

## Cách thêm

Khách tự làm, cần app Smart Life hoặc Tuya Smart trên điện thoại:
1. Cài đặt › Thiết bị & dịch vụ › **Lumio Panel** › nút thêm › **Thiết bị Tuya trong nhà**.
2. Trong app Tuya: Tôi › bánh răng › Tài khoản và bảo mật › **User Code**, nhập mã đó vào Home Assistant. Đừng gửi mã vào chat.
3. Trong app Tuya bấm **+** › **Quét**, quét mã đang hiện, xác nhận. Quay lại Home Assistant bấm **Gửi**.
4. Trang cuối cho biết thiết bị nào chạy được.

Từ app Lumio Panel 1.2.1, khách làm được ngay trên màn: **Cài đặt › Thiết bị trong nhà › Thiết bị Tuya**. Trang đó quét mã, báo thiết bị nào đang nối hay không trả lời, tìm lại trong mạng, đổi tên, chọn phòng. Không thấy mục này thì app cũ hơn 1.2.1, hoặc màn đang dùng không có Home Assistant. Trang ghi cần cập nhật tiện ích thì tiện ích cũ hơn 0.9.0.

Internet chỉ cần lúc quét. Lumio đọc khóa của từng thiết bị một lần rồi đăng xuất khỏi tài khoản Tuya; khóa chỉ nằm trong Home Assistant của khách.

## Loại nào chạy

| Chạy trong nhà | Vẫn dùng app Tuya |
|---|---|
| Đèn, công tắc, ổ cắm, rèm, cửa cuốn, điều hòa, cảm biến cắm điện; cảm biến qua hub Tuya | Camera, khóa cửa, hồng ngoại, robot hút bụi, cảm biến Wi-Fi chạy pin, thiết bị chỉ có Bluetooth |

Quạt mới bật tắt được, chưa chỉnh tốc độ. Cầu dao thông minh chỉ nằm ở trang thiết bị, để "tắt hết" không cắt điện cả nhà.

## Không chạy

- Thiết bị **chưa thấy trong mạng**: phải cùng mạng với Home Assistant. Mạng khách hoặc VLAN riêng thì Lumio không tự thấy.
- Đang dùng **LocalTuya** hoặc **Tuya Local**: phần lớn thiết bị chỉ nhận một kết nối. Chọn một, tắt cái kia.
- Mỗi thiết bị hiện **hai lần**: đang cài song song tích hợp Tuya của Home Assistant.
- Mới mua thêm, hoặc ghép lại thiết bị trong app Tuya: khóa đã đổi. Mở mục Tuya › **Cấu hình lại**, quét lần nữa, hoặc bấm **Quét mã lại** trên màn.
- Rèm chạy ngược: đổi chiều động cơ trong app Tuya.

## Còn gửi gì về Tuya không

Lệnh từ Lumio thì không đi qua máy chủ Tuya. **Chính thiết bị vẫn tự báo về đó.** Muốn dừng hẳn thì chặn internet của chúng ở bộ định tuyến; khi đó app Tuya ngừng điều khiển, Lumio vẫn chạy.
