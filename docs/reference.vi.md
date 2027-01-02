# Tham chiếu Lumio Panel

Tiếng Anh: [reference.md](reference.md). Cách cài và ghép nối nằm trong [README](../README.vi.md).

## Thiết bị hỗ trợ

- Panel Lumio: phần cứng Sunmi V1s (V1s Ver 1 và V1s Ver 2) và Sunmi P1 4G (P1 (4G) Ver 1 và P1 (4G) Ver 2) chạy ROM Lumio cùng app Lumio và Lumio Core. Mỗi config entry ghép một panel.
- Bộ giả lập Lumio trong `simulator/` hoạt động như một panel để thử trên PC.
- Panel có app Lumio cũ (chỉ Lumio Link v1) vẫn ghép nối và báo trạng thái nhưng không có điều khiển. Home Assistant hiện mục sửa chữa cho tới khi cập nhật app.

Không hỗ trợ máy tính bảng, điện thoại Android khác hay trình duyệt kiosk.

## Chức năng hỗ trợ

Tên thực thể mở đầu bằng tên nhóm, nên trên trang thiết bị của Home Assistant các mục cùng việc đứng cạnh nhau. Nút **Truy cập** ở đó mở trang Lumio của màn: cùng các cài đặt này, chia sáu nhóm cùng tên với Cài đặt trên máy, chọn bằng hình.

| Nhóm | Thực thể | Ghi chú |
| --- | --- | --- |
| Dùng hằng ngày | Độ sáng màn hình, Loa, Đánh thức màn hình, Nhắn lên màn, Chạm trên màn, Chuyển động, Hình camera, Trạng thái màn, Hẹn giờ, Trợ lý | Loa phát TTS và âm thanh từ nguồn media của Home Assistant. Chạm trên màn báo chạm thẻ, bật cảnh, giữ để mở khóa, đổi trang. Hẹn giờ cần ứng dụng 1.2.1 và Home Assistant 2026.12. Trợ lý có ở màn đã cài trợ lý giọng nói, cho biết đang chờ, đang nghe, đang xử lý hay đang trả lời. |
| Màn chính | Bố cục, Chế độ đơn giản, Nút micro, Biểu tượng chuyển động, Cho sửa trên màn, Kiểu bố cục, Độ thoáng, Trang mở đầu | Kiểu bố cục là mục chẩn đoán. Hai mục cuối tắt sẵn: app chỉ lưu, không vẽ theo. |
| Chủ đề, Hình nền | Chủ đề, Màu nhấn, Sắc độ, Đậm nhạt; Hình nền, Độ mờ, Độ tối | |
| Màn chờ | Màn chờ, Cảnh động, Mẫu có sẵn, Nền, Đồng hồ, Hiện sau, Đổi ảnh sau | Mẫu, nền, đồng hồ chỉ có ở màn có màn chờ tùy biến ([Màn chờ](#màn-chờ)). |
| Màn hình, Âm thanh, Camera | Xoay 180°; Âm lượng, Tiếng chạm; Camera, Chế độ, Hình/giây, Độ sáng, Mức sáng khi chỉnh tay (ứng dụng 1.2.2) | |
| Cập nhật | Ứng dụng, Bộ cập nhật, Hệ thống, Lần dò gần nhất | Kênh ổn định hoặc beta, mirror công khai hoặc kho riêng. |
| Quản trị | Chế độ bảo trì, Hiện Cài đặt trên màn, Khởi động lại ứng dụng, Khởi động lại máy, Chụp màn hình, Thu hồi quyền truy cập; Đã đặt PIN, Chờ đặt lại PIN, Khóa ứng dụng, Cài đặt đang hiện, Mở khẩn cấp bằng cử chỉ | Năm mục cuối là chẩn đoán. |
| Riêng tư | Gửi số liệu sử dụng, Gửi báo cáo lỗi | |
| Mạng, Máy | Wi-Fi, Sóng Wi-Fi (tắt sẵn); Nhiệt độ, năm nhiệt độ chi tiết, Nguồn điện, Điện áp, Mức pin, Trạng thái pin, Sạc pin, Khởi động lúc, Tự kiểm tra, Ảnh chụp màn hình | Màn báo mục nào thì có mục đó. Nhiệt độ trong khoang máy lấy từ cảm biến NTC ở chân pin: máy còn pin thì đó là nhiệt độ của pin, chưa nối cảm biến thì không có. Ba mục về pin chỉ có trong lúc "Hiện pin của máy" bật trên màn (ứng dụng 1.2.2). |

Ngoài các thực thể trên, tích hợp còn có:

- **Báo khói, gas, CO, rò nước** trên mọi màn và điện thoại, lặp tới khi có người bấm Đã biết: [README](../README.vi.md#báo-khói-gas-rò-nước).
- **Mỗi biến tần Luxpower** mà màn đọc là một thiết bị riêng, kèm cảm biến cho bảng Năng lượng (thử nghiệm): [README](../README.vi.md#biến-tần-điện-mặt-trời).
- **Mỗi thiết bị Tuya** chạy trong mạng nhà là một thiết bị riêng (thử nghiệm): [README](../README.vi.md#thiết-bị-tuya-trong-mạng-nhà-thử-nghiệm).
- **Lời nhắc trong Sửa chữa** khi Home Assistant cũ hơn 2026.12.2.

Màn đã ghép từ bản 0.6.0 trở về trước giữ nguyên mã thực thể (entity ID), chỉ tên hiển thị đổi. Tên bạn tự đặt thì không đổi.

Hành động, device trigger, condition và device action có trong [automation.md](automation.md). Thiết lập trợ lý giọng nói có trong [automation-voice.md](automation-voice.md).

## Thông số khi cài đặt

| Ô | Ý nghĩa |
| --- | --- |
| Panel | Panel tìm thấy qua zeroconf (`_lumio-panel._tcp`). Chọn không để tự nhập địa chỉ. |
| Máy chủ | IP hoặc tên máy của panel, ví dụ `192.0.2.57`. |
| Cổng | Cổng Lumio Link, mặc định `8766`. |
| Mã | Mã ghép 6 số hoặc QR trên panel. Mã hết hạn sau ít phút. |
| Khóa | Chỉ dùng cho panel được cấp khóa trước. Để trống khi dùng mã. |

**Cấu hình lại** đổi máy chủ và cổng của cùng panel. **Ghép nối lại** (xác thực lại) hỏi mã mới khi panel không còn nhận thông tin đã lưu.

## Thông số cấu hình

Mở **Cài đặt › Thiết bị & dịch vụ › Lumio Panel › Cấu hình**.

| Bước | Thông số |
| --- | --- |
| Nguồn cập nhật | Kênh phát hành (ổn định hoặc beta). Token GitHub chỉ đọc cho kho riêng; để trống dùng mirror công khai. |
| Đặt PIN | 4 đến 8 số để mở Cài đặt trên panel. |
| Cấu hình Wi-Fi | Tên mạng, bảo mật (WPA, mở, WEP), mật khẩu, mạng ẩn. Panel hỏi xác nhận và quay lại mạng cũ nếu mạng mới lỗi. |
| Trợ lý giọng nói Lumio | Khóa API Google, câu gọi (mặc định tắt, chọn trong các câu có sẵn), hội thoại liên tục, giọng trợ lý (tự động, hoặc một giọng bất kỳ của các bộ đọc giọng đã cài), tên trợ lý, ngôn ngữ (vi hoặc en). Trong **Cài đặt thêm**: quy tắc, gói giọng offline, nhận giọng Google Cloud, độ im lặng kết thúc câu, tiếng báo. Thời gian chờ câu tiếp, số câu mỗi cuộc trò chuyện và thời gian nhớ chỉ hiện ở đó khi đã đổi bằng `lumio_panel.configure_voice`. Trang **Cài đặt › Âm thanh › Trợ lý giọng nói** trên màn hiện cùng bộ cài đặt này, sửa bên nào bên kia đổi theo. |
| Bảo mật · báo động | Mã báo động lưu sẵn cho `alarm_disarm`, hoặc xóa để panel luôn hỏi mã. |
| Tiền điện (EVN) | Cảm biến điện năng (Wh, kWh hoặc MWh), bậc giá sinh hoạt EVN dạng `giới hạn:giá` (đồng/kWh chưa VAT), VAT %. Panel có hỗ trợ nhận điện năng 24 giờ / 30 ngày và tiền điện tháng này. |
| Cảm biến năng lượng | Cảm biến cho thẻ năng lượng: theo bảng Năng lượng, hoặc tự chọn cho điện mặt trời (tối đa 32 dàn), lưới, pin lưu trữ và điện nhà dùng. Công suất tính bằng W, kW hoặc MW; điện năng tính bằng Wh, kWh hoặc MWh. Một cài đặt cho cả nhà. Chưa khai bán mà có đẩy điện lên lưới thì kWh nhà dùng hôm nay cao hơn thật; tình trạng này kéo dài 10 phút thì Home Assistant hiện một mục sửa chữa. Chỉ hiện với panel có hỗ trợ. |
| Camera trên màn | Những camera mà thẻ chỉ tải hình khi chạm. Camera có cảm biến pin đã được chọn sẵn. Chỉ hiện với panel có hỗ trợ (Lumio Panel 1.0.0 trở lên). |
| Video camera | Số camera Home Assistant chuyển đổi video cùng lúc cho các panel, từ 0 đến 8, tính cho cả nhà. Mặc định 2; 0 là chỉ xem ảnh. Có hiệu lực ngay. Chỉ hiện với panel có hỗ trợ (từ Lumio Panel 1.0.0). |

Mở khóa, cửa, cổng bằng giọng nói mặc định tắt. Quản trị viên bật cho từng panel ở **Lumio** trên thanh bên › **Giọng nói**, rồi chọn thiết bị.

Pipeline giọng nói (nhận giọng Google AI, đọc giọng Piper `vi_VN-vais1000-medium` cục bộ): xem [voice-local.vi.md](voice-local.vi.md).

Chu kỳ cập nhật không chỉnh được.

## Màn chờ

Panel có màn chờ tùy biến (app Lumio có cap `saver_config`) có thêm mục **Màn chờ** trong card Lumio và ba thực thể. Panel giữ thiết lập; Home Assistant đọc và gửi thay đổi kèm revision vừa thấy. Panel cũ chỉ có danh sách chọn chủ đề màn chờ.

![Mục Màn chờ trong card Lumio](img/screensaver-presets.png)

| Thẻ | Sửa được gì |
| --- | --- |
| Mẫu | Kính & kim loại (`scene`), Cổ điển (`classic`), Ảnh (`photo`), Tối giản (`minimal`), Bảng tin (`dashboard`). Sửa thêm bất kỳ mục nào thì nhãn thành Tùy chỉnh (`custom`). Mẫu Ảnh cần ít nhất một ảnh. |
| Nền | Cảnh động, một ảnh, album ảnh hoặc màu trơn (vẽ tối đa 20 % độ sáng). Thư viện tối đa 24 ảnh: tải lên JPEG, PNG hoặc WebP dưới 15 MB và 40 megapixel, hoặc chọn trong Media cục bộ. Home Assistant lưu mỗi ảnh thành JPEG tối đa 600 KB, vừa 1280×720. Đổi ảnh sau 10 giây đến 1 giờ, trộn ngẫu nhiên, khung ảnh, độ tối lớp phủ 0–80 %. Chọn cảnh trên lưới ảnh; cảnh card chưa có ảnh hiện tên. |
| Khối | Đồng hồ, ngày, âm lịch, thời tiết, không khí (AQI), trong nhà, hoạt động, thông báo và tối đa 4 cảm biến; mỗi khối bật/tắt, nằm ở vùng chính, cột phải hoặc dải dưới. Kéo tay nắm, hoặc dùng phím mũi tên trên tay nắm. Khối ở vùng mà bố cục không vẽ vẫn được giữ nhưng không hiện; card có cảnh báo. Panel có mặt đồng hồ (0.5.0) cho chọn thêm kiểu đồng hồ ở đây: Số, Kim, Cung mặt trời, Âm lịch hoặc Số lớn. |
| Sáng và đêm | Đèn nền ban ngày 5–40 %. Ban đêm: chỉ đồng hồ hổ phách, hoặc giữ bố cục và tối hơn. Mỗi mẫu có mặc định đêm riêng (Kính & kim loại, Tối giản: đồng hồ; các mẫu khác: tối hơn). Giờ đêm theo thiết lập đêm của panel. |

| Thực thể | Giá trị |
| --- | --- |
| Select **Screensaver preset** (`screensaver_preset`) | `scene`, `classic`, `photo`, `minimal`, `dashboard`, `custom` (chỉ là nhãn, không chọn được). Thuộc tính chứa toàn bộ cấu hình và revision. |
| Select **Screensaver background** (`screensaver_background`) | `scene`, `image`, `album`, `color` |
| Giá trị số **Đổi ảnh sau** (`screensaver_photo_interval`) | Đổi ảnh album sau (giây), 10–3600 |
| Danh sách chọn **Đồng hồ màn chờ** (`screensaver_clock`) | `digital` (Số), `analog` (Kim), `solar` (Cung mặt trời), `lunar` (Âm lịch: pha trăng và ngày âm), `bold` (Số lớn). Chỉ có ở panel báo hỗ trợ kiểu đồng hồ (`saver_clock`); danh sách là các kiểu panel vẽ được. |

Danh sách chọn chủ đề màn chờ có tên 13 cảnh ROM (Bọt thủy tinh, Vũ trụ, Pha lê, Đồi cát, Khối hình học, Xoắn kép, Lò xo, Đèn lồng, Chất lỏng, Hoa sen, Dải lụa, Đá mài, Bánh răng); cảnh bản này chưa biết thì hiện nguyên id.

Hành động (quản trị), device action **Đổi kiểu màn chờ** và blueprint `screensaver_context.yaml` có trong [automation.md](automation.md). Nếu màn chờ trên panel vừa đổi, hành động báo lỗi `saver_stale` và card hiện nút **Tải lại**.

## Hành động

Mọi hành động Lumio, như trong **Công cụ nhà phát triển → Hành động**. Mỗi hành động nhận panel qua `device_id` trừ khi trường ghi khác. Một số hành động cần quyền quản trị (ví dụ hiện Cài đặt, kiosk và PIN); Home Assistant từ chối với người dùng khác. Lỗi có bản dịch; xem [Khắc phục sự cố](#khắc-phục-sự-cố). Chi tiết trường và ví dụ: [automation.md](automation.md).

| Hành động | Tên | Chức năng |
| --- | --- | --- |
| `lumio_panel.install_rom` | Cài đặt ROM | Cài bản ROM mới nhất trên panel đã chọn. |
| `lumio_panel.set_layout` | Đặt bố cục panel | Áp dụng thay đổi vào phiên bản bố cục đang xem. |
| `lumio_panel.set_screensaver` | Đặt màn chờ | Đổi màn chờ của panel. Gửi riêng một kiểu mẫu, hoặc các trường cần đổi, kèm revision hiện tại. |
| `lumio_panel.set_wallpaper` | Đặt hình nền màn chính | Đổi hình nền sau màn chính của panel. Ảnh luôn được làm tối ít nhất 55% để thẻ vẫn dễ đọc. |
| `lumio_panel.add_wallpaper_image` | Thêm ảnh hình nền | Thêm ảnh vào hình nền màn chính của panel. Home Assistant thu ảnh về JPEG 1280×720. |
| `lumio_panel.remove_wallpaper_image` | Xóa ảnh hình nền | Xóa ảnh Home Assistant đã lưu cho hình nền màn chính của panel. |
| `lumio_panel.add_screensaver_image` | Thêm ảnh màn chờ | Thêm ảnh từ trình duyệt media vào màn chờ của panel. Home Assistant thu ảnh về JPEG 1280×720. |
| `lumio_panel.remove_screensaver_image` | Xóa ảnh màn chờ | Xóa ảnh Home Assistant đã lưu cho màn chờ của panel. |
| `lumio_panel.speak` | Đọc thông báo | Đọc thông báo trên panel đã chọn. |
| `lumio_panel.broadcast` | Thông báo cho cả nhà | Hiện một câu ngắn bằng chữ lớn trên các màn Lumio và đọc to ở đó. Không chọn panel thì báo mọi màn, kèm loa trợ lý của hãng khác nếu đọc được thông báo. Xin phản hồi thì nhận tên màn đã nhận và màn bị lỡ. |
| `lumio_panel.save_template` | Lưu mẫu ARGB | Tạo hoặc thay thế mẫu đèn dùng chung. |
| `lumio_panel.delete_template` | Xóa mẫu ARGB | Xóa mẫu đèn khỏi tất cả các panel. |
| `lumio_panel.reorder_templates` | Sắp xếp mẫu ARGB | Cập nhật thứ tự của toàn bộ mẫu đèn dùng chung. |
| `lumio_panel.set_edit_visible` | Cho phép chỉnh sửa bố cục | Hiện hoặc ẩn phần chỉnh sửa bố cục trên panel. |
| `lumio_panel.set_settings_visible` | Ẩn hoặc hiện Cài đặt | Thay đổi mục Cài đặt trên thanh điều hướng. |
| `lumio_panel.set_kiosk` | Đặt chế độ kiosk | Khóa panel hoặc mở khóa tạm thời. |
| `lumio_panel.reset_pin` | Yêu cầu đặt lại PIN | Yêu cầu đặt PIN mới khi mở Cài đặt lần tới. |
| `lumio_panel.reboot` | Khởi động lại panel | Khởi động lại cả màn, khoảng một phút thì lên lại. Màn từ chối trong 5 phút đầu sau khi bật, khi đang cài bản cập nhật và khi đang báo động. Cần app 1.2.2. |
| `lumio_panel.set_channel` | Đặt kênh cập nhật | Đặt kênh cập nhật cho panel đã chọn tới khi panel kết nối lại với Home Assistant. Muốn đổi hẳn thì chọn kênh ở **Cấu hình › Nguồn firmware**. App trên panel phải hỗ trợ thao tác này. |
| `lumio_panel.send_notification` | Gửi thông báo tới panel | Hiện thông báo trên panel đã chọn. |
| `lumio_panel.backup_config` | Sao lưu cấu hình panel | Lưu cấu hình panel lên Home Assistant. |
| `lumio_panel.restore_config` | Khôi phục cấu hình panel | Khôi phục cấu hình panel từ bản đã lưu trên Home Assistant. Bật `previous` để dùng bản sao lưu ngay trước bản gần nhất. |
| `lumio_panel.configure_voice` | Cấu hình trợ lý giọng nói | Tạo hoặc cập nhật trợ lý Gemini của Lumio và pipeline Assist. Không có trường nào thì chỉ trả về trạng thái hiện tại. |
| `lumio_panel.end_voice_session` | Kết thúc phiên trò chuyện | Đóng phiên trò chuyện đang mở trên một panel, hoặc trên mọi panel nếu không chọn panel. Panel ngừng nghe và quên nội dung cuộc trò chuyện. |
| `lumio_panel.alarm_disarm` | Tắt báo động | Tắt báo động bằng mã đã lưu trong thiết lập Bảo mật của Lumio. Panel chỉ gọi sau khi nhập đúng PIN quản trị Lumio. |
| `lumio_panel.show_camera` | Mở camera trên panel | Bật màn hình panel và mở toàn màn luồng camera. Panel cần hỗ trợ show_camera. |
| `lumio_panel.send_feedback` | Gửi phản hồi | Gửi phản hồi cho tác giả Lumio. Chỉ gửi nội dung bạn viết, phiên bản app/HA và log đã lọc nếu bạn chọn. Không tới được máy chủ Lumio thì báo cáo nằm trong hộp thư đi `/config/lumio_panel/feedback/outbox`, tải được từ bảng điều khiển Lumio. |
| `lumio_panel.delete_analytics_data` | Xóa dữ liệu phân tích | Xóa dữ liệu phân tích của một panel, ở HA và trên panel. Không chọn panel thì xóa tất cả, yêu cầu máy chủ Lumio xóa dữ liệu của nhà này và tạo mã ẩn danh mới. |
| `lumio_panel.set_simple_mode` | Đặt chế độ đơn giản | Bật hoặc tắt màn hình đơn giản (khách) của panel và chọn 4–6 ô. |
| `lumio_panel.set_maintenance` | Đặt chế độ bảo trì | Khóa màn bằng trang Đang bảo trì, kèm lý do và giờ dự kiến xong, hoặc mở lại. Cảnh báo và chuông cửa vẫn hiện; mã PIN Cài đặt của màn cũng tắt được. |
| `lumio_panel.set_card_tap` | Chọn thẻ nào mở khi chạm | Chọn thẻ nào mở trang toàn màn hình khi chạm, theo nhóm hoặc từng thẻ. Thẻ không mở vẫn dùng được các nút trên thẻ. |
| `lumio_panel.set_card_look` | Tùy chỉnh thẻ | Chỉnh từng thẻ trên màn: tên, màu, các hàng nút và phần nào không hiện. Chỉ đổi những mục ghi ở đây. Thẻ đang cảnh báo vẫn hiện đủ. |
| `lumio_panel.copy_settings` | Chép cấu hình sang panel khác | Chép bố cục, màu chủ đề, màn chờ và hình nền của một màn sang tối đa 8 màn khác. Chỉ xem trước, trừ khi `dry_run` là `false`. Trả về từng phần được chép hay không. |
| `lumio_panel.undo_copy` | Hoàn tác lần chép cấu hình | Đưa một màn về như trước lần chép gần nhất, trong 7 ngày. |

## Cập nhật dữ liệu

- Panel đẩy trạng thái qua Lumio Link (WebSocket trên TLS, `local_push`). Home Assistant ping mỗi 15 giây và kết nối lại sau 1, 2, 5, 10, rồi mỗi 15 giây.
- Thực thể báo không khả dụng khi mất kết nối và tự trở lại khi kết nối lại. Home Assistant ghi log một lần khi mất và một lần khi có lại.
- Bản firmware được kiểm mỗi 6 giờ và khi đổi tùy chọn kênh. Gói tải về được kiểm chữ ký và SHA-256 trước khi panel cài.
- Số tổng ẩn danh theo ngày, chỉ khi chủ panel đã đồng ý trên panel, được thu mỗi giờ.

## Tình huống sử dụng

- Mỗi phòng một panel gắn tường với dashboard Lumio, đèn, cảnh và camera.
- Chuông cửa hoặc báo động: hiện camera trên mọi panel và đọc cảnh báo (`show_camera`, blueprint "báo động kích hoạt").
- Chế độ đêm: giảm đèn nền, bật màn chờ khi đi ngủ, đánh thức màn khi có chuyển động.
- Trợ lý giọng nói tiếng Việt hoặc tiếng Anh: bấm nút micro, hoặc dùng bộ câu đánh thức của Home Assistant với câu có sẵn của bộ đó, ví dụ "Okay Nabu". Lumio chưa có câu gọi riêng.
- Bảo trì nhiều panel: cài cập nhật app và ROM từ Home Assistant, sao lưu và khôi phục cài đặt panel.

## Ví dụ

Đánh thức màn và báo khi có người bấm chuông:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.front_door_ding
    to: "on"
actions:
  - action: button.press
    target:
      entity_id: button.living_room_panel_wake
  - action: lumio_panel.show_camera
    data:
      device_id: 0123456789abcdef0123456789abcdef  # device ID của panel
      entity_id: camera.front_door
  - action: tts.speak
    target:
      entity_id: tts.google_translate_vi_com
    data:
      media_player_entity_id: media_player.living_room_panel_speaker
      message: "Có người bấm chuông cửa"
```

Chạy script khi chạm thẻ trên panel, dùng thực thể sự kiện:

```yaml
triggers:
  - trigger: state
    entity_id: event.living_room_panel_panel_touch
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type == 'card_tapped' }}"
actions:
  - action: script.movie_mode
```

Đổi màn chờ sang Tối giản lúc đi ngủ (automation chạy với quyền quản trị):

```yaml
triggers:
  - trigger: time
    at: "22:30:00"
actions:
  - action: lumio_panel.set_screensaver
    data:
      device_id: 0123456789abcdef0123456789abcdef  # device ID của panel
      config:
        preset: minimal
```

Thêm ví dụ và các blueprint kèm sẵn trong [automation.md](automation.md).

## Giới hạn đã biết

- Chỉ chạy trong mạng nội bộ. Home Assistant và panel phải kết nối trực tiếp; không có máy chủ trung gian trên cloud.
- Tự phát hiện cần mDNS giữa panel và Home Assistant. Một số router và cầu mạng máy ảo chặn mDNS (máy ảo Home Assistant nối mạng qua macvtap cần bật `trustGuestRxFilters` cho card mạng); xem [troubleshooting.md](troubleshooting.md). Luôn thêm được panel bằng địa chỉ.
- Panel cần địa chỉ Home Assistant nội bộ (Cài đặt › Hệ thống › Mạng) để gọi ngược lại.
- Camera dựa trên ảnh chụp, không phải luồng RTSP liên tục.
- Ảnh nhập ngay trên panel không có bản xem trong Home Assistant; xem trước cảnh 3D trong card là ảnh tĩnh.
- Trợ lý giọng nói cần khóa API Google cho giọng cloud. Gói giọng offline chỉ dùng để đọc câu trả lời.
- Điều khiển phụ thuộc phiên bản app Lumio. App cũ hiện mục sửa chữa và chỉ có thực thể cơ bản.
- Panel nạp lại có danh tính mới; ghép lại sẽ đề nghị thay entry cũ để giữ entity ID.
- Nếu bạn bật lại **Thêm vào thanh bên** cho dashboard `/lumio` do bản 0.5.16 trở về trước tạo, thanh bên sẽ có hai mục **Lumio**; cả hai mở cùng một dashboard, hãy tắt lại hoặc ẩn một mục khi chỉnh thanh bên.

## Khắc phục sự cố

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tự phát hiện panel | Thêm bằng địa chỉ. Kiểm multicast trên router hoặc cầu mạng máy ảo ([troubleshooting.md](troubleshooting.md)). |
| Mục sửa chữa "panel khác trả lời" | Router đã cấp địa chỉ mới cho panel. Cứ để panel bật, Home Assistant thường tự tìm lại sau vài phút. Sau 10 phút vẫn còn thì đọc địa chỉ ở Cài đặt › Máy và cập nhật › Thông tin máy trên panel rồi dùng **Cấu hình lại**. |
| Mã ghép bị từ chối | Mã hết hạn nhanh. Mở lại màn ghép trên panel và nhập mã mới. |
| Thực thể không khả dụng | Panel tắt, ngủ mất Wi-Fi hoặc ở mạng khác. Tự trở lại khi kết nối lại. Sau 30 phút có mục sửa chữa mời gửi báo cáo. |
| Mục "App panel quá cũ" | Cài bản cập nhật app Lumio từ thực thể cập nhật của panel. |
| Mục "vẫn dùng kênh cập nhật …" | Khởi động lại panel, Home Assistant sẽ đặt lại kênh. Kênh được chọn ở **Cấu hình › Nguồn firmware**, không chọn trên panel. |
| Mục "GitHub từ chối token" | Tạo token chỉ đọc mới và nhập ở **Cấu hình › Nguồn cập nhật**, hoặc xóa để dùng mirror công khai. |
| Cập nhật lỗi hoặc bị hoàn tác | Xem kết quả lần cuối của thực thể cập nhật; panel giữ bản cũ. Gửi báo cáo từ mục sửa chữa hoặc tab Phản hồi. |
| Chẩn đoán | **Tải xuống chẩn đoán** ở trang thiết bị. Thông tin đăng nhập và dữ liệu cá nhân đã được xóa. |

## Tác giả

© 2026 Felix Nguyễn (Nguyễn Tiến Thành) · [felixnguyen.tech](https://felixnguyen.tech/gioi-thieu/). Giấy phép Apache-2.0, xem [LICENSE](../LICENSE) và [NOTICE](../NOTICE).
