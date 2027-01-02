# Chỉnh thẻ Điện mặt trời: sắp ô số, hình ngôi nhà, chọn cảm biến

Mở tệp này khi: khách muốn thẻ Điện mặt trời hiện % pin, điện áp, dòng xả hay số khác theo ý họ; đổi số nào to nhất; đổi chỗ các ô; đổi hình ngôi nhà cho giống nhà họ; một ô ghi "Chưa có cảm biến", "Chờ chỗ", gạch ngang hay dấu ≈. Nối cảm biến lần đầu, số âm dương ngược, kWh sai: xem `the-nang-luong.md`.

Cần ứng dụng **1.2.1** trên màn. Điện áp, dòng của pin và trình sắp thẻ trong Home Assistant cần thêm tiện ích **0.9.0**.

Ba đường, khách thích đường nào thì theo đường đó: bạn sắp giúp rồi họ đồng ý; họ tự kéo thả trong Home Assistant bằng chuột hoặc điện thoại; họ tự sắp ngay trên màn.

## Làm giúp khách bằng công cụ

1. `solar --status`: thẻ nằm ở trang nào, đang hiện gì, số nào nhà đã có cảm biến (`ready`), số nào còn thiếu và cần gì.
2. Hỏi khách một câu: **số nào quan trọng nhất** và muốn xem thêm số gì. Chưa biết chọn thì gợi ý theo bảng ở dưới.
3. `solar --parts soc,volt,amp` mở trang phác thảo với số thật của nhà. Số đầu là ô to. Trang có thêm các mẫu sẵn và hai nút **Đồng ý**, **Từ chối**. Khách bấm rồi màn mới đổi.
4. `wait solar`, nhờ khách nhìn lên màn. Không vừa ý: `undo`, hoặc chạy lại với thứ tự khác.

Nhiều màn hoặc nhiều thẻ: thêm `--panel "Tên màn"`, `--page "Tên trang"`. Công cụ chỉ đổi đúng thẻ đó, các thẻ khác giữ nguyên chỗ và cỡ.

### Ngôi nhà giống nhà khách

`solar --look type=nha-mai-doc,car=shown` mở cùng trang phác thảo, có thêm tám ảnh kiểu nhà và các mục chi tiết để khách tự chọn. Chưa biết nhà khách ra sao thì chạy `solar --parts house,home,grid,soc`: khách chọn kiểu nhà ngay trên trang.

- Các từ dùng được nằm ở `house_choices` trong `solar --status`. Thẻ phải từ 2 × 2 (`tile_too_small`: nhờ khách phóng to trên màn) và nhà có khai mặt trời.
- Đổi ô số thì ngôi nhà khách đã chọn vẫn giữ.

Công cụ chưa thêm được thẻ mới và chưa đổi được cỡ thẻ: khách làm trên màn.

## Khách tự sắp trong Home Assistant

Cần tài khoản quản trị. `solar --status` có sẵn liên kết mở thẳng trình sắp thẻ của từng màn ở `edit_in_home_assistant`: đưa liên kết đó cho khách.

Bằng tay: dashboard Lumio › **Thiết bị** › chọn màn › chạm **Điện mặt trời** trong "Thẻ trên trang" › **Tùy chỉnh thẻ này**. Từ tiện ích mới hơn 0.9.0, mở Điện mặt trời trong danh sách thiết bị cũng có nút đó.

1. **Mẫu có sẵn**: Pin, Dòng điện, Mặt trời, Ngôi nhà. Cạnh đó là **Cỡ thẻ**.
2. **Ô số**: chạm để thêm hoặc bỏ, kéo để đổi chỗ, kéo ra ngoài để bỏ. Trên điện thoại thì giữ một chút rồi kéo.
3. Có ô Ngôi nhà và thẻ từ 2 × 2 thì hiện thêm **Kiểu nhà**, **Chi tiết nhà**, **Đường điện**, **Màu sắc**. Chọn được đúng như trên màn, xem bảng ở mục Hình ngôi nhà.
4. **Hoàn tác** lùi từng bước. Xong thì bấm **Xong**, rồi **Lưu lên màn**. Chưa bấm nút cuối thì màn chưa đổi.

| Thấy gì | Vì sao |
|---|---|
| Ô mờ | Nhà chưa có cảm biến đó. Bấm **Gán cảm biến** |
| Thẻ hiện số ví dụ | Chưa gán cảm biến năng lượng nào, xem `the-nang-luong.md` |
| Không thấy nút Tùy chỉnh thẻ này | Ứng dụng trên màn cũ hơn 1.2.1 |
| "Lưu lên màn trước, rồi tùy chỉnh thẻ." | Đang có thay đổi khác chưa lưu |
| "Cập nhật tiện ích Lumio để sửa ở đây" | Thẻ đã được sắp bằng bản mới hơn tiện ích đang cài |

## Khách tự làm trên màn

1. Giữ thẻ Điện mặt trời tới khi màn vào chế độ sửa, chạm thẻ, bấm **Sửa**.
2. Bấm **Tùy chỉnh**. Nút **Kiểu thẻ** bên cạnh đổi cả kiểu vẽ; kiểu sắp được tên là **Tự sắp**.
3. Chạm một ô ở khay dưới để thêm hoặc bỏ. Kéo để đổi chỗ, kéo ra ngoài thẻ để bỏ. Thả vào ô lớn thì số đó to nhất.
4. Bốn mẫu sẵn **Pin**, **Dòng điện**, **Mặt trời**, **Ngôi nhà** ở trên cùng. **Lần trước** lấy lại cách sắp cũ sau khi thử kiểu khác.
5. **Xong**, rồi lưu bố cục.

Chưa có thẻ: trong chế độ sửa bấm **Thêm thẻ**, chọn Điện mặt trời.

### Hình ngôi nhà

Cùng trang **Tùy chỉnh**, thẻ từ 2 × 2: bấm mẫu **Ngôi nhà**, hoặc thêm ô **Ngôi nhà** ở khay. Bốn mục mới hiện ra cạnh **Ô số**:

- **Kiểu nhà**: nhà phố 3 tầng, biệt thự mái bằng, nhà mái dốc, nhà một tầng, căn hộ, nhà có cửa hàng, nhà container, nhà phố 2 tầng.
- **Chi tiết nhà**, chạm từng mục để đổi:

| Mục | Chọn được | `--look` |
|---|---|---|
| Tấm pin | Theo nhà bạn, Một dàn, Hai dàn, Ẩn | `panels=own, one, two, hidden` |
| Tủ pin | Theo nhà bạn, Hiện, Ẩn | `battery=own, shown, hidden` |
| Cột điện | Theo nhà bạn, Hiện, Ẩn | `grid=own, shown, hidden` |
| Xe điện | Ẩn, Hiện | `car=hidden, shown` |
| Ngày đêm | Theo mặt trời, Luôn ban ngày, Luôn ban đêm | `time=sun, day, night` |
| Tông màu | Tự nhiên, Ấm, Mát, Đen trắng | `tone=natural, warm, cool, grey` |

- **Đường điện**, chạm từng mục để đổi. Ô **Sơ đồ dòng điện** cũng có mục này:

| Mục | Chọn được | `--look` |
|---|---|---|
| Đường điện | Hiện, Ẩn | `lines=shown, hidden` |
| Kiểu chạy | Tia sáng, Hạt tròn, Mũi tên, Nét chạy, Đứng yên | `flow=lights, dots, arrows, dashes, still` |
| Tốc độ | Theo công suất, Chậm, Vừa, Nhanh | `speed=power, slow, medium, fast` |
| Kiểu nét | Phát sáng, Nét trơn, Nét đứt | `stroke=glow, plain, dashed` |
| Độ dày | Theo công suất, Mảnh, Vừa, Dày | `thickness=power, thin, medium, thick` |
| Biểu tượng | Hiện, Ẩn | `icons=shown, hidden` |

- **Màu sắc**, chạm vào màu để chọn, vòng gạch chéo là màu gốc:

| Mục | Chọn được | `--look` |
|---|---|---|
| Màu tường | Màu gốc, Trắng, Kem, Vàng, Cam đất, Xanh lá nhạt, Xanh dương nhạt, Xám | `walls=built, white, cream, yellow, terracotta, green, blue, grey` |
| Màu mái | Màu gốc, Đỏ ngói, Cam đất, Nâu, Xanh lá, Xanh dương, Xám sáng, Than | `roof=built, red, terracotta, brown, green, blue, silver, charcoal` |
| Đường mặt trời, Đường lưới, Đường pin | Màu chuẩn, Vàng, Cam, Đỏ, Tím, Xanh dương, Xanh lá, Trắng | `solar_color`, `grid_color`, `battery_color` = `usual, yellow, orange, red, purple, blue, green, white` |

- **Theo nhà bạn** là theo cảm biến đã khai: có pin lưu trữ thì vẽ tủ pin, có lưới thì vẽ cột điện.
- Chỉ đổi hình, không đổi số liệu.
- **Đường điện đứng yên** là đúng khi: 30 giây không ai chạm màn, máy nóng từ 57 °C, máy thiếu bộ nhớ, đang chọn Đứng yên, hoặc chủ nhà tắt chuyển động trong Cài đặt. Chạm vào màn thì chạy lại; máy nóng thì chờ nguội dưới 53 °C khoảng một phút.
- Đường không có điện chạy qua thì mờ và đứng yên.
- **Không có chỗ**: căn hộ không vẽ được xe; căn hộ, nhà container, nhà phố 2 tầng không vẽ được dàn pin thứ hai. Chọn kiểu nhà khác.
- Mỗi thẻ có một hình lớn: ngôi nhà hoặc sơ đồ dòng điện.
- Hai thẻ ngôi nhà trên cùng trang: máy chỉ đủ bộ nhớ cho một kiểu nhà. Khác kiểu thì thẻ thứ hai vẽ đường nắng trong ngày. Chọn cùng kiểu nhà, hoặc để thẻ kia dùng sơ đồ dòng điện.

## Mười sáu ô

| Mã | Ô trên màn | Cần cảm biến |
|---|---|---|
| `soc` | Pin còn | % của pin lưu trữ |
| `volt` | Điện áp pin | Điện áp pin, V |
| `amp` | Dòng pin, tự ghi Dòng xả hoặc Dòng sạc | Dòng pin, A. Không có thì màn tính từ công suất và điện áp |
| `bat` | Công suất pin | Công suất pin, W |
| `sun` | Mặt trời | Công suất mặt trời, W |
| `home` | Nhà dùng | Công suất của mặt trời, lưới và pin |
| `grid` | Lưới điện | Công suất lưới, W |
| `flow` | Sơ đồ dòng điện | Công suất của ít nhất hai phần. Chỉ làm ô to, thẻ từ 2 × 2 |
| `house` | Ngôi nhà | Nhà có khai mặt trời. Chỉ làm ô to, thẻ từ 2 × 2 |
| `made` | Nắng hôm nay | kWh mặt trời |
| `used` | Dùng hôm nay | kWh của mọi phần đã khai |
| `buy`, `sell` | Mua, Bán hôm nay | kWh mua, kWh bán |
| `chg`, `dis` | Sạc, Xả hôm nay | kWh sạc vào, kWh xả ra của pin |
| `self` | Nhà tự lo, % | kWh mặt trời và kWh mua |

Thẻ càng to càng nhiều ô, tính cả ô to: 1 × 1 một ô, 1 × 2 ba ô, 2 × 1 năm ô, 2 × 2 bảy ô, 4 × 2 và cả màn chín ô.

## Chọn số theo nhà

| Khách nói | Gợi ý |
|---|---|
| "Hay cúp điện, muốn biết pin còn bao nhiêu" | `soc,bat,volt,amp,home`: % pin to nhất, cạnh đó là đang xả bao nhiêu |
| "Muốn xem dàn mái làm được bao nhiêu" | `sun,made,home,grid,self` |
| "Muốn biết điện đang chạy đi đâu" | `flow,soc,made,used,buy`, thẻ từ 2 × 2 |
| "Có bán điện lên lưới" | `grid,sell,buy,sun,self` |
| "Muốn đẹp, giống nhà mình" | `house,home,grid,soc`, thẻ từ 2 × 2 |
| "Người lớn tuổi xem" | `soc,sun`: hai số, chữ to |
| Thợ theo dõi pin | `volt,amp,soc,bat,chg,dis` |

## Chọn cảm biến điện áp và dòng của pin

Lumio tự tìm trên thiết bị của pin đã khai trong bảng Năng lượng. Có hai cảm biến ngang nhau thì Lumio **không tự chọn**, khách chọn:

- Bằng công cụ: `solar --status` liệt kê ở `battery_sensors`. Đọc tên và số đang chạy cho khách chọn, rồi `solar --volt sensor.… --amp sensor.…` (thêm `--parts` nếu muốn sắp luôn).
- Bằng tay: Cài đặt › Thiết bị & dịch vụ › **Lumio Panel** › **Cấu hình** của một màn › **Cảm biến năng lượng** › **Pin lưu trữ: điện áp**, **Pin lưu trữ: dòng điện**. Dưới mỗi ô ghi Lumio đang đọc cảm biến nào. Hai ô chỉ hiện khi bảng Năng lượng đã khai pin. Chọn một lần cho mọi màn.

Cách nhận ra đúng cảm biến: điện áp nhích lên khi sạc, xuống khi xả; pin 48 V thường nằm trong khoảng 48 tới 57 V. Số đứng yên một chỗ là **cài đặt** (điện áp ngắt, thả nổi, dòng sạc tối đa), đừng chọn. Điện áp từng cell, khoảng 3,3 V, cũng không phải.

## Ô ghi Chưa có cảm biến, Chờ chỗ, gạch ngang, dấu ≈

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| Chưa có cảm biến | Nhà chưa khai số này | Xem `needs` trong `solar --status`. Thiếu công suất, kWh: `energy`. Thiếu điện áp, dòng: mục trên |
| Chờ chỗ | Thẻ hết ô | Phóng to thẻ, hoặc kéo ô đó đè lên ô muốn thay |
| Cần thẻ từ 2 × 2 | Sơ đồ dòng điện và ngôi nhà cần chỗ | Phóng to thẻ |
| Gạch ngang | Có cảm biến nhưng đang mất số | Xem thiết bị đó có "Không khả dụng" trong Home Assistant không |
| ≈ trước số A | Màn tính từ công suất chia điện áp, vì không có cảm biến dòng hoặc cảm biến lệch hơn hai lần | Bình thường. Muốn số đo thật thì chọn đúng cảm biến dòng |
| Ghi Dòng sạc trong khi pin đang xả | Công suất pin ngược chiều. Chiều lấy theo công suất, không theo cảm biến dòng | Đảo chiều công suất pin, xem `the-nang-luong.md`, mục Dấu âm dương |
| Nhiều pin mà mất điện áp và dòng | Các pin lệch nhau quá 10 % hoặc một pin mất số | Xem từng pin trong Home Assistant |
| Biến tần chưa gửi số này | Màn đang đọc thẳng biến tần | Đợi biến tần gửi, hoặc đổi nguồn sang Home Assistant ở trang Điện mặt trời trên màn |
| Thẻ về hình đơn giản, không theo cách đã sắp | Ứng dụng trên màn cũ hơn 1.2.1 | Cập nhật màn, cách sắp vẫn còn |
| Không thấy nút Tùy chỉnh | Ứng dụng cũ, hoặc đó là thẻ Điện nhà dùng | Chỉ thẻ Điện mặt trời sắp được |
| Bố cục vừa đổi ở nơi khác | Có người sửa cùng lúc | Làm lại một lần |

## Hỏi thêm

- **Chưa có** ô thời gian pin còn lại. Khách cần thì gói báo cáo.
- Cách sắp đi theo bản sao lưu của màn và khi chép giao diện sang màn khác. Màn nhận cũng cần 1.2.1.
- Mỗi thẻ sắp riêng: màn phòng khách một kiểu, màn phòng ngủ một kiểu.
- Đổi cách sắp không đổi số liệu, không đụng biến tần.
