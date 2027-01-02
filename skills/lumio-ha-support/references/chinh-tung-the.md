# Chỉnh từng thẻ trên màn: hàng nút, phần hiện, hình, tên, màu

Mở tệp này khi: khách muốn một thẻ hiện ít hay nhiều thứ hơn, đổi thứ tự nút trên thẻ điều hòa hay đèn, đổi hình công tắc thành ấm điện hay máy bơm, đặt tên ngắn cho thẻ, đổi màu thẻ, bớt số lẻ của cảm biến, hỏi vì sao không có nút Tùy chỉnh.

Cần ứng dụng **1.2.2** trên màn và tiện ích **mới hơn 0.9.0**. Chưa đủ thì `tile --status` ghi rõ; cập nhật trước rồi hãy hứa. Thẻ Điện mặt trời có trang riêng: `chinh-the-dien-mat-troi.md`. Đổi cỡ thẻ, thêm thẻ, xếp trang: `bo-cuc-giao-dien.md`.

Ba đường: bạn chỉnh giúp rồi khách đồng ý; khách tự chỉnh trong Home Assistant; khách tự chỉnh ngay trên màn.

## Làm giúp khách bằng công cụ

1. `tile --status`: có màn nào, thẻ nào, loại thẻ đó chỉnh được gì (`kinds`), hình và màu nào dùng được. **Chỉ đề nghị thứ có trong đó**: danh sách do chính màn báo, mỗi bản ứng dụng mỗi khác.
2. `tile --tile "điều hòa phòng khách"` mở trang chọn. Khách đã nói rõ ý thì điền sẵn: `--set name="Ấm bếp" picture=kettle color=blue`. Nhiều màn thì thêm `--panel "Tên màn"`.
3. `wait tile`. Khách bấm **Đồng ý** thì thẻ trên màn mới đổi, không phải lưu bố cục. Nhờ khách nhìn lên màn.
4. Không vừa ý: `undo` trả đúng cách cũ, trên mọi màn vừa đổi. Muốn về như Lumio vẽ: `tile --tile … --plain`.

Hình trên trang do **chính màn vẽ**. Đừng tự vẽ lại thẻ hay tả bằng lời thay cho hình: sẽ lệch với màn. Màn đang mất kết nối thì trang không có hình, khách vẫn chọn được nhưng phải chờ màn có mạng mới đổi.

### Gợi ý vài kiểu cho khách chọn

Khách chưa biết muốn gì thì đưa 2 tới 4 kiểu, mỗi kiểu một lý do theo cách họ dùng phòng đó:

```json
{"ideas": [
  {"name": "Gọn cho phòng ngủ", "why": "chỉ nhiệt độ và gió, dễ chạm ban đêm", "look": {"rows": ["target", "blow"], "number": "set"}},
  {"name": "Đủ nút", "why": "đổi chế độ không cần mở trang lớn", "look": {"rows": ["target", "mode", "blow"]}}
]}
```

Lưu thành tệp rồi `tile --tile climate.phong_ngu --plan y-tuong.json`. Mã phải lấy từ `tile --status`. Một chỗ sai thì công cụ báo `not_on_tile` kèm những gì thẻ nhận.

| Mục của `--set` | Chữ trên trang | Ghi gì | Hợp với |
|---|---|---|---|
| `rows` | Hàng nút | mã, đúng thứ tự, cách nhau dấu phẩy | đèn, điều hòa, quạt, máy tạo ẩm |
| `hide` | Hiện trên thẻ | mã các phần **không** hiện | các loại còn lại, đồng hồ, thời tiết, cả nhà |
| `number` | Số lớn | `room` nhiệt độ phòng, `set` nhiệt độ đã đặt | điều hòa |
| `decimals` | Số lẻ | 0 tới 3 | cảm biến là số |
| `picture` | Hình | mã hình, như `kettle`, `pump`, `altar` | công tắc, ổ cắm |
| `name` | Tên trên thẻ | tối đa 40 chữ | mọi thiết bị |
| `color` | Màu khi đang bật | tên màu hoặc `#RRGGBB` | thẻ mà màu không nói lên trạng thái |

Để trống sau dấu bằng (`name=`) là bỏ mục đó, về như cũ.

## Khách tự chỉnh

**Trong Home Assistant**, cần tài khoản quản trị: dashboard Lumio › **Thiết bị** › chọn màn › chạm thẻ trong "Thẻ trên trang" › **Tùy chỉnh thẻ này** › chọn › **Xong**. Mở một thiết bị trong danh sách cũng có nút đó, khi thiết bị đang nằm trên màn. `tile --status --tile "tên thẻ"` có sẵn liên kết mở thẳng ở `edit_in_home_assistant`.

**Trên màn:** giữ thẻ › **Sửa** › **Tùy chỉnh** › chọn › **Xong**. Nút **Mặc định** đưa thẻ về như Lumio vẽ.

## Khách hay hỏi

| Thấy gì | Vì sao |
|---|---|
| Chọn hàng nút mà thẻ không hiện | Thẻ nhỏ quá. Phóng to thẻ trên màn; hàng đầu danh sách được ưu tiên |
| Chọn màu mà không thấy | Màu chỉ hiện khi thiết bị đang bật |
| Thẻ hiện lại đủ mọi thứ | Đang báo động hoặc mất kết nối. Hết thì thẻ theo lựa chọn của khách |
| Công tắc cổng không đổi được hình | Cố ý: thẻ của cửa, cổng, gara giữ nguyên hình và vẫn phải giữ nút 1 giây |
| Đổi tên trên thẻ mà Home Assistant vẫn tên cũ | Đúng vậy, tên này chỉ ở trên màn đó. Đổi ở mọi nơi thì dùng `rooms` |
| Màn khác không đổi theo | Mỗi màn có lựa chọn riêng. Trên trang có mục **Làm giống vậy trên màn khác** |
| Không có nút Tùy chỉnh | Ứng dụng trên màn cũ hơn 1.2.2, thiết bị chưa nằm trên màn đó, hoặc loại thẻ đó không có gì để chỉnh |

## Trong tự động hóa

```yaml
action: lumio_panel.set_card_look
data:
  device_id: <màn>
  cards:
    climate.phong_khach: {rows: [target, blow], number: set}
    switch.am: {name: Ấm bếp, picture: kettle}
    light.ban: null   # về mặc định
```

Chỉ ghi phần cần đổi. Một chỗ sai thì màn không đổi gì. Tối đa 200 thẻ được chỉnh trên một màn.

Mới thử với màn giả trên Home Assistant 2026.12.4, chưa thử trên màn thật.
