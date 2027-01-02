# Nguồn điện, pin, máy không lên

Mở tệp này khi: màn không bật, đứng ở màn sạc, tự tắt, khách muốn tháo pin hay cấp nguồn thẳng.

**Việc 220 V, mở tường, đấu dây là của thợ điện.** Trợ lý không hướng dẫn đấu dây vào bo mạch, không đoán chân giắc.

## Màn đứng ở màn sạc

1. Cứ cắm và chờ vài phút. Pin cạn sạch thì có thể hiện "Nguồn điện yếu" lúc đầu dù nguồn tốt. Từ ROM 1.0.0 máy tự thử lại mỗi 30 giây.
2. Quá 5 phút: ngắt nguồn 10 giây rồi cấp lại.
3. Đổi cáp và bộ nguồn 5 V khác ở cổng Type-C.
4. Máy đang cấp điện thẳng vào giắc pin thì ngắt nguồn đó trước khi cắm Type-C.

## Máy không lên gì cả

Thử bộ nguồn và cáp khác, giữ nút nguồn 10 giây, chờ rồi bấm lại. **P1 (4G)** đang tắt mà không có pin thì không bật được: cần gắn pin.

## Chạy không pin

Ghi đúng những gì đã kiểm, đừng hứa thêm:
- V1s Ver 2 với ROM 0.5.7 trở về trước: tháo pin mà để hở chân cảm biến nhiệt (NTC) thì máy có thể mất kết nối sau khoảng 5 phút. ROM 1.0.0 trở lên không còn dừng vì lý do này, nhưng vẫn dừng khi đọc từ 60 °C.
- V1s Ver 1 không pin: chưa đo trên máy thật.
- P1 (4G): đang chạy rồi tháo pin thì vẫn chạy, nhưng tắt rồi thì không bật lại được.

Khách muốn tháo pin: khuyên để người có kinh nghiệm điện tử làm.

## Xem phần trăm pin, đang sạc hay không

- Chỉ dành cho máy còn gắn pin. Trên màn (ứng dụng 1.2.1 trở lên): Cài đặt › Máy và cập nhật › Nguồn và nhiệt › "Hiện pin của máy". Tắt sẵn; bật phải đọc cảnh báo cháy nổ và nhập mã PIN. Trợ lý và Home Assistant không bật hộ được, và đừng khuyên khách bật nếu họ không hỏi.
- Ứng dụng 1.2.2 và tiện ích mới hơn 0.9.0: trong lúc bật, Home Assistant có ba cảm biến của màn: Mức pin, Trạng thái pin, Sạc pin. Tắt trên màn thì chúng bị gỡ, nên "mất cảm biến pin" thì xem công tắc này trước.
- Máy đã thay pin bằng mạch cấp nguồn vẫn có thể hiện số như pin thật. Bảo khách tắt mục này.

## Đồng hồ màn về năm 2010

Đồng hồ trong màn đã mất nguồn. Có Internet thì màn tự lấy lại giờ.
- Máy không pin: bình thường sau khi rút điện hay cúp điện. Không ai rút thì xem bộ nguồn và dây 5 V.
- Máy có pin: rút cáp thôi thì không mất giờ. Hỏi khách có vừa tháo pin, hay để màn lâu không cắm điện không. Không có thì nghi pin lỏng giắc hoặc pin yếu, nhưng đừng khẳng định. Kiểm pin phải mở máy: để người có kinh nghiệm điện tử làm.
- Máy đã thay pin bằng mạch cấp nguồn: coi như máy không pin, dù màn vẫn báo phần trăm.

## Pin phồng

Nắp cong, màn bị đẩy lên: **tắt máy, rút điện, không ấn, không chọc, không sạc tiếp**. Để nơi thoáng, xa đồ dễ cháy, mang tới nơi thu gom pin.

## Màn nóng

Trang Màn Lumio hiện nhiệt độ. Nóng thì giảm độ sáng, tắt Hoạt ảnh mượt hơn, để hở khe thoáng, tránh nắng chiếu. Máy tự bảo vệ khi quá nhiệt.

## Mất nguồn, khởi động lại liên tục

- Bộ nguồn yếu: cần 5 V, từ 2 A. Cáp dài và mảnh làm sụt áp.
- Xem "Lần khởi động gần nhất" và "Nguồn điện" ở trang thiết bị của màn trong Home Assistant để biết màn tắt lúc nào.
- Lặp lại sau khi cập nhật ROM: xem `cap-nhat-rom.md`.
