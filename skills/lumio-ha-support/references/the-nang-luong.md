# Thẻ năng lượng: nối cảm biến, số sai, thẻ trống

Mở tệp này khi: thẻ Điện mặt trời hoặc Điện nhà dùng trống, số âm dương ngược, kWh sai, khách hỏi cần cảm biến nào, muốn nối biến tần, đồng hồ điện, pin lưu trữ. Tiền điện xem `tien-dien-evn.md`.

## Màn Lumio lấy số từ đâu

Bình thường màn đọc từ **Home Assistant**. Hai nguồn, chọn ở Cấu hình của màn › **Cảm biến năng lượng**:
1. **Theo bảng Năng lượng** (nên dùng): sửa bảng Năng lượng của Home Assistant là màn đổi theo.
2. **Tự chọn cảm biến**: dùng khi bảng Năng lượng không hợp.

Một cài đặt cho cả nhà. Mục này chỉ hiện khi màn có ứng dụng hỗ trợ (1.0.0 trở lên).

## Màn đọc thẳng biến tần Luxpower (thử nghiệm)

Cần ứng dụng 1.2.1 và tiện ích 0.9.0 trở lên. Mới có hãng Luxpower. Nói rõ với khách: Lumio chưa chạy thử với biến tần thật, phải so số với màn của biến tần.

- Nhìn tem cục Wi-Fi cắm trên biến tần: **E-WIFI** thì đọc được, **E-WIFI ENC** thì không. Không tìm cách mở cục ENC.
- Khách làm trên màn: Cài đặt › Thiết bị trong nhà › **Điện mặt trời** › Thêm biến tần, đặt tên, nhập số sê-ri của cục Wi-Fi và của biến tần. Trợ lý không hỏi hai số này trong chat.
- **Chỉ nhập ở một màn.** Cục Wi-Fi phục vụ một máy mỗi lúc; đang dùng Solar Assistant hoặc tiện ích khác nối thẳng cục đó thì chọn một.
- **Nhà có nhiều biến tần:** nhập từng cái trên cùng một màn, tối đa 10. Thẻ trên màn hiện tổng cả nhà; một cái mất liên lạc thì thẻ ghi thiếu cái đó và để trống phần không tính được.
- Số mua hoặc bán gấp đôi công tơ: các biến tần đang đo cùng một chỗ. Trên trang Điện mặt trời, mục **Điện lưới của cả nhà**, chọn một biến tần. Trong bảng Năng lượng cũng chỉ giữ lưới của biến tần đó.
- Home Assistant tự có một thiết bị cho mỗi biến tần, mang tên khách đặt: công suất, kWh hôm nay và tổng, mức pin, điện áp, dòng, nhiệt độ, trạng thái, mã lỗi. Chạy `energy` để chọn chúng vào bảng Năng lượng, các màn khác nhờ vậy cũng có số. `energy` chỉ nối biến tần đầu tiên; `energy --status` liệt kê cảm biến của từng cái ở `lumio_inverters`, hướng dẫn khách thêm các cái còn lại thành mục riêng trong phần cấu hình của bảng Năng lượng. Các cảm biến này không tự lên màn chính.
- Dòng của pin, công suất và điện năng nhà dùng là số Lumio tính, không phải số đo.
- Cảm biến **Không khả dụng**: xem dòng trạng thái ở trang Điện mặt trời trên màn. "Đang bận" là máy khác giữ cục Wi-Fi. Trang đó đang chọn nguồn Home Assistant thì màn ngừng đọc biến tần, cảm biến cũng dừng.
- Lumio chỉ đọc, không đổi cài đặt nào của biến tần.

## Nối nhanh bằng công cụ

`energy` mở trang đã chọn sẵn cảm biến hợp nhất cho lưới, mặt trời, pin, thiết bị lẻ. Khách xem số đang chạy, sửa nếu sai, bấm lưu. Thiếu bộ đếm kWh thì công cụ tạo giúp từ cảm biến công suất. `undo` trả bảng Năng lượng như cũ và gỡ bộ đếm đã tạo. `energy --status` chỉ xem, không sửa gì.

## Hai thẻ và các kiểu hiển thị

Từ ứng dụng 1.0.0 có thẻ **Điện mặt trời** (9 kiểu) và **Điện nhà dùng** (6 kiểu). Thêm thẻ ở trang Thiết bị hoặc ngay trên màn, đổi kiểu trong trình sửa bố cục. Đổi kiểu không đổi số liệu.

### Kiểu Tự sắp: % pin, điện áp, dòng xả theo ý khách

Cần ứng dụng 1.2.1. Trên màn: giữ thẻ Điện mặt trời để sửa màn hình, bấm **Sửa**, rồi **Sắp ô số**. Chạm để thêm hoặc bỏ, kéo để đổi chỗ, thả vào ô lớn thì số đó to nhất. Chỉ sắp được trên màn, chưa sắp được trong Home Assistant.

- Điện áp và dòng của pin cần tiện ích 0.9.0. Lumio tự tìm trên thiết bị của pin trong bảng Năng lượng.
- Ô ghi **Chưa có cảm biến**, hoặc số sai: mở Cấu hình của màn › **Cảm biến năng lượng**, chọn **Pin lưu trữ: điện áp** và **Pin lưu trữ: dòng điện**. Dưới mỗi ô có ghi Lumio đang đọc cảm biến nào. Hai ô này chỉ hiện khi bảng Năng lượng đã khai pin.
- Đừng chọn cảm biến cài đặt như điện áp ngắt, điện áp thả nổi, dòng sạc tối đa.
- Dấu **≈** trước số A: không có cảm biến dòng, hoặc cảm biến lệch quá xa, nên màn tính từ công suất và điện áp.
- Thẻ nhỏ thì ít ô: 1×1 một ô, 2×2 bảy ô, to nhất chín ô. Ô ghi **Chờ chỗ** sẽ hiện khi thẻ to ra.

## Hai loại số, đừng nhầm

| | Công suất | Điện năng |
|---|---|---|
| Đơn vị | W, kW, MW | Wh, kWh, MWh |
| Nghĩa | Ngay lúc này | Cộng dồn |
| `device_class` | `power` | `energy` |
| `state_class` | `measurement` | `total_increasing` hoặc `total` |
| Dùng cho | Số đang chạy trên thẻ | kWh hôm nay, biểu đồ, tiền điện |

Cần cả hai thì thẻ mới đầy đủ. Chỉ có công suất thì tạo bộ đếm kWh (mục dưới).

## Cần cảm biến nào cho từng phần

| Phần của thẻ | Công suất | Điện năng |
|---|---|---|
| Mặt trời | Tổng công suất các dàn, tối đa 32 dàn | kWh sản xuất |
| Lưới | Một cảm biến hai chiều | kWh mua; kWh bán nếu có bán |
| Pin lưu trữ | Một cảm biến sạc/xả, và **% pin** | kWh sạc vào, kWh xả ra |
| Nhà dùng | Không bắt buộc, Lumio tự tính từ ba phần trên | Không bắt buộc |

Nhiều dàn thì chọn từng dàn, **đừng** chọn thêm cảm biến tổng: sẽ cộng hai lần.

## Dấu âm dương

Lumio và Home Assistant hiểu: **lưới dương = đang mua**, âm = đang bán. **Pin dương = đang xả**, âm = đang sạc.

Cách kiểm trong một phút: buổi tối, không có nắng, nhà đang dùng điện thì số lưới phải dương. Ngược lại thì chọn kiểu **Đảo ngược** (Inverted) ở mục đo công suất trong bảng Năng lượng, hoặc bật **Đảo chiều công suất lưới/pin** khi tự chọn cảm biến.

## Thẻ trống, "chưa có dữ liệu"

1. `energy --status` hoặc mở Cài đặt › Bảng điều khiển › Năng lượng: đã khai nguồn chưa.
2. Nguồn phải có **cảm biến công suất**, không chỉ kWh. Thiếu công suất thì biểu đồ Home Assistant vẫn có số nhưng thẻ trên màn không có số đang chạy.
3. Cảm biến đang "Không khả dụng": sửa thiết bị trước.
4. Recorder đang bật không: thiếu thì không có kWh hôm nay.
5. Màn ngoại tuyến hoặc ứng dụng cũ hơn 1.0.0.
6. Vừa nối xong: chờ tới 2 giờ cho thống kê đầu tiên. Home Assistant tính theo giờ.

## Cảm biến không hiện trong danh sách chọn

Bảng Năng lượng chỉ nhận cảm biến có đủ `device_class`, `state_class` và đơn vị đúng. Xem ở Công cụ › Trạng thái. Sửa:
- Thiết bị MQTT hoặc ESPHome: thêm `device_class`, `state_class` vào cấu hình.
- Cảm biến khác: tạo biến trợ giúp Template trỏ tới cảm biến cũ, chọn đúng Loại thiết bị, Lớp trạng thái, đơn vị.
- Công cụ › Thống kê có nút Sửa lỗi khi đơn vị từng bị đổi.

## Tạo bộ đếm kWh từ công suất

Công cụ làm giúp trong `energy`. Bằng tay: Cài đặt › Thiết bị & dịch vụ › Biến trợ giúp › Tạo › **Integral (Riemann)**: chọn cảm biến công suất, cách tính **Left**, tiền tố **k**, đơn vị thời gian **Giờ**, khoảng tối đa 1 phút. Cảm biến hai chiều thì tạo hai cảm biến template trước: một giữ phần dương, một giữ phần âm đã đổi dấu, rồi mỗi cái một bộ đếm.

Bộ đếm bắt đầu từ 0, không có số của quá khứ.

## kWh nhà dùng cao hơn thật, mục sửa chữa "Lumio chưa biết nhà có bán điện"

Nhà đang đẩy điện lên lưới trên 10 phút mà chưa khai bán. Chọn một cách:
- Nhà không có mặt trời hay pin: cảm biến bị ngược chiều, đảo lại.
- Có bán điện: khai kWh bán ở bảng Năng lượng, hoặc chọn ô điện năng bán / bật **Nhà có bán điện lên lưới** khi tự chọn.

## Số gấp đôi hoặc gấp nghìn

Gấp đôi: chọn cả cảm biến tổng lẫn cảm biến từng phần, hoặc đồng hồ tổng đã gồm ổ cắm con. Gấp nghìn: sai W và kW. Xem đơn vị ở Công cụ › Trạng thái.

## Số về 0 mỗi đêm

Bình thường với cảm biến kWh trong ngày. Cần `state_class: total_increasing` để Home Assistant hiểu việc về 0.

## Nối biến tần, đồng hồ điện vào Home Assistant

Tìm đúng hãng trong Cài đặt › Thiết bị & dịch vụ › Thêm bộ tích hợp trước, rồi mới tới cộng đồng.

| Loại | Đường nên thử |
|---|---|
| Có sẵn trong Home Assistant 2026.12: SolarEdge, Fronius, Enphase, SMA, Growatt, GoodWe, Solax, Solarman, Victron, Kaco, Zeversolar | Thêm bộ tích hợp, chọn đúng tên hãng |
| Luxpower có cục Wi-Fi tem E-WIFI | Để màn Lumio đọc thẳng (mục ở trên), hoặc tích hợp cộng đồng |
| Huawei, Deye, Sungrow và hãng khác | Tìm tích hợp cộng đồng trong Marketplace, hoặc đọc qua Modbus. Xem kho còn được cập nhật và đúng model rồi mới cài |
| Biến tần có cổng RS485/Modbus | Bộ chuyển RS485 sang Wi-Fi hoặc USB, tích hợp Modbus hoặc ESPHome. Cần đúng bảng thanh ghi của model |
| Kẹp dòng, ổ cắm đo điện (Shelly, Tuya, ESPHome) | Tích hợp của hãng hoặc Zigbee2MQTT |
| Công tơ EVN | Chưa có đường chính thức đọc thẳng. Dùng kẹp dòng ở tủ điện |

- Hãng nào có khóa API thì khách tự lấy ở trang của hãng và dán vào ô của Home Assistant, không dán vào chat. Mở giúp trang Thêm bộ tích hợp: `/config/integrations/dashboard/add?domain=<tên>`.
- **Lắp kẹp dòng, mở tủ điện, đấu dây 220 V là việc của thợ điện.** Trợ lý chỉ làm phần mềm.
- Không đoán thanh ghi Modbus. Sai thanh ghi ghi có thể đổi cài đặt biến tần: chỉ **đọc**, không ghi.
- Model không có đường nào: gợi ý làm báo cáo, ghi rõ hãng, model, phiên bản.
