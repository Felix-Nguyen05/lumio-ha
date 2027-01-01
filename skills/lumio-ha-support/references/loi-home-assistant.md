# Lỗi của Home Assistant: nghĩa là gì, sửa thế nào

Mở tệp này khi: `check` ra danh sách lỗi, khách hỏi một mục nghĩa là gì, hoặc mục đó ghi "khách tự làm".

Mỗi mục trong kết quả có một mã, ví dụ `backup.schedule`. Tìm phần có tiền tố đó. Mục nào có cách sửa tự động thì đi qua `review` và `fix`, đừng tự gọi API thay.

## ha.security · bản đang chạy có lỗ hổng đã công bố

Làm trước mọi mục khác. Đồng ý cập nhật trong `review`, hoặc Cài đặt › Cập nhật. Chưa cập nhật được ngay thì tắt đường vào từ Internet cho tới khi xong. Kết quả có đường dẫn tới thông báo chính thức.

## ha.recovery · chế độ khôi phục

Cấu hình sai làm phần lớn nhà thông minh không chạy. Kết quả thường có đúng tệp và dòng bị lỗi.
1. Đọc dòng lỗi cho khách, giải thích bằng lời thường.
2. Sửa tệp: Home Assistant OS dùng ứng dụng File editor hoặc Studio Code Server; bản Container thì mở thư mục gắn vào `/config`. Chép tệp cũ ra một bản trước khi sửa.
3. Lỗi hay gặp: thụt dòng bằng phím Tab, thiếu dấu cách sau dấu hai chấm, hai khóa trùng tên, tệp `!include` không có.
4. Kiểm ở Công cụ › YAML › Kiểm tra cấu hình, rồi khởi động lại.

## ha.safe_mode · chế độ an toàn

Ai đó đã chọn khởi động ở chế độ an toàn. Tiện ích cộng đồng, gồm cả Lumio, không chạy. Khởi động lại bình thường là hết.

## ha.config · cấu hình có lỗi nhưng nhà vẫn đang chạy

Đừng khởi động lại khi chưa sửa: lên lại sẽ rơi vào chế độ khôi phục. Sửa như trên, kiểm lại, rồi mới khởi động lại.

## ha.slow · trả lời chậm

Xem bộ nhớ và ổ đĩa (`host.*`, `recorder.big`) trước. Thẻ nhớ SD cũ là lý do hay gặp nhất trên Raspberry Pi: chuyển sang ổ SSD. Tự động hóa chạy quá dày, hoặc một tiện ích ghi lỗi liên tục cũng làm chậm.

## ha.external_http · vào từ ngoài mà không mã hóa

Mở cổng 8123 thẳng ra Internet qua http thì người khác đọc được mật khẩu. Cách an toàn: Home Assistant Cloud, Tailscale/WireGuard, hoặc tên miền có chứng chỉ. Xem `mang-homelab.md`.

## ha.clock · đồng hồ lệch

Bật tự chỉnh giờ trên máy Home Assistant. Máy ảo hay bị lệch sau khi tạm dừng. Lệch giờ làm hỏng hẹn giờ, đăng nhập hai lớp và chứng chỉ.

## update.* · có bản mới

- Đọc mục thay đổi trước khi lên bản lớn, nhất là phần "không còn tương thích".
- Sao lưu trước; công cụ tự làm khi khách đồng ý qua `review`.
- Thứ tự nên làm: Supervisor, ứng dụng, tiện ích cộng đồng, Home Assistant, rồi hệ điều hành.
- `update.device` là firmware của thiết bị. Chỉ làm khi khách ở nhà, điện ổn định, từng cái một. Không bao giờ bấm hàng loạt.

## repair.* · mục Sửa chữa của Home Assistant

Nội dung đã được dịch trong kết quả. Mục của Lumio (`lumio_panel`) xem `bang-loi-lumio.md`. Mục có dòng "Ngừng chạy từ bản …" phải xử lý trước khi lên bản đó.

## entry.* · một tiện ích không khởi động

- "cần đăng nhập lại": mở Thiết bị & dịch vụ › thẻ có chữ Xác thực lại, khách nhập mật khẩu mới của hãng.
- "không khởi động được": đọc lý do trong `evidence`. Hết điện, đổi địa chỉ, sai cổng là ba lý do hay gặp. Nạp lại một lần; vẫn lỗi thì xem nhật ký của tiện ích đó, rồi dùng Cấu hình lại nếu địa chỉ đổi.
- "dữ liệu cũ không dùng được với bản này": thường do vừa lùi bản. Lên lại bản mới, hoặc khôi phục bản sao lưu cùng đời.

## device.offline · thiết bị mất kết nối

Cả nhóm cùng hãng mất một lúc thì tìm ở bộ trung tâm, không tìm ở từng thiết bị: bộ Zigbee, cầu Hue, router, tài khoản đám mây. Một thiết bị lẻ: pin, ổ cắm, khoảng cách. Xem `mang-homelab.md`.

## entity.orphan · mục không còn thiết bị

Rác của tiện ích cũ. Xóa ở Thiết bị & dịch vụ › Thực thể, lọc "Không khả dụng" hoặc "Không còn được cung cấp". Xóa là mất lịch sử và mọi chỗ đang dùng mục đó, nên kiểm tự động hóa trước. Không gấp.

## battery.low · sắp hết pin

Ưu tiên báo khói, rò nước, khóa cửa. Thay pin xong, số cũ có thể còn hiện tới khi thiết bị gửi lại, có khi một ngày.

## room.by_name, room.none · chưa có phòng

Phòng quyết định thiết bị có tự lên màn Lumio và trang Nhà hay không. `room.by_name` gán theo tên, lùi lại được. `room.none` cần khách cho biết từng cái: hỏi theo nhóm, tối đa 5 thiết bị một lần, rồi khách gán ở Cài đặt › Khu vực.

## automation.*, missing.* · tự động hóa hỏng

- "bị lỗi, không chạy": mở tự động hóa, Home Assistant chỉ ra bước sai.
- "dùng thiết bị không còn": thiết bị đã đổi tên hoặc bị gỡ. Hỏi khách thiết bị mới là gì, thay ở trình sửa. Đừng đoán khi có hai thiết bị giống nhau.
- Tự động hóa không chạy dù không báo lỗi: mở nó › Dấu vết (Traces) xem dừng ở điều kiện nào.

## log.* · lỗi trong nhật ký

Một dòng lỗi lẻ không có nghĩa là hỏng. Chỉ bám dòng lặp nhiều lần hoặc trùng lúc khách thấy sự cố. "No space left on device" là đầy ổ: xem `host.disk`.

## backup.* · sao lưu

- `backup.schedule`: bật tự động hằng ngày, giữ 7 bản, tạo một bản ngay. Tự sửa và lùi lại được.
- `backup.old`: đã bật mà không chạy, thường do đầy ổ hoặc nơi lưu mạng bị ngắt.
- `backup.one_place`: thêm nơi lưu thứ hai: NAS, Google Drive, OneDrive, Home Assistant Cloud.
- Nhắc khách tải **bộ khẩn cấp** (khóa mã hóa bản sao lưu) và cất nơi khác. Mất khóa là không mở được bản lưu.

## host.disk, host.disk_worn · ổ đĩa

Đầy: xóa bản sao lưu cũ, rút ngắn thời gian giữ lịch sử, gỡ ứng dụng không dùng, xóa media. Mòn: sao lưu ra chỗ khác rồi thay ổ.

## recorder.big, recorder.off · lịch sử

To: dọn dữ liệu cũ, hoặc đặt `recorder: purge_keep_days:` nhỏ lại và loại cảm biến ghi quá dày. Tắt: biểu đồ và năng lượng trống; xóa dòng tắt recorder trong cấu hình rồi khởi động lại.

## app.* · ứng dụng (trước đây gọi là add-on) không chạy

Mở ứng dụng › Nhật ký. Hay gặp: cổng đã bị ứng dụng khác dùng, sai cấu hình, thiết bị USB đổi tên. Với cổng USB, chọn đường dẫn `/dev/serial/by-id/…` để không đổi sau mỗi lần cắm.

## lumio.* · tiện ích Lumio

Xem `cai-cap-nhat-tien-ich.md` và `ghep-man.md`.

## net.silent · địa chỉ thiết bị không trả lời

Chỉ là gợi ý: nhiều thiết bị không mở trang web nên im lặng vẫn là bình thường. Chỉ xử lý khi thiết bị đó cũng đang mất kết nối trong Home Assistant.

## Home Assistant không vào được chút nào

Công cụ cần nối được mới kiểm được. Hướng dẫn khách:
1. Đèn nguồn, đèn mạng của máy. Gõ địa chỉ kèm `:8123`.
2. Home Assistant OS: `http://<địa chỉ>:4357` là trang Observer, cho biết Supervisor còn sống không.
3. Vừa cập nhật xong thì chờ đủ 20 phút trước khi rút điện.
4. Container: xem `docker ps` và `docker logs homeassistant --tail 100`.
5. Khôi phục: cài lại Home Assistant rồi chọn Khôi phục từ bản sao lưu ở màn đầu tiên. Cần khóa mã hóa.
