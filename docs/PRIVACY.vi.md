# Chính sách quyền riêng tư của Lumio

`policy_version: 2` · hiệu lực 01/01/2027 · [English](PRIVACY.md)

Lumio là panel Home Assistant của Felix Nguyễn (Nguyễn Tiến Thành). Chính sách này gồm ba phần: **dữ liệu phân tích ẩn danh** (chỉ khi bạn đồng ý), **phản hồi** (chỉ khi bạn bấm Gửi) và **đăng ký máy với Lumio** (chỉ khi bạn bật, từ Lumio 1.0.0).

## Lựa chọn của bạn
- Panel hỏi một lần khi thiết lập: **Đồng ý** hoặc **Không đồng ý**. Không có lựa chọn chọn sẵn và không thu gì cho tới khi bạn chọn.
- Bạn tắt bất cứ lúc nào trên panel, ở Cài đặt › Hệ thống › PIN và riêng tư (Lumio 1.1.1 trở về trước: Cài đặt › Thông tin máy), hoặc bằng công tắc *Gửi số liệu sử dụng định kỳ* trên Home Assistant. Home Assistant được tắt, nhưng chỉ bật lại được với đúng phiên bản chính sách bạn đã đồng ý trên panel.
- Phần phân tích đổi thì số phiên bản tăng và panel hỏi lại. Panel ngừng đếm và Home Assistant ngừng gửi cho tới khi bạn đồng ý bản mới. Số liệu thu theo phiên bản 1 không được gửi: cả panel và Home Assistant xóa phần còn giữ.
- Phản hồi là việc riêng: mỗi lần bấm Gửi là một lần đồng ý, kể cả khi tắt phân tích. Khi tắt phân tích, chỉ gửi nội dung bạn viết và số phiên bản.

## Dữ liệu được thu (chỉ khi đồng ý)
- Mã cài đặt ngẫu nhiên của Home Assistant và mã panel suy ra từ đó. Không suy ra được số serial hay địa chỉ MAC, và không nối với phần đăng ký máy.
- Phiên bản: app, core, ROM, đời máy (V1s Ver 1, V1s Ver 2, P1 Ver 1, P1 Ver 2), Home Assistant, integration, ngôn ngữ.
- Tổng theo ngày: thời gian chạy, số phút sáng màn, số lần khởi động, số lần nối lại Link và số phút mất kết nối, mức sóng Wi-Fi, RAM trống, nhiệt độ cao nhất, số lần quá nhiệt.
- Số lần sử dụng theo ngày: loại trang đã mở (trang chủ, một phòng, cảnh…) và từng mục Cài đặt, số lần chạm thẻ theo **loại** thiết bị (đèn, công tắc…), số lần chạy cảnh, số phút camera và màn chờ, số lần mở bảng kéo xuống.
- Trợ lý giọng nói: số phiên, mã lỗi, câu do Home Assistant tự xử lý hay phải hỏi AI, và thời gian chờ trả lời.
- Tính năng đã dùng hoặc bỏ dở, chỉ là số đếm theo ngày: sửa thẻ, sửa bảng kéo xuống, thử và dùng chủ đề, chỉnh chữ, chọn giọng trợ lý, gọi giữa các màn, tự kiểm tra máy, hướng dẫn từng bước.
- Tùy chọn nào đang bật, chỉ có hoặc không: chủ đề và chữ khác mặc định, gọi trợ lý bằng lời, chế độ ban đêm, chủ đề theo dịp, chế độ đơn giản, gọi thoại, tự cập nhật, tắt tiếng bấm, tắt chuyển động, tắt màn chờ.
- Lỗi: loại lỗi khi app dừng và các dòng stack Lumio/Android/Java (không bao giờ gửi nội dung thông báo lỗi), số lần "không phản hồi", mã kết quả cập nhật.
- Log, chỉ khi bạn tick "Kèm log" lúc gửi phản hồi: cảnh báo gần đây của Lumio và integration Lumio trên Home Assistant.

## Phần phân tích không bao giờ thu
Ảnh, khung hình camera, video, âm thanh hoặc ghi âm, văn bản giọng nói, nội dung thông báo, ảnh chụp màn hình; IP, MAC, tên Wi-Fi, địa chỉ Home Assistant, token, PIN, mật khẩu, khóa, số serial, IMEI, Android ID; tên thiết bị, entity ID, tên khu vực/phòng, tên người; giờ của từng lần bấm; vị trí, múi giờ, lịch, danh bạ; bố cục và mẫu của bạn; log của app khác hoặc của hệ thống.

Trước khi lưu hay gửi, cả panel và Home Assistant đều xóa địa chỉ IP/MAC, email, số điện thoại, URL, token, tên Wi-Fi, đường dẫn tệp và entity ID khỏi văn bản và log, và bỏ mọi trường không có trong danh sách trên.

Phản hồi là chữ bạn tự viết, nên có thể chứa tên hay thông tin bạn ghi vào đó. Chữ bạn viết và log bạn kèm theo được che tự động các mục vừa nêu, nhưng việc che theo mẫu có thể sót, ví dụ tên một người hay một căn phòng. Đừng ghi thông tin bạn không muốn gửi.

## Giọng nói đi đâu
Trợ lý giọng nói chỉ chạy sau khi Home Assistant có khóa Google AI Studio. Lời bạn nói không tới tác giả Lumio; nếu bạn đồng ý phân tích thì chỉ đếm số phiên giọng nói, mã lỗi và thời gian chờ.

| Bước | Đi đâu |
|---|---|
| Bạn nói với panel | Tiếng nói đi từ panel tới Home Assistant của bạn. Địa chỉ `http://` thì không được mã hóa trong mạng nhà; `https://` thì có. |
| Nhận giọng thành chữ | Google Gemini, hoặc Google Cloud nếu bạn bật tùy chọn đó. |
| Trả lời | Home Assistant tự làm trước các lệnh nó hiểu. Phần còn lại gửi dạng chữ tới Google Gemini, kèm quy tắc của trợ lý và các thiết bị bạn chia sẻ với Assist (tên, phòng, trạng thái). |
| Đọc câu trả lời | Giọng **Nhanh**: Piper trong Home Assistant của bạn nếu có ngôn ngữ đó, không thì Google Translate, không nữa thì Gemini. Giọng **Tự nhiên**: Gemini. |

Nếu bạn chọn bộ nhận giọng hay đọc giọng khác cho pipeline Lumio trong Home Assistant thì tiếng nói hoặc chữ đi tới bộ đó.

- **Trò chuyện trực tiếp** (Gemini Live) mặc định tắt, bật riêng cho từng màn. Trong lúc trò chuyện, tiếng nói đi từ màn tới Home Assistant của bạn rồi đi thẳng tới Google, kèm quy tắc của trợ lý và các thiết bị bạn chia sẻ với Assist. Google trả tiếng nói về cùng đường đó. Home Assistant không lưu, không ghi nhật ký lời nói. Với khóa miễn phí, Google được dùng dữ liệu này để cải tiến sản phẩm và có thể có người đọc. Google chỉ cho người từ 18 tuổi trở lên dùng.
- Sau câu trả lời, micro mở lại vài giây (mặc định 6) để bạn nói tiếp. Tắt **Nghe tiếp sau khi trả lời** nếu không muốn.
- Câu đánh thức mặc định tắt. Khi bật, panel gửi liên tục tiếng từ micro tới Home Assistant của bạn trong lúc màn sáng và không phát gì. Bộ nhận câu gọi ở đó chờ câu gọi; chỉ phần nói sau đó mới được chuyển sang nhận giọng.
- Gọi thoại giữa các màn mặc định tắt. Micro chỉ mở khi người đứng ở màn đó gọi đi hoặc bấm **Nghe**. Tiếng micro thu được đi tới Home Assistant của bạn để chuyển sang màn kia, không lưu và không ghi nhật ký. Nếu câu đánh thức đang bật, Home Assistant cũng chờ câu đó trong lúc gọi, và vài giây nói sau nó được chuyển sang nhận giọng.
- Mỗi lần Home Assistant khởi động, Lumio gửi cho Gemini một chữ "OK" ngắn kèm quy tắc và thiết bị như trên, để câu hỏi đầu tiên không bị chậm.
- Thông báo gửi tới panel có thể do bộ đọc giọng mặc định của Home Assistant đọc, bộ này có thể ở trên đám mây.
- Google xử lý dữ liệu theo [điều khoản của Google](https://aistudio.google.com/docs/terms), khác nhau giữa khóa miễn phí và khóa trả phí. Muốn ngừng gửi thì gỡ mục Google Gemini trong Home Assistant.

## Ảnh chụp màn hình và tự kiểm tra
- Quản trị viên của Home Assistant chụp được màn hình panel (app và tiện ích sau 1.2.1). Mỗi lần bấm là một ảnh. Màn nhập PIN, mã ghép, mã thêm máy vào tài khoản và ô mật khẩu bị che ngay trên panel, trước khi gửi. Panel hiện dòng báo sau mỗi lần chụp.
- Ảnh đi thẳng tới Home Assistant của bạn, chỉ nằm trong bộ nhớ: ảnh mới thay ảnh cũ, khởi động lại Home Assistant là mất. Không gửi về Lumio. Người dùng Home Assistant nào xem được thực thể ảnh đó thì xem được ảnh.
- Mục Kiểm tra máy mở loa, micro và camera trong lúc kiểm. Tiếng và hình không lưu, không gửi đi; Home Assistant chỉ nhận kết quả của từng phần.

## Mục đích
Tìm và sửa lỗi, quyết định cần cải tiến gì. Người đọc là tác giả Lumio và trợ lý AI Claude của Anthropic, làm việc cho tác giả. Không dùng cho quảng cáo, không bán, không chia sẻ với ai khác.

## Lưu ở đâu, bao lâu
1. Panel giữ tối đa 256 KB trong tối đa 7 ngày.
2. Home Assistant của bạn giữ tối đa 5 MB trong tối đa 30 ngày (`.storage/lumio_panel.analytics`, `/config/lumio_panel/feedback/`).
3. Mỗi ngày một lần, Home Assistant gửi số tổng theo ngày tới máy chủ Lumio (`lumio.felixnguyen.tech`). Số liệu theo ngày của từng máy bị xóa sau khoảng **30 ngày**. Sau đó chỉ còn số tổng theo tuần của mọi nhà cộng lại và loại lỗi, không kèm mã nhà hay mã máy, giữ tối đa **24 tháng**. Phản hồi bạn gửi, cùng log nếu bạn kèm theo, bị xóa sau **90 ngày**.
4. Máy chủ viết các bảng tổng và phản hồi vào một kho GitHub **riêng tư** để tác giả và Claude đọc. Trong bảng không có mã nhà hay mã máy. GitHub có thể còn giữ bản cũ bên trong kho đó thêm một thời gian mà Lumio không định trước được.

Máy chủ thấy địa chỉ IP của mạng nhà bạn lúc nhận nhưng không ghi vào số liệu; chỉ giữ một dạng băm trong một tới hai ngày để chặn phá hoại. Đường đi qua Cloudflare, nên Cloudflare thấy địa chỉ IP và về kỹ thuật đọc được số liệu đi qua. GitHub và Claude là dịch vụ ở Hoa Kỳ.

Nếu không tới được máy chủ, báo cáo nằm trong hộp thư đi. Bạn tải được từ bảng điều khiển Lumio (Phản hồi › Tải báo cáo chưa gửi) và tự gửi.

## Đăng ký máy với Lumio

Mục “Đăng ký máy với Lumio” có từ Lumio 1.0.0, là lựa chọn riêng và **mặc định tắt**. Đồng ý hay từ chối phần phân tích không tính là trả lời mục này. Khi tắt, máy không gửi gì về Lumio qua mục này, vẫn chạy và cập nhật như thường.

Khi bật, khác với phần phân tích, dữ liệu gửi đi **nhận ra được máy của bạn**. Dữ liệu này dùng để hỗ trợ và sửa máy, quyết định lúc phát bản cập nhật, và khóa máy; không dùng cho quảng cáo, không bán. Các mục Mục đích, Lưu ở đâu và Xóa dữ liệu trong tệp này chỉ nói về phân tích và phản hồi.

- **Lúc đăng ký, và khi phải đăng ký lại:** số serial và địa chỉ MAC của Wi-Fi, đời máy, các phiên bản, giờ bạn bấm đồng ý và khóa nhận dạng công khai của máy.
- **Khoảng 5 phút một lần (máy trước bản 1.2.0: khoảng mỗi giờ, và 5 phút một lần trong một giờ sau khi có lệnh):** các phiên bản, kênh cập nhật, ngôn ngữ, đang cắm điện hay chạy pin, bộ nhớ trống theo năm mức, số nhóm phát hành, tình trạng và mã lỗi cập nhật, máy có đang bị khóa từ xa và tới khi nào, kết quả các lệnh, cùng mã nhận dạng, số thứ tự và chữ ký của máy.
- **Khi Lumio lấy nhật ký để sửa lỗi:** tối đa 5.000 dòng nhật ký gần nhất của Lumio Core. Trước khi gửi, máy tìm và che token, địa chỉ web, email, tên Wi-Fi, MAC, IP, số điện thoại, serial và mã thiết bị trong Home Assistant. Máy tự gửi khi Lumio yêu cầu, không hỏi bạn từng lần.
- **Khi bạn tham gia chương trình Beta** (từ Lumio 1.2.1, lựa chọn riêng, **mặc định tắt**, bật thì mục đăng ký máy bật cùng): khoảng 6 giờ một lần, sớm hơn khi có lỗi, tối đa 5 MB mỗi ngày, máy gửi toàn bộ nhật ký hệ thống từ lúc bạn tham gia, của mọi ứng dụng trên máy, cùng bản đang chạy, bộ nhớ, nhiệt độ, nguồn điện và kết quả cập nhật. Trước đó máy tự che mật khẩu, mã truy cập, mã PIN, tên Wi-Fi, địa chỉ mạng và web, email, số điện thoại, số serial, MAC và mã thiết bị trong Home Assistant; vẫn có thể sót vài chỗ, ví dụ tên một thiết bị. Lumio và trợ lý AI Claude của Anthropic đọc để sửa lỗi. Nhật ký nằm ở máy chủ Lumio và một kho GitHub riêng tư, giữ 30 ngày, sau đó chỉ còn số đếm lỗi không kèm mã máy. Bạn rời lúc nào cũng được: máy ngừng gửi ngay, Lumio xóa nhật ký Beta của máy trong 24 giờ kể từ khi nhận được yêu cầu. Riêng GitHub có thể còn giữ bản cũ bên trong kho riêng tư đó thêm một thời gian mà Lumio không định trước được.
- **Phiếu bảo hành:** nếu Lumio ghi phiếu cho máy bạn mua, máy chủ giữ ngày bán và thời hạn bảo hành, gắn với số serial. Lumio nhập hai số này, máy không gửi. Bạn xem được ở trang Máy của tôi; xóa máy thì phiếu cũng bị xóa.
- **Không bao giờ gửi:** hình camera, âm thanh, vị trí, tên Wi-Fi, thiết bị và phòng trong nhà, địa chỉ hay mật khẩu Home Assistant. Trong nhật ký Beta, hình, âm thanh và vị trí vẫn không có; các mục còn lại được che tự động như trên.
- **Qua Home Assistant của bạn:** máy gửi thẳng tới máy chủ Lumio. Khi nối thẳng hỏng ba lần liền, máy gửi nhờ báo cáo này qua Home Assistant của chính bạn, với ít mục hơn. Khi không nối thẳng được, yêu cầu đăng ký và yêu cầu xóa cũng đi đường này, trong gói mã hóa mà Home Assistant không đọc được, và cần tích hợp Lumio từ bản 0.5.20. Nhật ký không bao giờ đi đường này. Home Assistant chỉ chuyển tiếp, không lưu và không thêm thông tin gì về nhà bạn; Lumio biết báo cáo tới bằng đường nào. Nếu máy nối Home Assistant bằng địa chỉ `http://`, báo cáo này không được mã hóa trên đoạn đi trong mạng nhà.
- **Lumio làm được từ xa:** khởi động lại ứng dụng Lumio và xóa bộ nhớ đệm của ứng dụng, bảo máy tìm bản cập nhật, đưa kênh cập nhật về mặc định, hoãn một bản cập nhật tối đa 14 ngày, lấy nhật ký, khóa màn hình, mở khóa màn hình hoặc xem mã mở (kể cả khóa do bạn đặt), ngừng đăng ký máy.
- **Tắt và xóa:** trên máy, vào Cài đặt, Máy và cập nhật, Thông tin máy, Đăng ký máy với Lumio, rồi tắt công tắc; hoặc xóa máy trên trang Máy của tôi nếu có tài khoản. Khi Lumio nhận được yêu cầu, số serial, MAC, nhật ký, lệnh và lịch sử của máy được xóa trong 24 giờ, khỏi bản sao lưu trong 30 ngày. Lumio còn giữ ghi chép việc đã làm và một mã nhận dạng riêng của máy, tối đa 24 tháng. Đang bị khóa thì chưa tắt và chưa xóa được.

**Chính sách đầy đủ:** [Quyền riêng tư khi đăng ký máy với Lumio](https://lumio.felixnguyen.tech/quyen-rieng-tu/), gồm khi nào Lumio khóa màn hình, lệnh ngừng dùng không hạn (hiện chưa gửi được), dữ liệu giữ bao lâu, Cloudflare thấy gì, và tài khoản của bạn. Chỗ nào hai nơi khác nhau thì trang đó đúng.

## Xóa dữ liệu
- Tắt chia sẻ sẽ xóa bộ đệm trên panel và dữ liệu của panel đó trên Home Assistant.
- Action `lumio_panel.delete_analytics_data` (hoặc "Xóa dữ liệu đã thu" trên panel) xóa dữ liệu cục bộ. Không chọn panel thì còn yêu cầu máy chủ Lumio xóa số liệu theo ngày và phản hồi của nhà bạn, rồi tạo mã ẩn danh mới. Số tổng theo tuần và loại lỗi không kèm mã nào nên không tách ra được và vẫn còn tới hết hạn 24 tháng.

## Căn cứ pháp lý
Sự đồng ý tự nguyện, cụ thể, rõ ràng và có thể rút lại của bạn (Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15, hiệu lực từ 01/01/2026; tương thích GDPR điều 7).

## Liên hệ
Felix Nguyễn · https://felixnguyen.tech · GitHub [@Felix-Nguyen05](https://github.com/Felix-Nguyen05)
