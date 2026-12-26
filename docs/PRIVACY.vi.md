# Chính sách quyền riêng tư của Lumio

`policy_version: 1` · hiệu lực 01/12/2026 · [English](PRIVACY.md)

Lumio là panel Home Assistant của Felix Nguyễn (Nguyễn Tiến Thành). Chính sách này gồm ba phần: **dữ liệu phân tích ẩn danh** (chỉ khi bạn đồng ý), **phản hồi** (chỉ khi bạn bấm Gửi) và **đăng ký thiết bị** (chỉ khi bạn đồng ý, hỏi riêng; từ Lumio 1.0.0).

## Lựa chọn của bạn
- Panel hỏi một lần khi thiết lập: **Đồng ý** hoặc **Không đồng ý**. Không có lựa chọn chọn sẵn và không thu gì cho tới khi bạn chọn.
- Bạn tắt bất cứ lúc nào trong Cài đặt › Quyền riêng tư trên panel hoặc bằng công tắc *Gửi số liệu sử dụng định kỳ* trên Home Assistant. Home Assistant được tắt, nhưng chỉ bật lại được với đúng phiên bản chính sách bạn đã đồng ý trên panel.
- Chính sách đổi thì số phiên bản tăng và panel hỏi lại. Home Assistant ngừng gửi cho tới khi bạn đồng ý bản mới.
- Phản hồi là việc riêng: mỗi lần bấm Gửi là một lần đồng ý, kể cả khi tắt phân tích. Khi tắt phân tích, chỉ gửi nội dung bạn viết và số phiên bản.

## Dữ liệu được thu (chỉ khi đồng ý)
- Mã cài đặt ngẫu nhiên của Home Assistant và mã panel suy ra từ đó. Không suy ra được số serial hay địa chỉ MAC.
- Phiên bản: app, core, ROM, bo mạch (J2/J3), Home Assistant, integration, ngôn ngữ.
- Tổng theo ngày: thời gian chạy, số phút sáng màn, số lần khởi động, số lần nối lại Link và số phút mất kết nối, mức sóng Wi-Fi, RAM trống, nhiệt độ cao nhất, số lần quá nhiệt.
- Số lần sử dụng theo ngày: loại trang đã mở (trang chủ, phòng, cảnh…), số lần chạm thẻ theo **loại** thiết bị (đèn, công tắc…), số lần chạy cảnh, phiên giọng nói và mã lỗi, số phút camera và màn chờ, số lần mở cài đặt.
- Lỗi: loại lỗi khi app dừng và các dòng stack Lumio/Android/Java (không bao giờ gửi nội dung thông báo lỗi), số lần "không phản hồi", mã kết quả cập nhật.
- Log, chỉ khi bạn tick "Kèm log" lúc gửi phản hồi: cảnh báo gần đây của Lumio và integration Lumio trên Home Assistant.

## Phần phân tích và phản hồi không bao giờ thu
Ảnh, khung hình camera, video, âm thanh hoặc ghi âm, văn bản giọng nói, nội dung thông báo, ảnh chụp màn hình; IP, MAC, tên Wi-Fi, địa chỉ Home Assistant, token, PIN, mật khẩu, khóa, số serial, IMEI, Android ID; tên thiết bị, entity ID, tên khu vực/phòng, tên người; vị trí, múi giờ, lịch, danh bạ; bố cục và mẫu của bạn; log của app khác hoặc của hệ thống.

Trước khi lưu hay gửi, cả panel và Home Assistant đều xóa địa chỉ IP/MAC, email, số điện thoại, URL, token, tên Wi-Fi, đường dẫn tệp và entity ID khỏi văn bản và log, và bỏ mọi trường không có trong danh sách trên.

## Giọng nói đi đâu
Trợ lý giọng nói chỉ chạy sau khi Home Assistant có khóa Google AI Studio. Lời bạn nói không tới tác giả Lumio; nếu bạn đồng ý phân tích thì chỉ đếm số phiên giọng nói và mã lỗi.

| Bước | Đi đâu |
|---|---|
| Bạn nói với panel | Tiếng nói đi từ panel tới Home Assistant của bạn. Địa chỉ `http://` thì không được mã hóa trong mạng nhà; `https://` thì có. |
| Nhận giọng thành chữ | Google Gemini, hoặc Google Cloud nếu bạn bật tùy chọn đó. |
| Trả lời | Home Assistant tự làm trước các lệnh nó hiểu. Phần còn lại gửi dạng chữ tới Google Gemini, kèm quy tắc của trợ lý và các thiết bị bạn chia sẻ với Assist (tên, phòng, trạng thái). |
| Đọc câu trả lời | Giọng **Nhanh**: Piper trong Home Assistant của bạn nếu có ngôn ngữ đó, không thì Google Translate, không nữa thì Gemini. Giọng **Tự nhiên**: Gemini. |

Nếu bạn chọn bộ nhận giọng hay đọc giọng khác cho pipeline Lumio trong Home Assistant thì tiếng nói hoặc chữ đi tới bộ đó.

- Sau câu trả lời, micro mở lại vài giây (mặc định 6) để bạn nói tiếp. Tắt **Nghe tiếp sau khi trả lời** nếu không muốn.
- Câu đánh thức mặc định tắt. Khi bật, panel gửi liên tục tiếng từ micro tới Home Assistant của bạn trong lúc màn sáng và không phát gì. Bộ nhận câu gọi ở đó chờ câu gọi; chỉ phần nói sau đó mới được chuyển sang nhận giọng.
- Mỗi lần Home Assistant khởi động, Lumio gửi cho Gemini một chữ "OK" ngắn kèm quy tắc và thiết bị như trên, để câu hỏi đầu tiên không bị chậm.
- Thông báo gửi tới panel có thể do bộ đọc giọng mặc định của Home Assistant đọc, bộ này có thể ở trên đám mây.
- Google xử lý dữ liệu theo [điều khoản của Google](https://aistudio.google.com/docs/terms), khác nhau giữa khóa miễn phí và khóa trả phí. Muốn ngừng gửi thì gỡ mục Google Gemini trong Home Assistant.

## Mục đích
Tìm và sửa lỗi, quyết định cần cải tiến gì. Không dùng cho quảng cáo, không bán, không chia sẻ.

## Lưu ở đâu, bao lâu
1. Panel giữ tối đa 256 KB trong tối đa 7 ngày.
2. Home Assistant của bạn giữ tối đa 5 MB trong tối đa 30 ngày (`.storage/lumio_panel.analytics`, `/config/lumio_panel/feedback/`).
3. Mỗi ngày một lần, Home Assistant gửi số tổng tới relay của tác giả (Cloudflare Worker), relay lưu vào một kho GitHub **riêng** chỉ tác giả đọc được. Số liệu thô theo ngày bị xóa sau **30 ngày**; báo lỗi và phản hồi bị xóa sau **90 ngày**.

Nếu không tới được relay, báo cáo nằm trong hộp thư đi. Bạn tải được từ bảng điều khiển Lumio (Phản hồi › Tải báo cáo chưa gửi) và tự gửi.

## Đăng ký thiết bị (Lumio Fleet)
**Chưa hoạt động (22/12/2026):** chưa có panel nào gửi dữ liệu này, máy chủ chưa mở cho khách, chưa có dữ liệu nào được gửi. Mục này mô tả việc sẽ diễn ra từ Lumio 1.0.0, và chỉ khi bạn đồng ý.

Đây là câu hỏi riêng, có công tắc riêng. Đồng ý hay từ chối phần phân tích không tính là trả lời câu này, và không đăng ký thì panel vẫn dùng như thường. Không có lựa chọn chọn sẵn. Khác với phần phân tích, dữ liệu này **nhận ra được máy của bạn**.

- **Gửi một lần khi bạn đồng ý:** số serial và địa chỉ MAC của máy, bo mạch, các phiên bản, thời điểm bạn đồng ý và một khóa công khai do máy tự tạo.
- **Sau đó gửi khoảng mỗi giờ một lần:** các phiên bản, kênh cập nhật, trạng thái và mã lỗi cập nhật, nhóm phát hành (một số từ 0 đến 99), ngôn ngữ, dùng điện lưới hay pin, mức bộ nhớ trống, trạng thái khóa và kết quả các lệnh. Không có số serial hay địa chỉ MAC.
- **Chỉ gửi khi tác giả hoặc người được tác giả cấp quyền yêu cầu log:** các dòng log Lumio gần đây, sau khi đã xóa địa chỉ, email, số điện thoại, token, tên Wi-Fi và entity ID. Panel báo cho bạn khi log được lấy.
- **Địa chỉ mạng của bạn:** máy chủ nhìn thấy như mọi trang web, chỉ dùng để chống phá hoại và không lưu cùng hồ sơ máy.
- **Không gửi:** địa chỉ hay token Home Assistant, hình ảnh, âm thanh, văn bản giọng nói, việc bạn làm trên panel.
- **Dùng để:** tìm đúng máy khi bạn cần hỗ trợ, bảo hành, dừng một bản cập nhật bị lỗi và sửa từ xa. Tác giả và người được tác giả cấp quyền có thể khởi động lại app Lumio, xóa bộ nhớ đệm, kiểm tra bản cập nhật, đặt lại dịch vụ cập nhật, lấy log, khóa hoặc mở khóa máy. Không có lệnh nào khác.
- **Khóa máy:** khi máy được báo mất hoặc bị trộm, tác giả hoặc người được tác giả cấp quyền có thể khóa máy, mỗi lần tối đa 30 ngày. Khóa này tự hết hạn, kể cả khi không có mạng. Thiết kế còn một loại khóa thứ hai không tự hết hạn, nhưng hiện chưa gửi được; trước khi điều đó thay đổi, chính sách này sẽ ghi rõ khi nào được dùng. Trong lúc máy bị khóa thì chưa tắt được đăng ký.
- **Tài khoản của bạn:** nếu bạn gắn máy vào tài khoản trên trang web, máy chủ lưu thêm liên kết đó và tên bạn đặt cho máy.
- **Lưu ở đâu, bao lâu:** máy chủ do tác giả vận hành. Serial và MAC được mã hóa; bốn ký tự cuối vẫn đọc được để tìm máy. Log bị xóa sau 30 ngày, số ngày hoạt động sau 180 ngày, lịch sử của máy sau 2 năm; máy im lặng 2 năm thì bị xóa.
- **Đi qua Home Assistant:** nếu panel không tới được máy chủ, Home Assistant của bạn chuyển hộ gói đã ký tới đúng máy chủ đó. Home Assistant không đọc, không lưu, không ghi log, chỉ thêm ghi chú rằng gói được chuyển hộ.
- **Ngừng:** tắt trên panel, hoặc xóa máy trên trang web. Máy im lặng và hồ sơ, log, lịch sử của máy bị xóa. Nếu lúc đó mất mạng, lệnh xóa được gửi khi có mạng lại. Trong 2 năm, máy chủ chỉ giữ mã khóa của máy cùng ngày xóa, để lời đồng ý cũ không đăng ký lại được máy, và danh sách thao tác của tác giả và người được tác giả cấp quyền.

## Xóa dữ liệu
- Tắt chia sẻ sẽ xóa bộ đệm trên panel và dữ liệu của panel đó trên Home Assistant.
- Action `lumio_panel.delete_analytics_data` (hoặc "Xóa dữ liệu đã thu" trên panel) xóa dữ liệu cục bộ. Không chọn panel thì còn yêu cầu relay xóa toàn bộ dữ liệu của nhà bạn và tạo mã ẩn danh mới.

## Căn cứ pháp lý
Sự đồng ý tự nguyện, cụ thể, rõ ràng và có thể rút lại của bạn (Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15, hiệu lực từ 01/01/2026; tương thích GDPR điều 7).

## Liên hệ
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
