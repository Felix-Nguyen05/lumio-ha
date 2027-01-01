# Lumio Panel cho Home Assistant

[English](README.md) · [Nhật ký thay đổi](CHANGELOG.vi.md) · [Tham chiếu: thiết bị, chức năng, thông số, ví dụ, giới hạn, khắc phục sự cố](docs/reference.vi.md)

Lumio Panel kết nối panel của bạn với Home Assistant qua mạng nội bộ. Mỗi panel xuất hiện dưới dạng một thiết bị để bạn điều khiển màn hình và đèn nền, gửi thông báo, xem trạng thái chuyển động, hoặc cập nhật panel.

| Thẻ phòng trên dashboard Lumio | Mục Màn chờ trong card panel |
| --- | --- |
| ![Thẻ phòng Lumio với đèn, rèm, điều hòa và thời tiết](docs/img/room-card.png) | ![Các mẫu màn chờ kèm xem trước](docs/img/screensaver-presets.png)<br>![Hộp duyệt Media để chọn ảnh màn chờ](docs/img/screensaver-media.png) |

Ảnh chụp dùng dữ liệu mẫu.

## Yêu cầu

### Bắt buộc

| Cần có | Thiết lập ở đâu | Thiếu thì |
|---|---|---|
| Home Assistant Core **2026.11.0 trở lên**, tài khoản quản trị | — | Không cài được tích hợp. |
| Một Lumio Panel hoặc [bộ giả lập Lumio Panel](simulator/README.md) trên cùng mạng nội bộ với Home Assistant | [Ghép nối panel](#ghép-nối-panel) | Không có thiết bị để ghép; dashboard Lumio báo chưa có panel. |
| Khu vực (Areas), thiết bị đã gán vào khu vực | **Cài đặt → Khu vực** | Thẻ phòng báo "Chưa có khu vực nào"; thiết bị chưa gán khu vực không hiện trên thẻ. |

**Không cần cài thêm card hay tiện ích bên thứ ba** (không cần button-card, Mushroom, card-mod, layout-card…). Card, strategy dashboard, theme và blueprint đều nằm sẵn trong Lumio Panel. Các thành phần `http`, `lovelace`, `media_source` là của Home Assistant và được nạp tự động.

### Tùy chọn: muốn tính năng nào thì cài phần đó

Thiếu các phần dưới đây Lumio Panel vẫn chạy; chỉ mất đúng tính năng ghi ở cột phải.

| Tính năng | Cần cài hoặc thiết lập thêm | Thiếu thì mất gì |
|---|---|---|
| Báo có bản mới, cập nhật một chạm, blueprint **tự cập nhật** | Cài Lumio Panel qua **Marketplace** (không phải tệp ZIP) | Không có thực thể `update.lumio_panel`: Home Assistant không báo bản mới, blueprint tự cập nhật không dùng được; phải cập nhật tay bằng ZIP. |
| Trợ lý giọng nói trên panel | Tích hợp **Google Generative AI** (Gemini) và khóa API Google AI Studio; Lumio tự tạo trợ lý và pipeline Assist. Nếu khóa đã có mục Gemini của bạn, Lumio chỉ dùng trợ lý sẵn ở đó và không sửa mục ấy | Panel báo giọng nói chưa thiết lập. Mọi phần khác vẫn chạy. |
| Giọng đọc nhanh (0,2–0,8 giây mỗi câu) | Tích hợp **Google Translate text-to-speech** | Tự chuyển sang giọng Gemini, chậm hơn (khoảng 3,5–4,6 giây mỗi câu). |
| Câu đánh thức | Bộ câu đánh thức, ví dụ ứng dụng **openWakeWord** qua tích hợp **Wyoming**; trên Home Assistant OS, phần hỏi sau khi ghép tự cài. Lumio chưa có câu gọi riêng nên nói "Okay Lumio" chưa có tác dụng: hãy chọn câu có sẵn của bộ đó, ví dụ "Okay Nabu". | Câu đánh thức tự tắt; vẫn bấm nút micro để nói. |
| Giọng đọc chạy trong nhà, không qua đám mây | Ứng dụng **Piper** qua **Wyoming** ([hướng dẫn](docs/voice-local.vi.md)); trên Home Assistant OS, phần hỏi sau khi ghép tự cài | Home Assistant hiện một cảnh báo; giọng nói vẫn chạy qua Google. |
| `lumio_panel.speak` trên panel không tự đọc được | Một bộ đọc (TTS) bất kỳ trong Home Assistant | Hành động báo lỗi `tts_unavailable`. |
| Thời tiết trên thẻ phòng và ô xem trước màn chờ | Một thực thể `weather.*` (ví dụ tích hợp Met.no có sẵn); Lumio lấy thực thể đầu tiên theo thứ tự chữ cái | Dòng thời tiết trống, nhiệt độ hiện "–"; ô xem trước dùng số mẫu. |
| Dòng chất lượng không khí (AQI) ở màn chờ | Một cảm biến có `device_class: aqi` | Dòng AQI bị ẩn. |
| Tóm tắt điện năng gửi tới panel | Một cảm biến điện năng (`device_class: energy`) chọn trong **Cấu hình** của panel, và **Recorder** đang bật | Không gửi tóm tắt điện năng; không báo lỗi. |
| Thẻ năng lượng trên panel (mặt trời, lưới, pin lưu trữ, nhà dùng) | Bảng **Năng lượng** đã khai cảm biến công suất, hoặc chọn cảm biến trong **Cấu hình** của panel; **Recorder** cho số kWh hôm nay | Thẻ báo chưa có dữ liệu. |
| Biểu đồ 24 giờ và điện 7 ngày trên thẻ phòng | **Recorder** / **History** (bật sẵn trong cấu hình mặc định) | Biểu đồ trống. |
| Ảnh riêng cho màn chờ | Ảnh đặt trong thư mục media cục bộ của Home Assistant (`/media`) | Không chọn được ảnh riêng; các nguồn media khác không dùng được. |
| Cập nhật ROM của panel qua mạng | Home Assistant truy cập được GitHub | Không thấy bản mới; giữ thông tin bản đã tải lần trước. |
| Tự tìm thấy panel khi ghép | mDNS/zeroconf thông giữa panel và Home Assistant | Phải nhập tay địa chỉ IP và cổng (mặc định 8766). |
| [Kết nối qua MQTT](#kết-nối-qua-mqtt-tùy-chọn) | Broker MQTT (ví dụ add-on **Mosquitto**) và tích hợp **MQTT** | Không mất gì: MQTT chỉ là đường phụ với 14 thực thể cơ bản, không có ghép nối, PIN, Wi-Fi hay OTA. |
| Dashboard **Lumio** | [Thêm một lần](#dashboard-lumio) | Không có dashboard Lumio; trang thiết bị và các thực thể của panel vẫn dùng được. |
| **Lumio** trong danh sách theme của Home Assistant | Dòng `themes:` trong `configuration.yaml` ([xem ở đây](#dashboard-lumio); mặc định đã có) | Dashboard Lumio vẫn có màu Lumio. |
| Blueprint báo động, cửa mở, vắng nhà, lời chào | Lần lượt: bảng báo động; cảm biến cửa; `zone.home` và người dùng có theo dõi vị trí; trợ lý giọng nói ở trên | Riêng blueprint đó không chạy được; các blueprint khác không ảnh hưởng. |

## Cài từ Marketplace

Khi có bản phát hành công khai, bấm nút My Home Assistant để mở Lumio Panel trong Marketplace. Nếu cần thêm kho thủ công, dùng [Add from link](#cài-trước-khi-vào-danh-mục). Để thử bản đóng gói cục bộ, xem [cách cài từ tệp ZIP](#cài-từ-tệp-zip).

[![Mở Lumio Panel trong Marketplace của Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Felix-Nguyen05&repository=lumio-ha&category=integration)

1. Bấm nút trên rồi chọn **Cài đặt** trên trang **Lumio Panel**. Bạn cũng có thể tìm **Lumio Panel** hoặc **lumio-ha** trong **Cài đặt → Marketplace**.
2. Nếu **Cài đặt → Sửa chữa (Repairs)** yêu cầu khởi động lại Home Assistant Core, hãy khởi động lại trước khi ghép nối.

## Ghép nối panel

[![Mở Thiết bị & dịch vụ trong Home Assistant để ghép Lumio Panel](https://my.home-assistant.io/badges/integrations.svg)](https://my.home-assistant.io/redirect/integrations/)

1. Panel mới hiện sẵn mã ở bước Home Assistant của trình thiết lập. Panel đang dùng thì chạm bánh răng ở cuối cột trái, chọn **Kết nối**, rồi chạm **Ghép nối với Home Assistant**. Nếu dùng bộ giả lập, xem mã 6 số trên cửa sổ dòng lệnh.

   ![Trang Kết nối trong Cài đặt của panel, số 1 là mục Kết nối, số 2 là Ghép nối với Home Assistant](custom_components/lumio_panel/frontend/help/pair-open-vi.webp)

2. Quét mã QR nếu panel hiển thị mã. Bạn cũng có thể bấm nút trên để mở **Cài đặt → Thiết bị & dịch vụ**, rồi chọn **Thêm** trên thẻ **Lumio Panel** vừa được phát hiện.
3. Nếu Home Assistant hỏi mã, nhập 6 chữ số đang hiển thị trên panel đó (số 1 trong ảnh) rồi xác nhận. Nếu Home Assistant hỏi địa chỉ, nhập địa chỉ và cổng ở số 2.

   ![Hộp ghép nối trên panel, số 1 là mã 6 số, số 2 là địa chỉ và cổng](custom_components/lumio_panel/frontend/help/pair-code-vi.webp)

4. Hộp thoại đó hỏi tiếp hai câu, phần còn lại Lumio tự làm:
   - **Phòng** đặt panel, và có đưa cả thiết bị chưa có phòng lên màn chính hay không.
   - **Trợ lý giọng nói.** Dán khóa Google AI Studio miễn phí, hoặc chọn **Để sau**: mọi phần khác vẫn chạy. Chọn panel có trả lời khi gọi "Okay Nabu" hay không. Bật thì micro của panel luôn mở khi màn hình sáng, nên mục này tắt cho tới khi bạn bật. Trên Home Assistant OS, Lumio tự cài openWakeWord và Piper từ kho ứng dụng chính thức rồi nối vào.
5. Trang cuối cho biết phần nào đã chạy, phần nào còn thiếu, có nút để trợ lý nói thử một câu trên panel và liên kết thêm trang Lumio vào thanh bên.

Lỡ đóng hộp thoại sớm thì bấm **Cấu hình** ở mục của panel, chọn **Cài nhanh và kiểm tra**.

Lumio Link v1 chọn chế độ kết nối theo thông tin zeroconf do panel quảng bá. Luồng ghép bằng mã 6 số dùng WebSocket mã hóa (`tls=1`, WSS) và Home Assistant ghim chứng chỉ của panel. Chế độ dự phòng trong LAN (`tls=0`, WS có ký) cần khóa đã cấp trước cho panel. Chữ ký WS xác thực thông điệp. Thiết bị theo dõi lưu lượng LAN vẫn có thể đọc các thông điệp WS thông thường.

## Kết nối qua MQTT (tùy chọn)

MQTT mặc định tắt. Trên panel hỗ trợ MQTT, bạn có thể bật tính năng này để đọc cảm biến và điều khiển panel qua broker sẵn có. Home Assistant tự phát hiện panel qua tích hợp **MQTT** có sẵn.

1. Kết nối tích hợp **MQTT** của Home Assistant với broker và bật tự phát hiện.
2. Trên panel, mở **Cài đặt → Kết nối → MQTT** sau khi nhập PIN rồi bật MQTT. Nhập host, cổng và thông tin đăng nhập broker. Bật TLS nếu broker dùng TLS (thường là cổng **8883**). Với chứng chỉ tự ký, nhập fingerprint SHA-256 của chứng chỉ.
3. Đặt prefix discovery giống cấu hình MQTT trong Home Assistant (mặc định `homeassistant`). Chọn **Kiểm tra kết nối**, rồi tìm panel trong **Cài đặt → Thiết bị & dịch vụ → MQTT**.

| | Lumio Link | MQTT |
| --- | --- | --- |
| Thiết lập | Cài **Lumio Panel** và ghép trực tiếp với panel. | Kết nối tích hợp **MQTT** có sẵn và panel với cùng một broker. |
| Sử dụng hằng ngày | Điều khiển panel, đọc cảm biến, gửi thông báo và dùng dashboard Lumio. | Tự phát hiện 14 thực thể cảm biến, điều khiển và thông báo. Client như Node-RED cũng có thể dùng các topic. |
| Ghép nối, quản trị và OTA | Dùng kết nối đã ghép để thiết lập, quản lý Wi-Fi, PIN, kiosk, quyền mở Cài đặt và cập nhật firmware. | Giới hạn ở các cảm biến và lệnh điều khiển hằng ngày đã công bố. |

Lumio Link vẫn là kết nối chính. Một panel có thể dùng cả hai kết nối. [Topic, payload và lệnh MQTT mẫu](docs/mqtt.md) · [In payload MQTT ngoại tuyến](simulator/README.md#in-payload-mqtt-ngoại-tuyến)

## Cài trước khi vào danh mục

Cách này dùng được sau khi kho mã và một bản phát hành đã được công khai.

1. Mở **Cài đặt → Marketplace → Add from link** rồi nhập địa chỉ đầy đủ `https://github.com/Felix-Nguyen05/lumio-ha`. Xác nhận cảnh báo của Marketplace nếu có và chọn loại kho **Integration** nếu được hỏi.
2. Nếu Marketplace yêu cầu kết nối GitHub, làm theo hướng dẫn nhập mã thiết bị trên màn hình để cấp quyền thêm kho.
3. Chọn **Cài đặt** trên trang Lumio Panel, khởi động lại Core nếu **Cài đặt → Sửa chữa (Repairs)** yêu cầu, rồi [ghép nối panel](#ghép-nối-panel).

Từ Home Assistant 2026.11, Marketplace thay cho HACS. **Add from link** chính là bước **Custom repositories** của HACS trước đây, dùng cùng kho mã và tệp ZIP phát hành.

## Cài từ tệp ZIP

1. Dùng tệp `lumio_panel.zip` đã tạo cục bộ hoặc tải từ một [bản phát hành đã công bố](https://github.com/Felix-Nguyen05/lumio-ha/releases).
2. Giải nén nội dung vào `/config/custom_components/lumio_panel/`. Kiểm tra `manifest.json` nằm ngay trong thư mục đó.
3. Khởi động lại Home Assistant, sau đó [ghép nối panel](#ghép-nối-panel).

Để tạo gói cục bộ, chạy các lệnh sau trong thư mục chứa `hacs.json`. Kết quả là tệp `lumio_panel.zip`.

```text
python -I scripts/check_version.py v0.8.0
python -I scripts/package_release.py
```

Tệp ZIP phát hành có kèm các blueprint tự động hóa của Lumio. Khi Home Assistant khởi động, Lumio chép những blueprint còn thiếu vào `/config/blueprints/automation/lumio_panel/`. Blueprint đã có, kể cả bản bạn đã sửa, được giữ nguyên.

## Dashboard Lumio

Lumio không tự tạo và không sửa dashboard. Bấm **Thêm trang Lumio vào thanh bên** ở trang cuối sau khi ghép, hoặc trong thông báo về việc này: có một dashboard tên Lumio được thêm, hoặc mở dashboard Lumio bạn đã có. Muốn tự thêm bằng tay:

1. Mở [trang Dashboard](https://my.home-assistant.io/redirect/lovelace_dashboards/) (**Cài đặt → Dashboard**) rồi chọn **Thêm bảng điều khiển** (Add dashboard).
2. Ở nhóm **Bảng điều khiển cộng đồng** (Community dashboards), chọn **Lumio**. Chưa thấy thì tải lại trang.
3. Đặt tên rồi lưu. Dashboard hiện ở thanh bên.

Nếu danh sách không có mục đó: chọn **Bảng điều khiển mới từ đầu** (New dashboard from scratch), mở dashboard vừa tạo, vào **Chỉnh sửa → ⋮ → Trình soạn thảo cấu hình thô** (Raw configuration editor) và thay toàn bộ bằng:

```yaml
strategy:
  type: custom:lumio
```

Dashboard có các trang:

- **Nhà**: việc cần để ý, ngữ cảnh, các phòng và những gì đang bật.
- **Phòng**: điều khiển thiết bị của từng phòng.
- **Màn Lumio**: mọi panel ở một chỗ. Xem màn nào cần cập nhật hay mất kết nối, chỉnh, đổi theme, bộ tiếng và nhắn lên mọi màn một lần, chép cài đặt của một màn sang các màn khác, mở cài đặt của từng màn.
- **Thiết bị**: chọn thẻ nào hiện trên panel. Chỉ quản trị viên thấy trang này.

**Thiết bị nào tự lên màn chính.** Mặc định chỉ thiết bị đã gán phòng trong Home Assistant tự lên màn chính của panel và trang Nhà; báo khói, gas, rò nước và báo động luôn hiện. Muốn mọi thiết bị tự lên thì bật **Cho phép tất cả** ở trang Màn Lumio. Màn chính bạn đã tự xếp thẻ thì giữ nguyên.

**Theme Lumio.** Lumio ghi đúng một tệp của riêng mình là `/config/themes/lumio_panel.yaml`, cập nhật tệp theo bản mới và xóa khi bạn gỡ panel cuối cùng. Lumio không sửa các tệp theme khác của bạn, và không ghi gì nếu bạn đã có theme tên `Lumio`. Home Assistant chỉ đọc thư mục đó khi `configuration.yaml` có các dòng dưới đây; cấu hình mặc định đã có sẵn. Khi thiếu, dashboard Lumio dùng đúng bộ màu ấy có sẵn trong các thẻ. Hãy thêm rồi khởi động lại nếu bạn muốn thấy **Lumio** trong danh sách theme của Home Assistant, hoặc đã tự chỉnh dashboard Lumio (Take control). Nếu bạn dùng `!include_dir_named`, Home Assistant không đọc được loại tệp này nên Lumio không để tệp lại. Nếu sau này bạn mới đổi dòng đó sang `!include_dir_named`, hãy xóa `themes/lumio_panel.yaml` trước; nếu không, Home Assistant từ chối khởi động lại.

```yaml
frontend:
  themes: !include_dir_merge_named themes
```

**Nâng cấp từ 0.5.16 trở về trước.** Dashboard mà bản cũ đã tạo ở `/lumio` cùng mục **Lumio** trên thanh bên được giữ nguyên và vẫn chạy. Tùy chọn **Dashboard Lumio** không còn: sửa hoặc xóa dashboard đó trong **Cài đặt → Dashboard**; muốn ẩn mục ở thanh bên thì chỉnh thanh bên của Home Assistant. Xóa xong, khởi động lại Home Assistant thì mục ở thanh bên cũng mất.

## Thực thể

| Thực thể | Chức năng |
| --- | --- |
| Đèn | Bật, tắt và chỉnh độ sáng đèn nền. |
| Cảm biến | Trạng thái màn hình và lần khởi động gần nhất. Cảm biến chẩn đoán tín hiệu Wi-Fi mặc định bị tắt. |
| Cảm biến nhị phân | Phát hiện chuyển động trên panel. |
| Nút | Đánh thức màn hình, khởi động lại ứng dụng và khởi động lại panel. |
| Thông báo | Gửi nội dung và tiêu đề tùy chọn tới panel. |
| Cập nhật | Thực thể cập nhật cho ứng dụng Lumio và ROM. Thực thể Lumio Core chỉ hiện bản đang cài: Core được cập nhật cùng ROM. |
| Danh sách chọn | Chủ đề panel, bố cục và chủ đề màn chờ. Panel có màn chờ tùy biến có thêm kiểu và nền màn chờ. |
| Công tắc và giá trị số | Màn chờ, hiệu ứng âm thanh, thời gian chờ, âm lượng và thời gian đổi ảnh màn chờ. |
| Camera | Ảnh chụp từ camera panel, kèm công tắc camera, chọn chế độ và số khung hình/giây. |
| Trình phát media | Loa panel để đọc TTS và phát âm thanh. |
| Sự kiện | Chạm trên panel: chạm thẻ, bật cảnh, giữ để mở khóa hoặc đổi trang (panel có báo chạm). |
| Chẩn đoán | Mạng Wi-Fi, hiển thị Cài đặt, trạng thái PIN và khóa kiosk. |

Các mục cài đặt và chẩn đoán phụ thuộc vào khả năng của firmware trên panel. Tên hiển thị theo ngôn ngữ trong Home Assistant. Các thực thể báo không khả dụng khi panel mất kết nối và hoạt động lại khi panel kết nối trở lại.

## Màn chờ

Với panel hỗ trợ, mục **Màn chờ** trong card panel sửa màn chờ: 5 mẫu có xem trước, nền cảnh động chọn trong lưới ảnh xem trước, 5 kiểu đồng hồ trên panel hỗ trợ, màu hoặc ảnh (tải lên hoặc chọn trong Media, tối đa 24 ảnh), khối hiện và vị trí, kiểu ban ngày và ban đêm. Chi tiết: [tham chiếu](docs/reference.vi.md#màn-chờ).

## Màu chủ đề

Panel có app Lumio hỗ trợ sẽ có thêm **Chủ đề · Màu nhấn** (16 màu), **Sắc độ** và **Đậm nhạt** (−100 đến 100). Chọn màu mới thì hai giá trị số về 0. Panel giữ màu dễ đọc nên giá trị số có thể dừng gần mức bạn đặt. Card phòng Lumio theo màu của panel; panel cũ giữ màu hổ phách.

## Trang của từng màn

Bấm **Truy cập** ở trang thiết bị, hoặc chọn màn trong dashboard **Lumio**, để mở trang riêng của màn đó: hình của màn đổi theo ngay, sáu nhóm cùng tên với Cài đặt trên máy, chọn kiểu màn chính, chủ đề, hình nền và màn chờ bằng hình. Ô tìm nhận cả chữ không dấu. Người không phải quản trị viên chỉ thấy phần họ đổi được.

## Hành động trên panel

Dùng dashboard **Lumio** hoặc hành động Home Assistant để đọc tin nhắn thành tiếng (`lumio_panel.speak`), ẩn hoặc hiện Cài đặt trên panel (`lumio_panel.set_settings_visible`), khóa hoặc mở tạm chế độ kiosk (`lumio_panel.set_kiosk`), hoặc yêu cầu đặt PIN mới ở lần mở Cài đặt kế tiếp (`lumio_panel.reset_pin`). Chỉ quản trị viên được đổi hiển thị Cài đặt, chế độ kiosk và PIN.

Để đặt PIN hoặc đổi Wi-Fi, quản trị viên mở **Cấu hình** của panel và chọn biểu mẫu tương ứng. Cần có người tại panel xác nhận đổi Wi-Fi trong vòng 30 giây. Nếu panel không nối lại được Lumio Link trong 90 giây sau khi đổi, panel sẽ quay về mạng cũ.

## Cập nhật

- **Tích hợp Home Assistant** — Cài qua Marketplace thì Lumio Panel có thực thể cập nhật (thường là `update.lumio_panel`): có bản phát hành mới thì Home Assistant báo ở **Cài đặt → Cập nhật (Updates)** và hiện huy hiệu ở thanh bên. Cài bản mới ở đó rồi khởi động lại Home Assistant khi được nhắc. Muốn tự cài bản mới, tạo tự động hóa từ blueprint **Lumio · Tự cập nhật tiện ích** (`auto_update.yaml`): chọn thực thể cập nhật, giờ chạy (mặc định 03:00), có khởi động lại Home Assistant và có gửi thông báo hay không. Blueprint không tự bật, chỉ chạy khi bạn tạo tự động hóa; cài lỗi thì báo kèm lý do ngắn, không khởi động lại. Không chạy khi Home Assistant đang tạo, nhận hoặc khôi phục sao lưu (cảm biến **Backup Manager state** của tích hợp Backup, đổi tên vẫn nhận ra; không có tích hợp Backup, vốn được Home Assistant cài sẵn, thì bước kiểm này không chặn được) hoặc đang cài bản cập nhật khác. Cài bằng tệp ZIP thì không có thực thể cập nhật nên không được báo và không tự cập nhật: thay các tệp tích hợp bằng nội dung ZIP phát hành mới rồi khởi động lại Home Assistant, hoặc chuyển sang cài qua Marketplace.
- **Cập nhật panel Lumio** — Từ ROM 1.0.0, panel nhận ROM mới qua mạng, cả V1s và P1 (4G), dữ liệu trên máy giữ nguyên. Khi có bản mới, thực thể cập nhật **ROM** của panel báo ở **Cài đặt → Cập nhật**; cài từ đó, hoặc cập nhật ngay trên panel ở trang Cập nhật. Đời máy nào đã thử trên máy thật: xem [lộ trình](docs/roadmap.vi.md). Panel tự khởi động lại trong lúc cài, đừng rút nguồn. Ứng dụng Lumio và Lumio Core đi cùng ROM; cập nhật riêng ứng dụng qua mạng ở kênh Ổn định chưa mở. Panel kiểm tra chữ ký manifest, SHA-256 của gói và chứng chỉ ký trước khi cài. Home Assistant tìm bản mới khi khởi động và mỗi 6 giờ, chỉ tải ROM (khoảng 300 đến 700 MB) khi có panel cần, không đưa vào bản sao lưu, và báo ở mục Sửa chữa khi ổ đĩa không đủ chỗ. Panel còn ROM cũ hơn 1.0.0 thì nạp bằng cáp với LumioFlasher.

Trong mục **Cấu hình** của Lumio Panel, kênh **stable** dành cho sử dụng hằng ngày. Kênh **beta** dành cho máy thử. Panel có hỗ trợ sẽ theo lựa chọn này, khi đó không đổi kênh trên panel được nữa. Khi để trống ô **Token GitHub**, tích hợp dùng [kho firmware công khai](https://github.com/Felix-Nguyen05/lumio-releases). Nếu có quyền truy cập kho firmware riêng, nhập token GitHub fine-grained chỉ cho kho `Felix-Nguyen05/lumio-panel` với quyền kho duy nhất là **Contents: Read**. Để trống ô này rồi lưu để quay lại kho công khai.

## Lộ trình

Phiên bản hiện tại: **0.8.0** · [ghi chú phát hành](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [lộ trình đầy đủ](docs/roadmap.vi.md)

| 🔨 Đang làm | ⏭️ Kế tiếp | 💡 Sau này |
|---|---|---|
| Vào danh mục mặc định của Marketplace (HACS) | Ô xem trước dùng cảm biến của chính panel | Popup chuông cửa và cổng |
| Báo khói, gas, rò nước lặp lại tới khi có người bấm Đã biết | Hẹn giờ bằng giọng nói | Nền theo thời điểm trong ngày |
| | | Quản lý album, ghép nối bằng QR |

Mỗi bản sửa được phát hành thành một phiên bản riêng ngay khi qua kiểm thử. Các bản vừa phát hành, dòng thời gian và cách chúng tôi phát hành có ở trang [lộ trình](docs/roadmap.vi.md).

## Dùng thử bộ giả lập trên PC

Từ thư mục gốc của kho `lumio-ha`, chuẩn bị môi trường ảo Python 3.14 nếu bạn chưa có môi trường chứa các gói của bộ giả lập. [Tùy chọn bộ giả lập](simulator/README.md)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r simulator/requirements.txt
```

Khởi chạy bộ giả lập trong PowerShell tương tác.

```powershell
.\.venv\Scripts\python.exe simulator/lumio_sim.py
```

Trong hồ sơ mạng riêng tư của tường lửa Windows, cho phép kết nối TCP vào cổng **8766** của bộ giả lập và lưu lượng mDNS qua UDP **5353**. Mở panel vừa được phát hiện trong Home Assistant và nhập mã 6 số trên cửa sổ dòng lệnh. Nhấn Ctrl+C để dừng bộ giả lập.

## Gỡ Lumio Panel

1. Giữ panel trực tuyến. Trong **Cài đặt → Thiết bị & dịch vụ → Lumio Panel**, mở menu của mục cấu hình panel, chọn **Xóa** rồi xác nhận. Nếu panel ngoại tuyến lúc xóa, hãy xóa ghép nối cũ trên panel trước khi ghép lại.
2. Để gỡ phần mềm, xóa các mục Lumio Panel còn lại rồi gỡ **Lumio Panel** trong **Cài đặt → Marketplace**. Nếu cài bằng ZIP, xóa thư mục `/config/custom_components/lumio_panel/`. Khởi động lại Home Assistant Core sau khi gỡ thủ công hoặc khi Marketplace yêu cầu.
3. Xóa dashboard Lumio trong **Cài đặt → Dashboard**, kể cả dashboard do bản cũ tạo. Lumio không tự xóa; khi không còn tích hợp, dashboard đó chỉ hiện lỗi.

## Khắc phục sự cố

- **Không thấy panel.** Kiểm tra Home Assistant và panel có thể kết nối với nhau và mạng cho phép multicast mDNS. Nếu dùng bộ giả lập, kiểm tra tường lửa. Nếu panel dùng WSS vẫn chưa xuất hiện, mở [cấu hình thủ công trong Home Assistant](https://my.home-assistant.io/redirect/config_flow_start/?domain=lumio_panel) hoặc **Cài đặt → Thiết bị & dịch vụ → Thêm tích hợp → Lumio Panel**. Nhập địa chỉ panel và cổng (mặc định **8766**), sau đó nhập mã ghép nối.
- **Mã không được chấp nhận.** Mở lại **Cài đặt › Kết nối › Ghép nối với Home Assistant** trên panel để lấy mã mới. Nếu Home Assistant yêu cầu xác thực lại, hãy kiểm tra đúng panel trước khi ghép lại.
- **Cập nhật panel thất bại.** Kiểm tra panel đang trực tuyến, có thể kết nối tới Home Assistant và có bản phát hành trên kênh firmware đã chọn. Nếu dùng kho riêng, kiểm tra quyền truy cập kho và quyền của token trên GitHub.

## Quyền riêng tư và phản hồi

Panel có app Lumio hỗ trợ sẽ hỏi lúc thiết lập có chia sẻ dữ liệu phân tích ẩn danh không; không thu gì cho tới khi bạn đồng ý trên panel. Mỗi panel có hai công tắc trên Home Assistant để tắt từng lựa chọn: *Gửi số liệu sử dụng định kỳ* và, với panel mới, *Gửi báo cáo lỗi từng lần*. Khi panel dừng đột ngột, cập nhật lỗi hoặc mất kết nối 30 phút, một mục Sửa chữa (Repairs) mời bạn gửi báo cáo sự cố; bảng điều khiển Lumio có tab Phản hồi và các action `send_feedback`, `delete_analytics_data`. Integration không giữ bí mật nào: báo cáo đi tới relay của tác giả, relay ghi vào kho riêng. Đọc [chính sách quyền riêng tư](docs/PRIVACY.vi.md).

## Bảo mật và giấy phép

Báo lỗ hổng riêng qua nút **Report a vulnerability** trong thẻ Security của kho. Nếu không thấy nút, hãy xin kênh liên hệ riêng từ người bảo trì và giữ chi tiết lỗ hổng cũng như thông tin xác thực ngoài các issue công khai. [GitHub Security](https://github.com/Felix-Nguyen05/lumio-ha/security) · [Người bảo trì](https://github.com/Felix-Nguyen05)

Phát hành theo giấy phép [Apache-2.0](LICENSE). Xem [NOTICE](NOTICE).

## Tác giả

Lumio Panel do **Felix Nguyễn (Nguyễn Tiến Thành)** tạo ra và duy trì · [felixnguyen.tech](https://felixnguyen.tech/gioi-thieu/) · [@Felix-Nguyen05](https://github.com/Felix-Nguyen05). © 2026 Felix Nguyễn.

Bản sao và bản fork phải giữ tệp [LICENSE](LICENSE), [NOTICE](NOTICE) và dòng ghi công này (Apache-2.0, mục 4). App panel, Lumio Core và ROM Lumio là phần mềm độc quyền, không thuộc giấy phép này. Home Assistant hiện tác giả ở trang thiết bị (nhà sản xuất và liên kết **Truy cập**), ở **Cài đặt › Hệ thống › Sửa chữa › Thông tin hệ thống** và trong chẩn đoán.
