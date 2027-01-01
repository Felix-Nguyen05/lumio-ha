# Gợi ý theo từng phòng: dùng vào lúc nào, nên đặt gì

Mở tệp này khi: khách xin ý tưởng cho một phòng, hoặc bạn viết ý tưởng riêng cho `design --plan`. Cách chạy công cụ xem `bo-cuc-giao-dien.md`.

## Hỏi trước khi vẽ

Chỉ hỏi những gì chưa biết, tối đa ba câu mỗi lượt:
1. Ai dùng phòng này nhiều nhất: cả nhà, trẻ nhỏ, người lớn tuổi, khách?
2. Lúc nào hay bấm màn: sáng, chiều về, tối, nửa đêm?
3. Việc nào hay quên hoặc hay phải đứng dậy làm?

Rồi chạy `design --look` để biết phòng có gì. **Không vẽ thiết bị mà khách không có.** Phòng thiếu đồ thì nói "có thêm cảm biến X thì làm được Y", đừng đưa vào phác thảo.

## Luật xếp chung

- Thứ dùng mỗi ngày ở trên cùng bên trái; thứ để xem (nhiệt độ, cửa) gom một hàng.
- Gom theo **lúc dùng**, không gom theo loại thiết bị.
- Mỗi phòng 6 tới 10 thẻ. Nhiều hơn thì chia nhóm.
- Khói, gas, rò nước, cửa đang mở luôn nhìn thấy ngay.
- Cổng, khóa không đặt cạnh nút đèn.
- Người lớn tuổi, trẻ nhỏ: ít nút, nút to, chữ rõ.

## Gợi ý cho từng phòng: phòng khách, phòng ngủ, bếp, phòng tắm, cửa, sân

| Phòng | Người ta làm gì ở đó | Nhóm nên có | Tự động hóa hợp |
|---|---|---|---|
| Phòng khách | Dùng chung, đổi không khí nhanh | Tiếp khách; Xem phim (TV, loa, đèn mờ, rèm); Ra khỏi phòng (tắt hết) | Không có ai 20 phút thì tắt |
| Phòng ngủ | Trong bóng tối, lúc đi ngủ và thức dậy | Đi ngủ (tắt hết, rèm, điều hòa); Thức dậy; Nằm nghỉ | Tắt hết lúc đi ngủ; cửa sổ mở thì nhắc tắt điều hòa |
| Phòng trẻ em | Học, chơi, ngủ | Giờ học và chơi; Giờ ngủ (đèn dịu); Trông bé | Đèn giảm dần giờ ngủ. Không đặt ổ cắm nguy hiểm lên màn trong tầm tay |
| Bếp | Tay bận, hơi nóng, khói | Đang nấu (hút mùi, đèn); An toàn bếp (khói, gas, nước); Dọn xong | Hút mùi tự tắt sau khi nấu; khói, gas thì báo mọi màn |
| Phòng ăn | Ngồi cùng nhau | Bữa ăn (đèn ấm, nhạc); Ăn xong | Ít cần |
| Phòng tắm, WC | Vào nhanh ra nhanh, tay ướt | Trước khi tắm (bình nóng lạnh); Sau khi dùng | Đèn theo chuyển động; bình nóng lạnh tự **tắt** sau một giờ; báo rò nước |
| Phòng thờ | Yên tĩnh, có lửa nhang | Khi thắp hương (đèn, quạt hút); An toàn (khói) | Báo khói. Không tự bật đèn điện chớp nháy |
| Phòng làm việc | Ngồi lâu, tập trung | Tập trung; Nghỉ tay; Ra về (tắt máy) | Ra về thì tắt ổ cắm, trừ máy chủ và máy tính đang chạy |
| Lối vào, cầu thang | Vài giây đi qua | Về nhà; Ra khỏi nhà (khóa, cửa, tắt hết) | Đèn theo chuyển động; ra khỏi nhà còn cửa mở thì nhắc |
| Gara | Ra vào bằng xe, hay quên đóng | Ra vào; Đã đóng chưa? | Cửa mở quá 10 phút thì báo. Không tự đóng khi không có cảm biến chặn |
| Sân, cổng | An ninh, tưới cây | Ra vào nhà; Ai ngoài kia?; Buổi tối | Đèn theo mặt trời lặn; tưới dừng khi trời mưa |
| Ban công | Phơi đồ, trồng cây | Hóng mát; Cây và đồ phơi | Nhắc cất đồ khi dự báo mưa |
| Phòng giặt | Máy chạy lâu, không ai đứng cạnh | Đang giặt; Xong việc | Công suất về gần 0 thì báo giặt xong; báo rò nước |

## Khách chưa có phòng nào rõ ràng

Hỏi nhà có những phòng nào, rồi gán thiết bị trước (`room.by_name`, `room.none` trong `check`). Giao diện đẹp mà thiết bị sai phòng thì vẫn khó dùng.

## Ý tưởng cho màn ở cửa ra vào

Màn ở lối vào nên có: thời tiết, khóa cửa, cửa nào đang mở, nút Ra khỏi nhà, camera cổng. Màn trong phòng ngủ: đèn, điều hòa, rèm, đồng hồ tối giản ban đêm, không camera.
