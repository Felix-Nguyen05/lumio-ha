# Thông báo lên màn, nhắn chữ, gọi phòng, chuông cửa, loa Bluetooth

Mở tệp này khi: khách muốn màn báo khi có chuyện, đọc thành tiếng, nhắn từ màn này sang màn kia, gọi giữa các phòng, chuông cửa hiện camera, nghe nhạc qua loa Bluetooth.

## Cách nào cho việc nào

| Muốn | Dùng | Ứng dụng |
|---|---|---|
| Dòng thông báo thường | `notify.send_message` tới thực thể nhắn lên màn, hoặc `lumio_panel.send_notification` | mọi bản |
| Báo khẩn, kêu cả ban đêm | `lumio_panel.send_notification` với `priority: critical` | màn có hỗ trợ |
| Chỉ ghi vào danh sách, không kêu | `priority: silent` | màn có hỗ trợ |
| Đọc thành tiếng | `lumio_panel.speak`, hoặc `tts.speak` tới loa của màn | mọi bản |
| Chữ lớn giữa màn, chờ có người chạm Đã xem | **Nhắn chữ** trên màn hoặc ở trang Màn Lumio | 1.2.0 |
| Báo cho cả nhà: các màn hiện chữ lớn và đọc to | Nói "thông báo cả nhà …" với một màn, hoặc `lumio_panel.broadcast` | 1.2.0, tiện ích 0.9.0 |
| Nói chuyện hai chiều | **Gọi phòng** | 1.2.1, cả hai màn |
| Hiện camera | `lumio_panel.show_camera` | màn có hỗ trợ |

`tag` giống nhau thì thông báo sau thay thông báo trước, ví dụ `door.front`. Đừng dùng `critical` cho chuyện thường: nó kêu cả trong giờ đêm.

## Thông báo cho cả nhà

Cần tiện ích 0.9.0. Nói với màn: "thông báo cả nhà xuống ăn cơm", "nhắn cho phòng bếp là tôi về muộn". Màn đang nghe câu đó không nhận lại. Cần đã cài trợ lý giọng nói; dùng hành động `lumio_panel.broadcast` thì không cần.

- Màn có người đang nói với trợ lý thì đợi rồi mới đọc; đang gọi phòng thì chỉ hiện chữ.
- Loa trợ lý của hãng khác, nếu đọc được thông báo, cũng đọc câu này.
- Trợ lý trả lời "Bếp chưa có màn Lumio nào để nhắn": màn chưa gán khu vực Bếp. Gán ở trang thiết bị của màn.
- Câu "broadcast" có sẵn của Home Assistant không tới màn Lumio. Dùng câu hoặc hành động ở trên.
- Nghe chữ mà không có tiếng: chưa có bộ đọc giọng nào, hoặc âm lượng màn bằng 0.

## Gọi phòng

Bật ở **Cài đặt › Kết nối** trên **cả hai** màn, mặc định tắt. Gọi từ bảng kéo xuống, thẻ Gọi phòng, hoặc nói "gọi phòng bếp". Micro bên kia chỉ mở khi có người bấm **Nghe**. Mỗi lúc một bên nói. Tiếng không ra khỏi nhà và không được lưu.

Gọi không được: một màn chưa bật, ứng dụng cũ hơn 1.2.1, hoặc màn đang ngoại tuyến.

## Thông báo không thấy hoặc không kêu

- Giờ đêm của màn: thông báo thường im lặng. Cần kêu thì `critical`.
- Hàng đợi tối đa 3, trùng nội dung thì gộp.
- Âm lượng màn bằng 0.
- "Không có bộ đọc giọng nào đọc được tin này": cài Piper hoặc Google Translate text-to-speech.
- Báo lỗi "Màn Lumio chưa hỗ trợ thông báo khẩn": cập nhật màn.

## Loa Bluetooth

Từ ứng dụng 1.2.1, tắt sẵn. Trên màn: **Cài đặt › Âm thanh › Loa Bluetooth**, bật công tắc, để loa ở chế độ ghép, chạm **Tìm loa**, chọn loa, nhập mã PIN Cài đặt. Đã thử với loa thật trên V1s Ver 2; các máy khác chưa thử.

- Chỉ nhạc phát từ Home Assistant ra loa Bluetooth. Chuông cửa, báo động, hẹn giờ, gọi phòng và tiếng bấm vẫn ở loa của màn. Đó là chủ ý: loa có thể đang tắt.
- Muốn câu trả lời của trợ lý và lời thông báo cũng ra loa đó: bật **Lời nói cũng ra loa này** trong cùng trang. Loa Bluetooth phát trễ, có thể mất vài chữ đầu.
- Tắt loa giữa bài thì nhạc về loa của màn. Bật lại thì phần lớn loa tự nối và nhạc quay về loa; không tự nối thì chạm **Kết nối**. Từ ứng dụng 1.2.2, loa vắng thì màn chỉ tìm ba lần trong khoảng 8 phút đầu rồi thôi.
- Đã chạm **Ngắt** thì màn không tự tìm loa đó nữa. Chạm **Kết nối** để dùng lại.
- **Màn chậm, mất Home Assistant, tải lâu từ khi nối loa**: loa dùng chung sóng với Wi-Fi 2,4 GHz. Loa nối mà không phát thì gần như không ảnh hưởng; lúc đang phát nhạc mà sóng Wi-Fi yếu thì mạng có thể chậm đi. Chạm **Ngắt** lúc không nghe để so, hoặc đặt bộ phát Wi-Fi gần màn hơn. Lúc tải bản cập nhật, màn tự ngắt loa.
- **Loa tắt hay mang đi, màn rớt khỏi Home Assistant khoảng 30 phút một lần** (ứng dụng 1.2.1): bật loa lên hoặc tắt công tắc Loa Bluetooth. Chi tiết: `ghep-man.md`.
- Không tìm thấy loa: loa chưa ở chế độ ghép, hoặc đang nối với điện thoại. Bàn phím, tai nghe để gọi, nút bấm Bluetooth chưa dùng được.

## Chuông cửa

Tự động hóa: khi nút chuông được bấm thì bật màn, mở camera, đọc một câu. Mẫu có trong `tu-dong-hoa.md`.

Mở cổng ngay trên hình, từ ứng dụng 1.2.1: mở camera trên màn, chạm biểu tượng nhà xe ở thanh dưới, nhập mã PIN Cài đặt, chọn cổng, cửa gara hoặc khóa. Nút hiện trên hình camera đó, kể cả khi chuông mở camera lên; mở và đóng đều phải **giữ 1 giây**, riêng Dừng thì chạm.

- Khu có camera chỉ có đúng một cổng hoặc khóa thì nút tự hiện.
- Không thấy biểu tượng nhà xe: nhà chưa có cổng, cửa gara, khóa nào trên màn (rơ le thì tên phải có chữ cổng hoặc gara), hoặc màn đang ở chế độ đơn giản, hoặc Home Assistant đang ẩn Cài đặt.
- Chế độ đơn giản chỉ hiện nút khi cổng đó nằm trên trang đơn giản.

## Báo khói, gas, rò nước

Luôn hiện trên màn, kể cả khi cảm biến chưa có phòng. Đây là lớp nhắc thêm, **không thay cho thiết bị báo cháy có còi riêng**.

Từ tiện ích 0.9.0 và ứng dụng 1.2.1, báo động lặp lại tới khi có người bấm **Đã biết**:
- Mọi màn sáng lên và kêu, kể cả đang ở màn chờ hay trong giờ im lặng. Điện thoại dùng app Home Assistant nhận tin nhiều lần, có nút Đã biết. Bấm ở một chỗ là cả nhà ngừng.
- **Đã biết chỉ tắt tiếng, không có nghĩa là hết nguy hiểm.** Nhắc khách đi xem chỗ báo trước. Có khói, có mùi gas: ra ngoài, gọi 114.
- Cảm biến im hơn một phút rồi báo lại thì mọi thứ kêu lại.
- Chọn cảm biến, điện thoại và bấm thử: trang Màn Lumio › **Báo khói, gas, rò nước**, chỉ quản trị viên. Bấm thử thì mọi màn kêu to, hỏi khách trước.
- Mặc định bật với mọi cảm biến khói, gas, CO, nước; trừ cảm biến mưa, đất, cây, vườn.
- Tắt riêng một màn: Cài đặt › Âm thanh trên màn đó.
- Màn có ứng dụng cũ hơn 1.2.1 chỉ hiện một thông báo đỏ.
- Cảm biến không có trong danh sách: loại thiết bị (`device_class`) phải là khói, gas, khí CO hoặc độ ẩm (rò nước). Đổi ở phần cài đặt của thực thể.

### Gọi giúp

Cần ứng dụng Lumio Panel 1.2.2 trên màn có nút, và tiện ích mới hơn 0.9.0.

- Một nút đỏ trên thanh bên của màn và trong chế độ đơn giản. Giữ 2 giây: các màn khác kêu, điện thoại nhận tin lặp lại tới khi có người bấm **Đã biết**. Người gọi thấy ai đã nhận tin. Hợp với phòng người già, trẻ nhỏ.
- Tắt sẵn. Bật trên từng màn: Cài đặt › Kết nối › **Gọi thoại, gọi giúp** › Nút Gọi giúp. Home Assistant không bật được từ xa.
- Chọn điện thoại nhận tin: trang Màn Lumio › **Báo khói, gas, rò nước**, mục điện thoại. Dùng chung với báo khói; tắt báo khói không tắt gọi giúp.
- Xem trước báo được tới đâu: cùng trang Cài đặt đó, bấm **Mở**. Mở ra chưa gọi ai. Muốn thử thật thì báo trước cho người nhà, vì mọi màn khác sẽ kêu to.
- Màn ghi "Chưa báo được cho ai": không có màn khác đang nối và chưa chọn điện thoại nào. Màn ghi "Chưa gửi được lời gọi": mất kết nối Home Assistant hoặc tiện ích còn cũ. Cả hai trường hợp chính màn đó kêu to và tự gửi lại.
- **Nút này không gọi cấp cứu.** Người đang cần cấp cứu thì gọi 113 hoặc 115 ngay, đừng chờ.
