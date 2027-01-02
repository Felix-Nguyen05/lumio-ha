# Lumio Panel cho Home Assistant

[English](README.md) · [Nhật ký thay đổi](CHANGELOG.vi.md) · [Tham chiếu: thiết bị, chức năng, thông số, ví dụ, giới hạn, khắc phục sự cố](docs/reference.vi.md)

Lumio Panel đưa màn điều khiển gắn tường Lumio vào Home Assistant qua mạng nội bộ. Bạn xếp thiết bị lên màn, đổi giao diện, nói với trợ lý, sao lưu và cập nhật mọi màn ngay trong Home Assistant, không cần cài thêm thẻ của bên thứ ba.

| Trang Nhà: việc cần để ý, thứ hay dùng, các phòng | Trang riêng của từng màn: chọn giao diện bằng hình |
| --- | --- |
| ![Trang Nhà trong dashboard Lumio](docs/img/home-vi.webp) | ![Trang của một màn, có hình của màn, sáu nhóm cài đặt và phần chọn chủ đề](docs/img/screen-vi.webp) |

Ảnh chụp với nhà mẫu.

**Đọc nhanh:** [Tính năng](#tính-năng) · [Có gì mới](#có-gì-mới) · [Yêu cầu](#yêu-cầu) · [Cài đặt](#cài-từ-marketplace) · [Ghép nối](#ghép-nối-panel) · [Dashboard](#dashboard-lumio) · [Sao lưu, đổi máy](#sao-lưu-đổi-máy-đổi-home-assistant) · [Trợ lý](#trợ-lý-giọng-nói) · [Cập nhật](#cập-nhật) · [Trợ lý AI chăm nhà](#trợ-lý-ai-chăm-nhà) · [Khắc phục sự cố](#khắc-phục-sự-cố)

## Tính năng

Cột cuối là bản ứng dụng Lumio Panel thấp nhất trên màn; dấu – là không đòi bản riêng. Số bản đang chạy hiện ở trang **Màn Lumio**, dòng **Ứng dụng**; bản mới nhất có ở [trang phát hành](https://github.com/Felix-Nguyen05/lumio-releases/releases). Dòng ghi bản chưa có ở đó thì đợi bản đó ra.

**Điều khiển nhà trong Home Assistant**

| Tính năng | Dùng để làm gì | Ứng dụng |
| --- | --- | --- |
| [Trang Nhà](#dashboard-lumio) | Thấy ngay khói, gas, rò nước, cửa đang mở, khóa chưa khóa, pin yếu, thiết bị mất kết nối; tắt đèn cả phòng hay cả nhà, lỡ tay thì bấm **Bật lại**. | – |
| Hay dùng | Những thứ cả nhà bấm nhiều nhất tự hiện đầu trang Nhà, theo buổi trong ngày. | – |
| [Báo khói, gas, rò nước](#báo-khói-gas-rò-nước) | Mọi màn kêu, điện thoại nhận tin lặp lại, tới khi có người bấm **Đã biết**. | 1.2.1 |
| [Gọi giúp](#gọi-giúp) | Người già, trẻ nhỏ giữ một nút đỏ trên màn 2 giây; màn khác kêu, điện thoại nhận tin, và người gọi thấy ai đã nhận. | 1.2.2 |
| [Biến tần điện mặt trời](#biến-tần-điện-mặt-trời) (thử nghiệm) | Màn Lumio đọc thẳng một hay nhiều biến tần Luxpower; Home Assistant có đủ số về điện mặt trời, lưới, pin lưu trữ. | 1.2.1 |
| Trang Phòng | Đèn, rèm, điều hòa, quạt, khóa, cổng, cảm biến của từng phòng. Cổng và cửa phải giữ nút một giây mới mở. | – |
| [Thiết bị Tuya trong mạng nhà](#thiết-bị-tuya-trong-mạng-nhà-thử-nghiệm) (thử nghiệm) | Đèn, công tắc, rèm, điều hòa, cảm biến Tuya nhận lệnh thẳng trong nhà, không qua máy chủ Tuya. | – |

**Quản lý các màn**

| Tính năng | Dùng để làm gì | Ứng dụng |
| --- | --- | --- |
| [Trang Màn Lumio](#quản-lý-nhiều-màn) | Mọi màn ở một chỗ: màn nào mất kết nối, quá nóng, có bản mới; chỉnh độ sáng, âm lượng, chủ đề cho tất cả một lần. | – |
| [Trang riêng của từng màn](#trang-của-từng-màn) | Mọi cài đặt của màn, cùng tên với Cài đặt trên máy, chọn bằng hình, có ô tìm. | – |
| [Chép cài đặt](#quản-lý-nhiều-màn) | Chép bố cục, màu, màn chờ, hình nền của một màn sang màn khác, hoàn tác được trong 7 ngày. | – |
| [Sao lưu, đổi máy](#sao-lưu-đổi-máy-đổi-home-assistant) | Home Assistant tự giữ bản lưu của từng màn. Máy hỏng hay đổi Home Assistant thì lấy lại được cài đặt và cách xếp thẻ. | 1.1.0 |
| [Chế độ bảo trì](#chế-độ-bảo-trì) | Khóa màn trong lúc sửa chữa để không ai bấm nhầm. | 1.2.0 |
| [Cập nhật từ Home Assistant](#cập-nhật) | Cập nhật ROM của màn và tiện ích này, có đường dẫn xem bản mới có gì. | – |
| Cập nhật tiện ích từ màn | Cập nhật tiện ích và khởi động lại Home Assistant ngay trên màn, có hỏi mã PIN. | 1.2.1 |
| [Tự kiểm tra máy](#kiểm-tra-máy-và-chụp-màn-hình) | Thử cảm ứng, loa, micro, camera, mạng, nguồn điện trong chưa đầy một phút, biết ngay phần nào cần xem lại. | 1.2.1 |
| [Chụp màn hình của panel](#kiểm-tra-máy-và-chụp-màn-hình) | Lấy ảnh màn để gửi kèm khi báo lỗi. Chỗ nhập PIN và mật khẩu bị che. | 1.2.1 |
| Nhiệt độ của máy | Cảm biến cho chip xử lý, khoang máy, bo mạch, chip nguồn và chip Wi-Fi. | – |
| [Khởi động lại cả màn](#khởi-động-lại-cả-màn) | Khởi động lại màn từ xa, bằng một nút hay trong tự động hóa. Lệnh gửi lặp không làm màn khởi động lại mãi. | 1.2.2 |
| [Trò chuyện trực tiếp](#trò-chuyện-trực-tiếp) | Nói qua lại liên tục với Gemini Live, trả lời gần như ngay, chọn một trong 30 giọng. Tắt sẵn, tính tiền vào khóa Google của bạn. | 1.2.2 |
| [Độ sáng camera](#độ-sáng-camera) | Phòng tối thì camera của màn tự lấy thêm sáng để nhận ra người tới gần; cũng chỉnh tay được. | 1.2.2 |
| [Pin của máy](#pin-của-máy) | Màn còn gắn pin: phần trăm pin, đang sạc hay không. Tắt sẵn, chỉ bật được ngay trên màn. | 1.2.2 |
| Nhắc khi Home Assistant cũ | Home Assistant cũ hơn 2026.12.2 còn lỗ hổng bảo mật nghiêm trọng: mục **Sửa chữa** nhắc và chỉ chỗ cập nhật. Màn có ứng dụng 1.2.1 cũng nhắc, mỗi tuần một lần. | – |
| Trang Hướng dẫn | Mười hai việc hay hỏi, mỗi việc có ảnh và nút mở đúng chỗ. Bấm dấu hỏi trên cùng dashboard Lumio. | – |

**Giao diện trên màn**

| Tính năng | Dùng để làm gì | Ứng dụng |
| --- | --- | --- |
| [Xếp thẻ](#xếp-thẻ-lên-màn) | Chọn thiết bị nào lên màn, ở trang nào, cỡ nào, xem trước ngay bên cạnh. | – |
| [Chỉnh từng thẻ](#chỉnh-từng-thẻ-theo-ý-bạn) | Chọn hàng nút, phần hiện, hình, tên và màu cho từng thẻ, trong Home Assistant hoặc ngay trên màn. | 1.2.2 |
| [Thẻ điện mặt trời tự sắp](#thẻ-điện-mặt-trời-tự-sắp) | Chọn số nào hiện, số nào to nhất, ngôi nhà trông ra sao; kéo thả trong Home Assistant hoặc ngay trên màn. | 1.2.1 |
| Thẻ của Lumio | Cả nhà, mặt đồng hồ, lịch âm, đếm ngược tới Tết và các ngày lễ. | 1.2.0 |
| Thêm loại thẻ | Máy cắt cỏ, còi, nút bấm, ô số, hẹn giờ, người trong nhà, lịch, việc cần làm, chuông cửa, mọi loại cảm biến. | 1.2.1 |
| Chạm để mở toàn màn hình | Chọn nhóm thẻ hay từng thẻ không mở trang lớn khi chạm nhầm. | 1.2.1 |
| [Kho giao diện](#kho-giao-diện) | Tải chủ đề và bộ tiếng; từ bản 1.2.0 có thêm bộ thẻ, bộ cho dịp lễ và cảnh màn chờ. | 1.0.0 |
| [Màn chờ](#màn-chờ), hình nền, [màu](#màu-chủ-đề) | Năm mẫu màn chờ, ảnh của bạn, 16 màu nhấn. | – |

**Trợ lý và liên lạc trong nhà**

| Tính năng | Dùng để làm gì | Ứng dụng |
| --- | --- | --- |
| [Trợ lý giọng nói](#trợ-lý-giọng-nói) | Hỏi và ra lệnh bằng tiếng Việt hoặc tiếng Anh; Lumio tự cài khi bạn dán khóa Google miễn phí. | – |
| [Hẹn giờ](#hẹn-giờ) | Nói "hẹn giờ 10 phút", màn đếm ngược và kêu khi hết giờ, kể cả khi mất kết nối Home Assistant. | 1.2.1 |
| [Thông báo cho cả nhà](#thông-báo-cho-cả-nhà) | Nói "thông báo cả nhà xuống ăn cơm", các màn kia hiện chữ lớn và đọc to. | 1.2.0 |
| Chọn giọng đọc | Một danh sách mọi giọng đang có, nghe thử rồi mới chọn. | – |
| Câu gọi | Gọi "Okay Nabu" hoặc câu có sẵn khác thay cho bấm nút; có bộ nghe Alkove thì gõ được câu riêng. Tắt cho tới khi bạn bật. | – |
| [Nhắn chữ](#nhắn-chữ-và-gọi-phòng) | Chữ hiện lớn giữa màn khác tới khi có người chạm **Đã xem**. | 1.2.0 |
| [Gọi phòng](#nhắn-chữ-và-gọi-phòng) | Nói chuyện giữa hai màn, tiếng không ra khỏi nhà. | 1.2.1 |
| Đọc thông báo | Hành động `lumio_panel.speak` đọc một câu trên màn. | – |

**Tự động hóa.** Có sẵn chín blueprint (báo động, cửa mở, vắng nhà, chào buổi sáng, giờ đêm, đánh thức màn khi có người, màn chờ theo ngữ cảnh, kết thúc trò chuyện, tự cập nhật tiện ích) và các hành động liệt kê ở [trang tham chiếu](docs/reference.vi.md#hành-động).

## Có gì mới

### 0.10.0

- **Nút Gọi giúp trên màn:** giữ 2 giây thì các màn khác kêu, điện thoại nhận tin lặp lại tới khi có người bấm Đã biết (ứng dụng 1.2.2). [Cách bật](#gọi-giúp)
- **Chỉnh từng thẻ theo ý bạn,** không chỉ thẻ Điện mặt trời: hàng nút nào hiện, thứ tự, hình, tên, màu (ứng dụng 1.2.2). [Cách làm](#chỉnh-từng-thẻ-theo-ý-bạn)
- **Mức pin và trạng thái sạc** của màn còn gắn pin, dùng được trong tự động hóa (ứng dụng 1.2.2). [Cách bật](#pin-của-máy)
- **Khởi động lại cả màn từ Home Assistant** nay chạy được (ứng dụng 1.2.2). [Cách dùng](#khởi-động-lại-cả-màn)
- **Trò chuyện trực tiếp với Gemini Live:** nói qua lại liên tục, chọn giọng, bật tắt bằng một công tắc ở màn hoặc ở Home Assistant; tắt sẵn (ứng dụng 1.2.2). [Cách bật](#trò-chuyện-trực-tiếp)
- **Chạm thẻ ổ cắm, công tắc là bật tắt ngay,** không mở trang lớn nữa; muốn mở to như trước thì bật lại (ứng dụng 1.2.2).

### 0.9.0

- **Báo khói, gas, khí CO, rò nước tới khi có người bấm Đã biết,** trên mọi màn và điện thoại (ứng dụng 1.2.1). [Cách dùng](#báo-khói-gas-rò-nước)
- **Hẹn giờ bằng giọng nói** (ứng dụng 1.2.1, Home Assistant 2026.12). [Cách nói](#hẹn-giờ)
- **Thông báo cho cả nhà:** nói ở một màn, các màn kia hiện chữ lớn và đọc to. [Cách nói](#thông-báo-cho-cả-nhà)
- **Thực thể Trợ lý cho mỗi màn** để tự động hóa biết lúc nào có người đang nói với màn.
- **Đủ số của một hay nhiều biến tần điện mặt trời Luxpower,** do màn đọc thẳng (thử nghiệm, ứng dụng 1.2.1). [Cách nối](#biến-tần-điện-mặt-trời)
- **Thẻ Điện mặt trời tự sắp:** kéo thả phần trăm pin, điện áp, dòng xả và các số khác theo ý bạn (ứng dụng 1.2.1). [Cách sắp](#thẻ-điện-mặt-trời-tự-sắp)
- **Tùy chỉnh thẻ Điện mặt trời ngay trong Home Assistant:** kéo thả trên máy tính hoặc điện thoại, thấy luôn thẻ sẽ hiện trên màn ra sao (ứng dụng 1.2.1). [Cách làm](#thẻ-điện-mặt-trời-tự-sắp)
- **Ngôi nhà của riêng bạn trên thẻ Điện mặt trời:** chọn một trong tám kiểu, rồi tấm pin, tủ pin, xe, ngày đêm, màu tường, màu mái và kiểu đường điện chạy (ứng dụng 1.2.1). [Cách đổi](#thẻ-điện-mặt-trời-tự-sắp)
- **Thiết bị Tuya chạy ngay trong mạng nhà** (thử nghiệm). [Cách thêm](#thiết-bị-tuya-trong-mạng-nhà-thử-nghiệm)
- **Tự kiểm tra máy** trong chưa đầy một phút, kết quả hiện ở trang của màn (ứng dụng 1.2.1). [Cách chạy](#kiểm-tra-máy-và-chụp-màn-hình)
- **Chụp màn hình của panel** để gửi kèm khi báo lỗi; chỗ nhập PIN và mật khẩu bị che (ứng dụng 1.2.1). [Cách chụp](#kiểm-tra-máy-và-chụp-màn-hình)
- **Gửi số đếm cách dùng cho Lumio, chỉ khi bạn đồng ý.** Không có tên thiết bị, tên phòng hay lời nói.
- **Nhắc khi Home Assistant cũ hơn 2026.12.2,** bản vá lỗ hổng bảo mật nghiêm trọng, ở mục Sửa chữa và trên màn (ứng dụng 1.2.1). [Cập nhật ở đâu](#khắc-phục-sự-cố)
- **Trang Hướng dẫn thêm ba việc có ảnh:** nối biến tần điện mặt trời, thêm thiết bị Tuya, kiểm tra máy khi nghi hỏng.

### 0.8.1

- Nhà có nhiều màn: màn không còn bị đòi ghép lại khi router đưa địa chỉ của nó cho màn khác.
- Mục Sao lưu gọi tên hai màn trùng tên bằng phòng, và cho biết khi nào có bản lưu đầu tiên.

### 0.8.0

- **Sao lưu từng màn.** Home Assistant tự giữ bản lưu mỗi ngày và sau mỗi lần sửa. [Cách dùng](#sao-lưu-đổi-máy-đổi-home-assistant)
- **Chuyển sang Home Assistant khác** bằng một tệp; Lumio tìm lại thiết bị kể cả khi mã thực thể đã khác.
- **Thêm nhiều loại thẻ cho màn:** lịch, hẹn giờ, việc cần làm, chuông cửa và mọi loại cảm biến (ứng dụng 1.2.1).
- **Chọn giọng trợ lý trong một danh sách, nghe thử trước.** [Cách chọn](#trợ-lý-giọng-nói)
- **Chọn thẻ nào chạm vào thì mở toàn màn hình** (ứng dụng 1.2.1).
- **Cập nhật tiện ích và khởi động lại Home Assistant ngay trên màn** (ứng dụng 1.2.1).
- **Gọi sang phòng khác từ màn Lumio** (ứng dụng 1.2.1). [Cách bật](#nhắn-chữ-và-gọi-phòng)
- **Xem bản ROM mới có gì trước khi cập nhật,** từ mục cập nhật ROM.

### 0.7.0

Trang quản lý riêng cho từng màn, chép cài đặt và nhắn chữ giữa các màn, chế độ bảo trì, trợ lý tự cài sau khi ghép, mục Hay dùng, trang Hướng dẫn, thẻ Cả nhà, lịch âm và đếm ngược, bộ giao diện cho dịp lễ.

Mọi thay đổi và phần đã sửa: [nhật ký thay đổi](CHANGELOG.vi.md).

## Yêu cầu

### Bắt buộc

| Cần có | Thiết lập ở đâu | Thiếu thì |
|---|---|---|
| Home Assistant Core **2026.11.0 trở lên**, tài khoản quản trị. Nên dùng từ **2026.12.2**: bản cũ hơn có lỗ hổng bảo mật nghiêm trọng | **Cài đặt → Hệ thống → Cập nhật** | Không cài được tích hợp. |
| Một Lumio Panel hoặc [bộ giả lập Lumio Panel](simulator/README.md) trên cùng mạng nội bộ với Home Assistant | [Ghép nối panel](#ghép-nối-panel) | Không có thiết bị để ghép; dashboard Lumio báo chưa có panel. |
| Khu vực (Areas), thiết bị đã gán vào khu vực | **Cài đặt → Khu vực** | Thẻ phòng báo "Chưa có khu vực nào"; thiết bị chưa gán khu vực không hiện trên thẻ. |

**Không cần cài thêm card hay tiện ích bên thứ ba** (không cần button-card, Mushroom, card-mod, layout-card…). Card, strategy dashboard, theme và blueprint đều nằm sẵn trong Lumio Panel. Các thành phần `http`, `lovelace`, `media_source` là của Home Assistant và được nạp tự động.

### Tùy chọn: muốn tính năng nào thì cài phần đó

Thiếu các phần dưới đây Lumio Panel vẫn chạy; chỉ mất đúng tính năng ghi ở cột phải.

| Tính năng | Cần cài hoặc thiết lập thêm | Thiếu thì mất gì |
|---|---|---|
| Báo có bản mới, cập nhật một chạm, blueprint **tự cập nhật** | Cài Lumio Panel qua **Marketplace** (không phải tệp ZIP) | Không có thực thể `update.lumio_panel`: Home Assistant không báo bản mới, blueprint tự cập nhật không dùng được; phải cập nhật tay bằng ZIP. |
| Trợ lý giọng nói trên panel | Tích hợp **Google Generative AI** (Gemini) và khóa API Google AI Studio; Lumio tự tạo trợ lý và pipeline Assist. Nếu khóa đã có mục Gemini của bạn, Lumio chỉ dùng trợ lý sẵn ở đó và không sửa mục ấy | Panel báo giọng nói chưa thiết lập. Mọi phần khác vẫn chạy. |
| Giọng đọc nhanh (0,2–0,8 giây mỗi câu) | Tích hợp **Google Translate text-to-speech**; có **Piper** (dòng dưới) thì không cần. [Chọn giọng](#trợ-lý-giọng-nói) trong một danh sách | Tự chuyển sang giọng Gemini, chậm hơn (khoảng 3,5–4,6 giây mỗi câu). |
| [Hẹn giờ bằng giọng nói](#hẹn-giờ) | Home Assistant **2026.12 trở lên** và trợ lý giọng nói ở trên | Không nói hẹn giờ được. Mọi phần khác vẫn chạy. |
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

Bấm nút dưới đây để mở Lumio Panel trong Marketplace. Chưa thấy Lumio Panel ở đó thì thêm kho bằng [Add from link](#cài-trước-khi-vào-danh-mục). Không dùng Marketplace thì [cài từ tệp ZIP](#cài-từ-tệp-zip).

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

Lumio Panel chưa có trong danh mục mặc định của Marketplace, nên cần thêm kho một lần.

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
python -I scripts/check_version.py v0.10.0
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

- **Nhà**: việc cần để ý, thứ hay dùng, ngữ cảnh, các phòng và những gì đang bật.
- **Phòng**: điều khiển thiết bị của từng phòng.
- **Màn Lumio**: [quản lý mọi màn ở một chỗ](#quản-lý-nhiều-màn), kể cả sao lưu và bảo trì.
- **Thiết bị**: [chọn thẻ nào hiện trên màn](#xếp-thẻ-lên-màn). Chỉ quản trị viên thấy trang này.
- **Kho giao diện** (biểu tượng bảng màu): [chủ đề, bộ tiếng, bộ thẻ, màn chờ](#kho-giao-diện). Chỉ quản trị viên mở được.
- **Hướng dẫn** (dấu hỏi): các bước có ảnh cho những việc hay hỏi.

**Thiết bị nào tự lên màn chính.** Mặc định chỉ thiết bị đã gán phòng trong Home Assistant tự lên màn chính của panel và trang Nhà; báo khói, gas, rò nước và báo động luôn hiện. Muốn mọi thiết bị tự lên thì bật **Cho phép tất cả** ở trang Màn Lumio. Màn chính bạn đã tự xếp thẻ thì giữ nguyên.

**Theme Lumio.** Lumio ghi đúng một tệp của riêng mình là `/config/themes/lumio_panel.yaml`, cập nhật tệp theo bản mới và xóa khi bạn gỡ panel cuối cùng. Lumio không sửa các tệp theme khác của bạn, và không ghi gì nếu bạn đã có theme tên `Lumio`. Home Assistant chỉ đọc thư mục đó khi `configuration.yaml` có các dòng dưới đây; cấu hình mặc định đã có sẵn. Khi thiếu, dashboard Lumio dùng đúng bộ màu ấy có sẵn trong các thẻ. Hãy thêm rồi khởi động lại nếu bạn muốn thấy **Lumio** trong danh sách theme của Home Assistant, hoặc đã tự chỉnh dashboard Lumio (Take control). Nếu bạn dùng `!include_dir_named`, Home Assistant không đọc được loại tệp này nên Lumio không để tệp lại. Nếu sau này bạn mới đổi dòng đó sang `!include_dir_named`, hãy xóa `themes/lumio_panel.yaml` trước; nếu không, Home Assistant từ chối khởi động lại.

```yaml
frontend:
  themes: !include_dir_merge_named themes
```

**Nâng cấp từ 0.5.16 trở về trước.** Dashboard mà bản cũ đã tạo ở `/lumio` cùng mục **Lumio** trên thanh bên được giữ nguyên và vẫn chạy. Tùy chọn **Dashboard Lumio** không còn: sửa hoặc xóa dashboard đó trong **Cài đặt → Dashboard**; muốn ẩn mục ở thanh bên thì chỉnh thanh bên của Home Assistant. Xóa xong, khởi động lại Home Assistant thì mục ở thanh bên cũng mất.

## Quản lý nhiều màn

Mở dashboard **Lumio**, trang **Màn Lumio**.

![Trang Màn Lumio: việc cần làm, chỉnh độ sáng, âm lượng, màn chờ, tiếng chạm, chủ đề và nhắn lên mọi màn](docs/img/panels-vi.webp)

- **Việc cần làm** cho biết màn nào mất kết nối, quá nóng, Wi-Fi yếu hay có bản mới.
- **Áp dụng cho mọi màn** chỉnh tất cả một lần: độ sáng, âm lượng, màn chờ, tiếng chạm, chủ đề, bộ tiếng, bật tắt màn hình, nhắn một câu.
- **Từng màn** ở cuối trang có nút **Cài đặt**, **Xếp thẻ**, **Chép sang…** và **Bảo trì**.

**Chép cài đặt của một màn sang màn khác.** Bấm **Chép sang…**, chọn màn nhận và phần cần chép: bố cục, màu chủ đề, màn chờ, hình nền. Bước xem trước cho biết phần nào sẽ đổi. Tên, phòng, âm lượng, mã PIN, Wi-Fi và ngôn ngữ của màn nhận giữ nguyên. Bấm **Hoàn tác** để đưa màn về như cũ trong 7 ngày; ảnh thêm ngay trên màn đã đồng ý xóa thì không lấy lại được.

## Trang của từng màn

Bấm **Truy cập** ở trang thiết bị, hoặc chọn màn trong dashboard **Lumio**, để mở trang riêng của màn đó: hình của màn đổi theo ngay, sáu nhóm cùng tên với Cài đặt trên máy, chọn kiểu màn chính, chủ đề, hình nền và màn chờ bằng hình. Ô tìm nhận cả chữ không dấu. Người không phải quản trị viên chỉ thấy phần họ đổi được.

## Xếp thẻ lên màn

Trang **Thiết bị** của dashboard Lumio liệt kê mọi thiết bị trong nhà, cho biết thứ nào đang có trên màn và ở trang nào. Bấm **Thêm** hoặc **Bỏ**, xem hình màn ngay bên cạnh rồi lưu. Nhà có nhiều màn thì chọn màn ở đầu trang. Chỉ quản trị viên đổi được.

Xếp ngay trên màn cũng được: chạm bánh răng, chọn **Giao diện** (số 1), rồi chạm **Mở** (số 2). Kéo thẻ để đổi chỗ, chạm thẻ để đổi cỡ hoặc bỏ đi.

![Trang Giao diện trong Cài đặt của màn, số 1 là mục Giao diện, số 2 là nút Mở của Chỉnh sửa giao diện](custom_components/lumio_panel/frontend/help/arrange-vi.webp)

## Sao lưu, đổi máy, đổi Home Assistant

Home Assistant tự giữ bản lưu cài đặt và cách xếp thẻ của từng màn, mỗi ngày và sau mỗi lần sửa. Bản đầu tiên có khoảng 10 phút sau khi màn kết nối. Phần này dành cho quản trị viên, ở trang **Màn Lumio**, mục **Sao lưu**.

![Mục Sao lưu: mỗi màn có nút Lưu ngay và Khôi phục, bên dưới là Tải tệp về và Mở tệp đã tải](docs/img/backup-vi.webp)

- **Máy hỏng, thay máy mới.** Ghép máy mới, chọn máy cũ trong danh sách máy được thay. Máy mới nhận lại cài đặt và cách xếp thẻ trong khoảng một phút.
- **Chuyển sang Home Assistant khác.** Bấm **Tải tệp về**, rồi bấm **Mở tệp đã tải** ở cùng trang bên Home Assistant kia. Lumio tìm lại thiết bị theo chính thiết bị, rồi theo tên và phòng. Bước xem trước cho biết thứ nào nhận ra, thứ nào chưa thấy để bạn chọn lại trước khi khôi phục.
- **Đổi ý.** Bấm **Hoàn tác** để đưa màn về như trước khi khôi phục.

Trong tệp có tên thiết bị và tên phòng. Không có mã PIN, mật khẩu Wi-Fi, mã truy cập hay khóa của trợ lý, và không có ảnh thêm ngay trên màn. Những mục cần bạn đồng ý, như câu gọi trợ lý, không tự bật khi khôi phục.

## Trợ lý giọng nói

1. Mở **Cấu hình** của màn, chọn **Cài nhanh và kiểm tra**, dán khóa Google AI Studio miễn phí. Lumio tự tạo trợ lý; trên Home Assistant OS còn tự cài openWakeWord và Piper.
2. Chạm nút micro trên màn rồi nói, ví dụ "tắt hết đèn".

   ![Màn chính của Lumio, số 1 là nút micro ở cột trái](custom_components/lumio_panel/frontend/help/talk-vi.webp)

3. Muốn đổi giọng thì mở trang của màn, mục **Âm thanh**, **Giọng trợ lý**. Bấm **Nghe** để nghe thử ngay trên điện thoại hay máy tính, chạm để chọn. **Tự động** dùng giọng nhanh nhất đang có. Giọng Gemini tự nhiên hơn nhưng trả lời chậm thêm vài giây và tính vào hạn mức của khóa Google.
4. Muốn gọi bằng lời thì bật câu gọi và chọn một câu có sẵn như "Okay Nabu". Khi bật, micro của màn luôn mở lúc màn hình sáng. Nhà có bộ nghe [Alkove](https://github.com/alkove-ai/alkove) qua tích hợp **Wyoming** thì gõ được câu của riêng bạn, từ hai tiếng trở lên; Lumio chưa tự cài bộ nghe này, và nó chưa học tiếng Việt nên có câu nghe không đều.

Mở khóa, mở cửa, mở cổng bằng giọng nói tắt sẵn. Quản trị viên bật cho từng màn và chọn từng thiết bị. Chi tiết: [trợ lý giọng nói](docs/automation-voice.md) · [giọng đọc trong nhà](docs/voice-local.vi.md).

### Trò chuyện trực tiếp

Với Gemini Live, màn và trợ lý nói qua lại như gọi điện: trả lời gần như ngay, xong câu này nghe luôn câu sau, chạm màn để ngắt lời. Trợ lý vẫn bật đèn, mở nhạc và làm các lệnh trong nhà như thường; khóa, cửa, cổng vẫn theo cài đặt ở trên.

Vẫn là một trợ lý, thêm một công tắc. Bật ở chỗ nào cũng được, các chỗ kia đổi theo:

- Trong Home Assistant: trang của màn, mục **Âm thanh**, **Giọng đọc và trợ lý**.
- Trên màn: **Cài đặt › Âm thanh › Trợ lý giọng nói**, hoặc ô **Trò chuyện trực tiếp** ở bảng kéo xuống (bấm bút chì để thêm ô).
- Trong tự động hóa: công tắc **Trò chuyện trực tiếp** của màn, sau khi đã có người đồng ý lần đầu.

Mặc định tắt, mỗi màn bật riêng. Khi bật, nút micro và câu gọi đều mở cuộc trò chuyện trực tiếp. **Giọng trò chuyện** theo giọng trợ lý, hoặc chọn riêng một trong 30 giọng, nghe thử trước. Cần biết:

- **Tiếng nói được gửi thẳng tới Google** trong lúc trò chuyện, kèm tên và trạng thái các thiết bị chia sẻ với Assist. Với khóa miễn phí, Google được dùng dữ liệu này để cải tiến và có thể có người đọc. Google chỉ cho người từ 18 tuổi trở lên dùng, đừng bật trên màn trẻ em hay dùng.
- **Tính tiền vào khóa Google của bạn**: ước tính 0,02 tới 0,04 USD một cuộc ngắn, theo giá Google công bố ngày 02/01/2027. Lumio giới hạn mỗi cuộc 5 phút và cả nhà 30 phút mỗi ngày.
- Không nối được Google, hết giờ hoặc hết hạn mức thì trợ lý thường trả lời thay, không phải nói lại.
- Cần ứng dụng 1.2.2. Màn cũ hơn thì hai mục này không hiện.

## Hẹn giờ

Nói với màn nào thì màn đó đếm và kêu:

- "Hẹn giờ 10 phút", "hẹn giờ một tiếng rưỡi", "nhắc tôi sau nửa tiếng".
- "Hẹn giờ luộc trứng 7 phút" để đặt tên, khi có nhiều hẹn giờ cùng lúc. Câu có tên cần trợ lý Gemini của Lumio; các câu khác chạy được với mọi trợ lý.
- "Thêm 5 phút", "còn bao lâu", "tạm dừng hẹn giờ", "hủy hẹn giờ".

Đồng hồ đếm ngược nằm ở cạnh dưới màn chính. Chạm vào để xem tất cả, tạm dừng hoặc hủy. Hết giờ thì màn sáng lên và kêu tới khi có người chạm **Tắt**, tối đa 3 phút; không ai tắt thì để lại một dòng trong thông báo.

![Bên trái: đồng hồ đếm ngược ở cạnh dưới màn chính. Bên phải: trang Hết giờ với nút Tắt, +1 phút, +5 phút](docs/img/timer-vi.webp)

Mỗi màn có thực thể **Hẹn giờ** để dùng trong tự động hóa. Mất kết nối, khởi động lại Home Assistant hay khởi động lại màn đều không mất hẹn giờ. Cần ứng dụng 1.2.1 và Home Assistant 2026.12 trở lên.

## Thông báo cho cả nhà

Nói một câu với màn đang đứng gần, các màn kia hiện chữ lớn và đọc to:

- "Thông báo cả nhà xuống ăn cơm", "nói với mọi người là sắp mưa".
- "Nhắn cho phòng bếp là tôi về muộn" để chỉ nhắn một phòng.

![Màn ở phòng khách hiện câu nhắn từ bếp bằng chữ lớn, có nút Trả lời và Đã xem](docs/img/broadcast-vi.webp)

Trong tự động hóa, dùng hành động **Thông báo cho cả nhà**, ví dụ khi máy giặt xong:

```yaml
action: lumio_panel.broadcast
data:
  message: Máy giặt xong rồi
```

Màn đọc bằng giọng của trợ lý trên màn đó. Có người đang nói với trợ lý thì màn đợi, đang gọi phòng thì chỉ hiện chữ. Loa trợ lý của hãng khác, nếu đọc được thông báo, cũng đọc câu này. Cần cài trợ lý giọng nói trước để nói; màn nhận cần ứng dụng 1.2.0 trở lên để hiện chữ lớn.

Mỗi màn đã cài trợ lý có thực thể **Trợ lý**, cho biết trợ lý đang chờ, đang nghe, đang xử lý hay đang trả lời.

## Nhắn chữ và gọi phòng

**Nhắn chữ.** Gõ một câu trên màn, hoặc ở trang Màn Lumio. Chữ hiện lớn giữa màn nhận tới khi có người chạm **Đã xem** hoặc **Trả lời**. Quá 10 phút chưa ai xem thì màn chờ lên, chạm màn là tin hiện lại. Giờ yên lặng thì tin chờ, không kêu. Lumio không lưu nội dung tin. Màn nhận cần ứng dụng 1.2.0 trở lên; màn cũ hơn nhận như thông báo thường.

**Gọi phòng.** Bật ở **Cài đặt › Kết nối** trên cả hai màn, mặc định tắt. Gọi từ bảng kéo xuống, từ thẻ **Gọi phòng**, hoặc nói với trợ lý "gọi phòng bếp". Micro bên kia chỉ mở sau khi có người bấm **Nghe**. Tiếng đi qua chính Home Assistant của bạn, không lưu lại và không ra khỏi nhà. Cả hai màn cần ứng dụng 1.2.1 trở lên.

## Kho giao diện

Mở bằng biểu tượng bảng màu trên cùng dashboard Lumio. Kho có chủ đề, bộ biểu tượng và bộ tiếng; với ứng dụng 1.2.0 trở lên có thêm bộ thẻ, màn chờ và mục **Theo dịp** cho ngày lễ. Xem thử rồi áp dụng cho một màn hay cả nhà, không ưng thì bấm **Hoàn tác**. Nội dung lấy từ kho công khai [lumio-themes](https://github.com/Felix-Nguyen05/lumio-themes). Khóa cửa, báo động, báo khói, gas và rò nước luôn giữ hình của máy. Chỉ quản trị viên mở được.

## Báo khói, gas, rò nước

Khi cảm biến khói, gas, khí CO hoặc nước báo, mọi màn Lumio sáng lên và kêu, kể cả đang ở màn chờ hay trong giờ im lặng. Điện thoại dùng app Home Assistant nhận tin nhiều lần, có nút **Đã biết**. Trên màn, phần (1) cho biết có gì, ở đâu và từ lúc nào; chạm **Đã biết** (2) thì cả nhà ngừng báo.

![Màn báo có khói; 1 là nơi báo và lời dặn, 2 là nút Đã biết](custom_components/lumio_panel/frontend/help/hazard-vi.webp)

Bấm **Đã biết** chỉ tắt tiếng, không có nghĩa là đã hết nguy hiểm. Cảm biến im hơn một phút rồi báo lại thì mọi thứ kêu lại.

Chọn cảm biến, điện thoại và bấm thử ở trang **Màn Lumio**, mục **Báo khói, gas, rò nước**; chỉ quản trị viên đổi được. Mặc định bật với mọi cảm biến loại này, trừ cảm biến mưa và tưới cây. Tắt riêng một màn ở **Cài đặt › Âm thanh** trên màn đó. Cần ứng dụng 1.2.1 trở lên; màn cũ hơn hiện một thông báo đỏ.

Lumio nhắc lại những gì cảm biến báo về Home Assistant, không thay cho đầu báo cháy có còi riêng.

### Gọi giúp

Bật **Nút Gọi giúp** ở **Cài đặt › Kết nối › Gọi thoại, gọi giúp** trên màn, hợp với phòng người già hay trẻ nhỏ. Màn đó có một nút đỏ trên thanh bên và trong chế độ đơn giản. Giữ nút 2 giây thì các màn khác kêu và điện thoại nhận tin lặp lại, tới khi có người bấm **Đã biết**. Người gọi thấy trên màn của mình là ai đã nhận tin; lỡ bấm thì chạm **Tôi ổn, hủy gọi**.

- Màn nói thật là đã gửi tới bao nhiêu màn, bao nhiêu điện thoại. Không báo được cho ai, hoặc đang mất kết nối Home Assistant, thì chính màn đó kêu to và tự gửi lại.
- Điện thoại nhận tin là những điện thoại chọn ở mục **Báo khói, gas, rò nước** của trang **Màn Lumio**. Tắt báo khói không tắt phần gọi giúp.
- Nút này chỉ báo cho người nhà, không gọi cấp cứu. Cấp cứu thì gọi 113 hoặc 115.
- Cần ứng dụng 1.2.2 trở lên trên màn có nút. Màn cũ hơn vẫn nhận một thông báo đỏ.

## Chỉnh từng thẻ theo ý bạn

Loại thẻ nào cũng chỉnh riêng được: hiện những gì, có hàng nút nào và thứ tự ra sao, hình, tên và màu.

![Hộp Tùy chỉnh thẻ của điều hòa: bên trái là thẻ do chính màn vẽ, bên phải là các hàng nút có đánh số thứ tự](docs/img/card-vi.webp)

**Trong Home Assistant** (quản trị viên):

1. Mở dashboard Lumio, trang **Thiết bị**, chọn màn ở đầu trang.
2. Ở danh sách **Thẻ trên trang**, chạm thẻ cần đổi, rồi bấm **Tùy chỉnh thẻ này**. Nút này cũng có trong phần chi tiết khi bạn mở một thiết bị đã đặt lên màn.
3. Bấm **Xong**. Thẻ trên màn đổi theo ngay.

**Trên màn:** giữ thẻ để sửa màn hình, bấm **Sửa**, rồi **Tùy chỉnh**.

| Mục | Chọn gì | Cho thẻ nào |
| --- | --- | --- |
| **Hàng nút** | Hàng nút nào hiện, thứ tự ra sao. Chạm để thêm hoặc bỏ, kéo một hàng trên thẻ để đổi chỗ. | Đèn, điều hòa, quạt, máy tạo ẩm |
| **Hiện trên thẻ** | Hiện hay ẩn từng phần: hình thiết bị, dòng phụ, nút tròn, thanh kéo, đường biểu đồ, dự báo theo giờ và các phần khác. Điều hòa chọn số lớn là nhiệt độ phòng hay nhiệt độ đã đặt; cảm biến chọn 0 tới 3 số lẻ. | Các loại thẻ còn lại, kể cả đồng hồ, thời tiết, cả nhà |
| **Hình** | Một trong 24 hình, như ấm điện, máy bơm, tủ lạnh, bàn thờ. | Công tắc, ổ cắm |
| **Tên và màu** | Tên và màu riêng trên màn này. Trong Home Assistant giữ nguyên. | Tên cho mọi thiết bị; màu cho công tắc, rèm, cảm biến, ngữ cảnh và các thẻ khác mà màu không nói lên trạng thái |

![Mục Hình: chọn hình giống thiết bị cắm vào công tắc, như ấm điện](docs/img/card-picture-vi.webp)

- **Mặc định**, ở phía trên thẻ, đưa thẻ về như Lumio vẽ.
- Hình thẻ trong Home Assistant do chính màn vẽ rồi gửi sang, nên màn phải đang kết nối.
- Lựa chọn đi theo thiết bị, ở mọi trang của màn đó. Màn khác có lựa chọn riêng.
- Thẻ đang báo động hoặc mất kết nối thì hiện đủ lại cho tới khi hết. Công tắc của cửa, cổng, gara giữ nguyên hình và vẫn phải giữ nút 1 giây.
- Trong tự động hóa dùng hành động **Tùy chỉnh thẻ** (`lumio_panel.set_card_look`).

Cần ứng dụng 1.2.2 trở lên.

## Thẻ điện mặt trời tự sắp

Bạn chọn thẻ **Điện mặt trời** hiện số nào, số nào to nhất, thứ tự ra sao, kèm ngôi nhà giống nhà bạn.

![Hộp Tùy chỉnh thẻ trong Home Assistant: bên trái là thẻ như trên màn, bên phải là các ô số để chạm hoặc kéo vào](docs/img/solar-vi.webp)

**Trong Home Assistant** (quản trị viên):

1. Mở dashboard Lumio, trang **Thiết bị**, chọn màn ở đầu trang.
2. Ở danh sách **Thẻ trên trang**, chạm **Điện mặt trời**, rồi bấm **Tùy chỉnh thẻ này**. Mở **Điện mặt trời** ở danh sách thiết bị cũng thấy nút này. Chưa có thẻ thì bấm **Thêm** trước và lưu.
3. Sắp xong, bấm **Xong**, rồi **Lưu lên màn**. Thẻ trên màn đổi theo ngay.

**Trên màn:** giữ thẻ để sửa màn hình, bấm **Sửa**, rồi **Tùy chỉnh**.

Hai nơi làm giống nhau:

- **Chạm** một ô số để thêm, chạm lần nữa để bỏ.
- **Kéo** ô vào thẻ, hoặc từ chỗ này sang chỗ khác. Thả vào ô lớn thì số đó thành số to nhất. Kéo ra ngoài thẻ để bỏ.
- **Pin**, **Dòng điện**, **Mặt trời**, **Ngôi nhà** ở trên cùng là mẫu có sẵn để bắt đầu. Thẻ càng to càng nhiều chỗ, nhiều nhất chín ô.

Có thể hiện: phần trăm pin, điện áp pin, dòng xả hoặc dòng sạc, công suất pin, mặt trời, nhà dùng, lưới điện, sơ đồ dòng điện và số kWh hôm nay. Số nào nhà bạn không có cảm biến thì ô đó mờ.

**Ngôi nhà của riêng bạn.** Bấm mẫu **Ngôi nhà** ở trên cùng, hoặc thêm ô **Ngôi nhà** trong các ô số; thẻ phải từ cỡ 2×2. Cạnh mục Ô số hiện thêm các mục:

- **Kiểu nhà:** tám kiểu, từ nhà phố 3 tầng tới căn hộ.
- **Chi tiết nhà:** tấm pin, tủ pin, cột điện, xe điện, ngày đêm và tông màu. Chạm vào một mục để đổi. *Theo nhà bạn* là theo cảm biến nhà đang có.
- **Đường điện:** ánh sáng chạy theo đúng chiều dòng điện, công suất lớn thì chạy nhanh. Chọn tia sáng, hạt tròn, mũi tên, nét chạy hoặc đứng yên; chọn tốc độ, kiểu nét, độ dày và biểu tượng ở đầu đường. Sơ đồ dòng điện cũng có các lựa chọn này.
- **Màu sắc:** bảy màu tường, bảy màu mái, và màu riêng cho từng đường điện.

![Mục Đường điện: kiểu chạy, tốc độ, kiểu nét, độ dày; ngôi nhà bên trái đang có ánh sáng chạy trên dây](docs/img/solar-lines-vi.webp)

Trên màn, đường điện chạy khi có người dùng và nghỉ sau nửa phút. Máy nóng thì cũng nghỉ.

Các mục này chỉ đổi hình, không đổi số liệu.

**Điện áp và dòng của pin.** Lumio tự tìm hai cảm biến này trên thiết bị của pin trong bảng Năng lượng. Không thấy hoặc lấy nhầm thì mở **Cấu hình › Cảm biến năng lượng** rồi chọn. Không có cảm biến dòng thì màn tính từ công suất và điện áp, ghi dấu ≈ ở trước.

Cần ứng dụng 1.2.1 trở lên.

## Biến tần điện mặt trời

**Thử nghiệm.** Lumio chưa chạy thử với biến tần thật. Hãy so số với màn của biến tần trước khi tin.

Nối biến tần Luxpower ngay trên màn Lumio:

1. Mở **Cài đặt › Thiết bị trong nhà › Điện mặt trời**, bấm **Thêm biến tần**.
2. Nhập số sê-ri trên tem của cục Wi-Fi và trên tem của biến tần, rồi đặt tên.
3. Bấm **Tìm và đọc**. Màn phải cùng mạng Wi-Fi với biến tần.
4. So số hiện ra với màn của biến tần, đúng thì bấm **Lưu**.

![Trang Nối biến tần trên màn: bên trái là hai số sê-ri, địa chỉ và tên; bên phải là cách nối; nút Tìm và đọc ở trên](docs/img/inverter-vi.webp)

Màn đọc biến tần qua mạng trong nhà, rồi Home Assistant tự có một thiết bị mang tên bạn đặt cho biến tần đó:

- **Công suất** của mặt trời, từng dàn, lưới, pin, nhà dùng và ngõ dự phòng.
- **Pin:** mức pin, dung lượng, điện áp, dòng sạc và xả, độ bền, nhiệt độ.
- **Điện năng** hôm nay và tổng từ khi lắp: làm ra, mua, bán, sạc, xả, nhà dùng.
- **Lưới và máy:** điện áp, tần số, nhiệt độ trong máy, trạng thái, mã lỗi, mã cảnh báo.

Số mới về tối đa 30 giây một lần. Công suất lưới dương là đang mua, âm là đang bán. Công suất và dòng của pin dương là đang xả, âm là đang sạc. Dòng của pin, công suất và điện năng nhà dùng là số Lumio tính ra. Phần mà biến tần không có, như dàn 3 hay pha 2, thì không hiện.

**Dùng trong bảng Năng lượng của Home Assistant:** mở phần cấu hình của bảng Năng lượng, rồi chọn các cảm biến sau.

| Mục | Điện năng | Công suất |
| --- | --- | --- |
| Lưới điện | Lấy về: Lưới · Tổng đã mua. Trả lại: Lưới · Tổng đã bán | Lưới · Công suất |
| Mặt trời | Mặt trời · Tổng từ khi lắp | Mặt trời · Công suất |
| Pin lưu trữ | Sạc vào: Pin · Tổng đã sạc. Xả ra: Pin · Tổng đã xả. Mức pin: Pin · Mức pin | Pin · Công suất |

**Nhà có nhiều biến tần:** nhập từng cái trên cùng một màn, tối đa 10. Mỗi biến tần là một thiết bị riêng trong Home Assistant. Thẻ năng lượng trên màn hiện tổng cả nhà: điện mặt trời, lưới, sạc và xả thì cộng lại; mức pin tính theo dung lượng của từng bộ pin, không có dung lượng thì lấy trung bình. Một biến tần mất liên lạc thì thẻ ghi thiếu cái nào, và để trống phần không tính được. Trong bảng Năng lượng, hãy thêm cảm biến của từng biến tần thành một mục riêng. Các màn khác cộng được tối đa 4 mục lưới và 4 mục pin.

Nếu số mua hoặc bán gấp đôi công tơ thì các biến tần đang đo cùng một chỗ. Khi đó hãy chọn một biến tần ở mục **Điện lưới của cả nhà** trên màn, và trong bảng Năng lượng chỉ thêm lưới của biến tần đó.

Mỗi biến tần chỉ nhập ở một màn, vì cục Wi-Fi của biến tần phục vụ một máy mỗi lúc. Các màn khác hiện được thẻ năng lượng nhờ bảng Năng lượng ở trên. Khi màn đó ngừng đọc một biến tần, các cảm biến của nó báo không khả dụng, và bạn xóa được thiết bị ở trang của nó.

Cần ứng dụng 1.2.1 trở lên và cục Wi-Fi có tem E-WIFI. Tem ghi E-WIFI ENC thì không đọc thẳng được. Lumio chỉ đọc, không đổi cài đặt nào của biến tần, và không gửi số sê-ri của biến tần sang Home Assistant.

## Thiết bị Tuya trong mạng nhà (thử nghiệm)

Lumio điều khiển thiết bị Tuya ngay trong mạng nhà. Lệnh không đi qua máy chủ Tuya, và bạn không cần cài thêm tiện ích nào. Mất internet vẫn bật tắt được.

Phần này là **thử nghiệm**: mới chạy với thiết bị giả lập, chưa thử đủ thiết bị thật. Không thêm tài khoản thì không có gì chạy.

**Cách thêm.** Cần có ít nhất một màn Lumio đã ghép, và app Smart Life hoặc Tuya Smart trên điện thoại.

1. Mở **Cài đặt → Thiết bị & dịch vụ → Lumio Panel**, bấm nút thêm, chọn **Thiết bị Tuya trong nhà**.
2. Trong app Tuya, mở **Tôi › bánh răng › Tài khoản và bảo mật › User Code**, rồi nhập mã đó vào Home Assistant.
3. Trong app Tuya, bấm dấu **+**, chọn **Quét**, quét mã đang hiện và bấm xác nhận. Quay lại Home Assistant bấm **Gửi**.
4. Trang cuối cho biết thiết bị nào chạy được, thiết bị nào chưa thấy trong mạng, loại nào chưa hỗ trợ.

**Làm ngay trên màn Lumio.** Từ app Lumio Panel 1.2.1, mở **Cài đặt › Thiết bị trong nhà › Thiết bị Tuya** trên màn. Ở đó bạn quét mã để thêm, xem thiết bị nào đang nối, thiết bị nào không trả lời, tìm lại trong mạng, đổi tên và chọn phòng. Quét mã cần mã PIN Cài đặt nếu màn đã đặt PIN. Màn chỉ nhận tên, phòng và trạng thái; khóa vẫn nằm trong Home Assistant. Gỡ tài khoản thì làm trong Home Assistant.

![Trang Thiết bị Tuya trong Cài đặt của màn, có nút Quét mã để thêm](docs/img/tuya-vi.webp)

Lumio đọc khóa của từng thiết bị một lần rồi đăng xuất khỏi tài khoản Tuya. Khóa chỉ nằm trong Home Assistant của bạn, không vào nhật ký, tệp chẩn đoán hay báo cáo gửi đi. Mua thêm hoặc ghép lại thiết bị thì mở mục Tuya, chọn **Cấu hình lại** và quét lần nữa, hoặc bấm **Quét mã lại** trên màn.

| Chạy trong nhà | Vẫn dùng app Tuya |
| --- | --- |
| Đèn, công tắc, ổ cắm, rèm, cửa cuốn, điều hòa, cảm biến cắm điện; cảm biến qua hub Tuya | Camera, khóa cửa, hồng ngoại, robot hút bụi, cảm biến Wi-Fi chạy pin, thiết bị chỉ có Bluetooth |

Cần biết trước:

- **Chính thiết bị vẫn tự báo về máy chủ Tuya.** Muốn dừng hẳn, chặn internet của chúng ở bộ định tuyến. Khi đó app Tuya ngừng điều khiển, Lumio vẫn chạy.
- Đang dùng LocalTuya hoặc Tuya Local thì tắt trước: phần lớn thiết bị chỉ nhận một kết nối.
- Cài song song tích hợp Tuya của Home Assistant thì mỗi thiết bị hiện hai lần.
- Thiết bị phải cùng mạng với Home Assistant. Mạng khách hoặc VLAN riêng thì Lumio không tự thấy.
- Quạt mới bật tắt được, chưa chỉnh tốc độ. Cầu dao thông minh chỉ nằm ở trang thiết bị, để "tắt hết" không cắt nhầm điện cả nhà.
- Rèm chạy ngược chiều thì đổi chiều động cơ trong app Tuya.

## Chế độ bảo trì

Ở trang **Màn Lumio**, bấm **Bảo trì** tại màn cần khóa, ghi lý do và dự kiến bao lâu. Màn chỉ còn hiện trang Đang bảo trì; báo khói, gas, rò nước, báo động và chuông cửa vẫn hiện. Tắt ngay tại đó, hoặc chạm **Tắt bảo trì** (số 1) trên màn rồi nhập mã PIN Cài đặt, kể cả khi mất Home Assistant. Cần ứng dụng 1.2.0 trở lên.

![Trang Đang bảo trì trên màn, số 1 là nút Tắt bảo trì](custom_components/lumio_panel/frontend/help/maintenance-vi.webp)

Tự động hóa dùng công tắc **Chế độ bảo trì** hoặc hành động `lumio_panel.set_maintenance`.

## Kiểm tra máy và chụp màn hình

**Tự kiểm tra.** Người đứng trước màn mở **Cài đặt › Máy và cập nhật › Thông tin máy**, kéo xuống chọn **Tự kiểm tra máy**, rồi bấm **Bắt đầu**. Bạn vuốt qua khắp màn, máy phát ba tiếng bíp, mở micro và camera vài giây, rồi tự xem Wi-Fi, Home Assistant, nguồn điện và nhiệt độ. Tiếng và hình không lưu, không gửi đi.

![Trang Tự kiểm tra máy trên màn: nút Bắt đầu bên trái, tám phần được thử bên phải](docs/img/self-test-vi.webp)

Kết quả hiện trên màn và ở Home Assistant: mở trang của màn, mục **Máy và cập nhật**, chọn **Kiểm tra máy**.

**Chụp màn hình.** Cũng ở phần **Kiểm tra máy**, quản trị viên bấm **Chụp màn này**, rồi **Tải ảnh** để gửi kèm khi báo lỗi. Chỗ nhập PIN, mã ghép và ô mật khẩu bị che trước khi ảnh rời màn, và màn báo cho người đứng trước biết. Home Assistant chỉ giữ ảnh gần nhất trong bộ nhớ.

Cần ứng dụng 1.2.1 trở lên.

## Khởi động lại cả màn

Khi màn chạy chậm hay có gì lạ, quản trị viên mở [trang của màn](#trang-của-từng-màn), vào **Hệ thống › Bảo trì và khởi động lại** rồi bấm **Khởi động lại** ở dòng **Cả máy**. Màn tắt rồi lên lại sau khoảng một phút, cài đặt giữ nguyên. Trong tự động hóa, dùng hành động `lumio_panel.reboot` hoặc nút **Quản trị · Khởi động lại máy** của màn.

Màn không nhận lệnh, và Home Assistant báo lý do, khi:

- Màn vừa bật chưa đủ 5 phút. Nhờ vậy một tự động hóa viết nhầm không làm màn khởi động lại mãi.
- Màn đang cài bản cập nhật.
- Màn đang báo động hoặc có người gọi giúp.

Màn mất kết nối thì Home Assistant báo lỗi ngay. Lệnh không được giữ lại để gửi sau. Muốn màn khởi động lại đều đặn ban đêm, bật **Tự khởi động lại ban đêm** trong Cài đặt trên màn.

Cần ứng dụng 1.2.2 trở lên. Màn cũ hơn thì nút này mờ đi.

## Độ sáng camera

Độ sáng camera: để **Tự động**, hoặc **Chỉnh tay** rồi chọn một trong năm mức. Camera không có đèn hồng ngoại nên phòng tối đen hẳn thì không thấy được.

Chỉnh ở [trang của màn](#trang-của-từng-màn), mục **Màn hình › Camera và cảm biến**, hoặc ngay trên màn ở **Cài đặt › Màn hình › Cảm biến**. Đổi ở một nơi thì nơi kia đổi theo. Mức bạn chọn áp cho cả hình gửi tới Home Assistant.

| Mức | Khi nào dùng |
| --- | --- |
| Tối nhất | Camera nhìn thẳng ra chỗ nắng gắt. |
| Hơi tối | Camera nhìn ra cửa sổ, hình bị chói. |
| Vừa | Như camera vẫn chạy ban ngày. |
| Sáng | Phòng ít đèn. Ban ngày hình có thể bị chói. |
| Sáng nhất | Phòng rất tối. Hình chậm, người đi nhanh bị nhòe. Màn cần ROM 1.2.2. |

Trong tự động hóa, dùng hai thực thể **Camera · Độ sáng** và **Camera · Mức sáng khi chỉnh tay**. Chọn mức trong lúc đang Tự động thì màn chỉ ghi nhớ, không tự chuyển sang Chỉnh tay.

Cần ứng dụng 1.2.2 trở lên.

## Pin của máy

Dành cho màn còn gắn pin. Trên màn, mở **Cài đặt › Máy và cập nhật › Nguồn và nhiệt**, bật **Hiện pin của máy**, đọc cảnh báo cháy nổ của pin rồi nhập mã PIN. Home Assistant không bật hộ được.

Trong lúc bật, Home Assistant có thêm ba cảm biến cho màn đó. Trang **Màn Lumio** và trang của màn, mục **Máy và cập nhật › Nguồn và nhiệt**, cũng hiện mức pin.

| Cảm biến | Cho biết |
| --- | --- |
| Mức pin | Phần trăm pin. |
| Trạng thái pin | Đang sạc; đã đầy; cắm điện, không sạc; đang dùng pin; không thấy pin trong máy. |
| Sạc pin | Bật khi pin đang sạc, tiện cho tự động hóa. |

Tắt trên màn thì ba cảm biến này mất khỏi Home Assistant. Mục này chỉ hiện số, không làm pin an toàn hơn. Máy đã thay pin bằng mạch cấp nguồn thì đừng bật: máy không phân biệt được, số hiện ra sẽ không đúng.

Cần ứng dụng 1.2.2 trở lên.

## Thực thể

| Thực thể | Chức năng |
| --- | --- |
| Đèn | Bật, tắt và chỉnh độ sáng đèn nền. |
| Cảm biến | Trạng thái màn hình, lần khởi động gần nhất, nguồn điện, năm nhiệt độ của máy, và [pin của máy](#pin-của-máy) nếu đã bật trên màn. Cảm biến chẩn đoán tín hiệu Wi-Fi mặc định bị tắt. |
| [Hẹn giờ](#hẹn-giờ) | Các hẹn giờ đang chạy trên màn đó. Xem và dùng trong tự động hóa. |
| [Trợ lý](#thông-báo-cho-cả-nhà) | Trợ lý của màn đang chờ, đang nghe, đang xử lý hay đang trả lời. |
| Cảm biến nhị phân | Phát hiện chuyển động trên panel. |
| [Biến tần điện mặt trời](#biến-tần-điện-mặt-trời) | Mỗi biến tần một thiết bị riêng, có khi màn đọc thẳng biến tần. |
| Nút | Đánh thức màn hình, khởi động lại ứng dụng, [khởi động lại cả màn](#khởi-động-lại-cả-màn) và chụp màn hình (quản trị viên, app có hỗ trợ). |
| Ảnh | Ảnh chụp màn hình gần nhất. Màn nhập PIN và ô mật khẩu được che. Chỉ giữ trong bộ nhớ. |
| Thông báo | Gửi nội dung và tiêu đề tùy chọn tới panel. |
| Cập nhật | Thực thể cập nhật cho ứng dụng Lumio và ROM. Thực thể Lumio Core chỉ hiện bản đang cài: Core được cập nhật cùng ROM. |
| Danh sách chọn | Chủ đề, màu nhấn, hình nền, bố cục và cảnh màn chờ. Panel có màn chờ tùy biến có thêm mẫu, nền và đồng hồ của màn chờ. |
| Công tắc và giá trị số | Màn chờ, tiếng chạm, chế độ bảo trì, chế độ đơn giản, nút micro trên màn; âm lượng, thời gian chờ, thời gian đổi ảnh, độ mờ và độ tối của hình nền. |
| Camera | Ảnh chụp từ camera panel, nằm ngang và đúng chiều cả khi màn lật 180° (ứng dụng 1.2.2), kèm công tắc camera, chọn chế độ, số khung hình/giây và [độ sáng](#độ-sáng-camera). |
| Trình phát media | Loa panel để đọc TTS và phát âm thanh. |
| Sự kiện | Chạm trên panel: chạm thẻ, bật cảnh, giữ để mở khóa hoặc đổi trang (panel có báo chạm). |
| Chẩn đoán | Mạng Wi-Fi, hiển thị Cài đặt, trạng thái PIN, khóa kiosk và kết quả tự kiểm tra máy lần gần nhất. |

Các mục cài đặt và chẩn đoán phụ thuộc vào khả năng của firmware trên panel. Tên hiển thị theo ngôn ngữ trong Home Assistant và mở đầu bằng nhóm, như "Màn chờ · Đồng hồ". [Danh sách đầy đủ](docs/reference.vi.md#chức-năng-hỗ-trợ). Các thực thể báo không khả dụng khi panel mất kết nối và hoạt động lại khi panel kết nối trở lại.

## Màn chờ

Với panel hỗ trợ, mục **Màn chờ** ở [trang của màn](#trang-của-từng-màn) sửa màn chờ: 5 mẫu có xem trước, nền cảnh động chọn trong lưới ảnh xem trước, 5 kiểu đồng hồ trên panel hỗ trợ, màu hoặc ảnh (tải lên hoặc chọn trong Media, tối đa 24 ảnh), khối hiện và vị trí, kiểu ban ngày và ban đêm. Chi tiết: [tham chiếu](docs/reference.vi.md#màn-chờ).

![Các mẫu màn chờ kèm xem trước](docs/img/screensaver-presets.png)

## Màu chủ đề

Panel có app Lumio hỗ trợ sẽ có thêm **Chủ đề · Màu nhấn** (16 màu), **Sắc độ** và **Đậm nhạt** (−100 đến 100). Chọn màu mới thì hai giá trị số về 0. Panel giữ màu dễ đọc nên giá trị số có thể dừng gần mức bạn đặt. Card phòng Lumio theo màu của panel; panel cũ giữ màu hổ phách.

## Hành động trên panel

Dùng dashboard **Lumio** hoặc hành động Home Assistant để đọc tin nhắn thành tiếng (`lumio_panel.speak`), ẩn hoặc hiện Cài đặt trên panel (`lumio_panel.set_settings_visible`), khóa hoặc mở tạm chế độ kiosk (`lumio_panel.set_kiosk`), hoặc yêu cầu đặt PIN mới ở lần mở Cài đặt kế tiếp (`lumio_panel.reset_pin`). Chỉ quản trị viên được đổi hiển thị Cài đặt, chế độ kiosk và PIN.

Để đặt PIN hoặc đổi Wi-Fi, quản trị viên mở **Cấu hình** của panel và chọn biểu mẫu tương ứng. Cần có người tại panel xác nhận đổi Wi-Fi trong vòng 30 giây. Nếu panel không nối lại được Lumio Link trong 90 giây sau khi đổi, panel sẽ quay về mạng cũ.

## Cập nhật

- **Tích hợp Home Assistant** — Cài qua Marketplace thì Lumio Panel có thực thể cập nhật (thường là `update.lumio_panel`): có bản phát hành mới thì Home Assistant báo ở **Cài đặt → Cập nhật (Updates)** và hiện huy hiệu ở thanh bên. Cài bản mới ở đó rồi khởi động lại Home Assistant khi được nhắc. Muốn tự cài bản mới, tạo tự động hóa từ blueprint **Lumio · Tự cập nhật tiện ích** (`auto_update.yaml`): chọn thực thể cập nhật, giờ chạy (mặc định 03:00), có khởi động lại Home Assistant và có gửi thông báo hay không. Blueprint không tự bật, chỉ chạy khi bạn tạo tự động hóa; cài lỗi thì báo kèm lý do ngắn, không khởi động lại. Không chạy khi Home Assistant đang tạo, nhận hoặc khôi phục sao lưu (cảm biến **Backup Manager state** của tích hợp Backup, đổi tên vẫn nhận ra; không có tích hợp Backup, vốn được Home Assistant cài sẵn, thì bước kiểm này không chặn được) hoặc đang cài bản cập nhật khác. Cài bằng tệp ZIP thì không có thực thể cập nhật nên không được báo và không tự cập nhật: thay các tệp tích hợp bằng nội dung ZIP phát hành mới rồi khởi động lại Home Assistant, hoặc chuyển sang cài qua Marketplace.
- **Cập nhật panel Lumio** — Từ ROM 1.0.0, panel nhận ROM mới qua mạng, cả V1s và P1 (4G), dữ liệu trên máy giữ nguyên. Khi có bản mới, thực thể cập nhật **ROM** của panel báo ở **Cài đặt → Cập nhật**; cài từ đó, hoặc cập nhật ngay trên panel ở trang Cập nhật. Đời máy nào đã thử trên máy thật: xem [lộ trình](docs/roadmap.vi.md). Panel tự khởi động lại trong lúc cài, đừng rút nguồn. Ứng dụng Lumio và Lumio Core đi cùng ROM; cập nhật riêng ứng dụng qua mạng ở kênh Ổn định chưa mở. Panel kiểm tra chữ ký manifest, SHA-256 của gói và chứng chỉ ký trước khi cài. Home Assistant tìm bản mới khi khởi động và mỗi 6 giờ, chỉ tải ROM (khoảng 300 đến 700 MB) khi có panel cần, không đưa vào bản sao lưu, và báo ở mục Sửa chữa khi ổ đĩa không đủ chỗ. Panel còn ROM cũ hơn 1.0.0 thì nạp bằng cáp với LumioFlasher.

Trong mục **Cấu hình** của Lumio Panel, kênh **stable** dành cho sử dụng hằng ngày. Kênh **beta** dành cho máy thử. Panel có hỗ trợ sẽ theo lựa chọn này, khi đó không đổi kênh trên panel được nữa. Khi để trống ô **Token GitHub**, tích hợp dùng [kho firmware công khai](https://github.com/Felix-Nguyen05/lumio-releases). Nếu có quyền truy cập kho firmware riêng, nhập token GitHub fine-grained chỉ cho kho `Felix-Nguyen05/lumio-panel` với quyền kho duy nhất là **Contents: Read**. Để trống ô này rồi lưu để quay lại kho công khai.

## Lộ trình

Phiên bản hiện tại: **0.10.0** · [ghi chú phát hành](https://github.com/Felix-Nguyen05/lumio-ha/releases) · [lộ trình đầy đủ](docs/roadmap.vi.md)

| 🔨 Đang làm | ⏭️ Kế tiếp | 💡 Sau này |
|---|---|---|
| Vào danh mục mặc định của Marketplace (HACS) | Ô xem trước dùng cảm biến của chính panel | Popup chuông cửa và cổng |
| Chạy thử với thiết bị Tuya thật và biến tần Luxpower thật | | Nền theo thời điểm trong ngày |
| | | Ghép nối bằng mã QR trên tem máy |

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

## Trợ lý AI chăm nhà

Dán một câu vào trợ lý AI chạy trên máy tính nhà bạn, như Claude Code, Codex, Antigravity, Gemini CLI, Copilot CLI hay Cursor. Trợ lý sẽ kiểm Home Assistant, nói lỗi bằng lời thường, và chỉ sửa mục bạn bấm **Đồng ý**.

**[Tải trợ lý Lumio (.zip)](https://github.com/Felix-Nguyen05/lumio-ha/raw/main/skills/lumio.zip)** · luôn là bản mới nhất · [hướng dẫn từng bước, có hình](https://lumio.felixnguyen.tech/tro-ly-ai/)

Cách nhanh nhất, dán câu này vào trợ lý AI:

```text
Tải https://github.com/Felix-Nguyen05/lumio-ha/raw/main/skills/lumio.zip, giải nén thành thư mục lumio trong thư mục skill của bạn trên máy này, đọc SKILL.md trong đó rồi hỏi tôi muốn làm gì.
```

Muốn tự cài: giải nén, chép thư mục `lumio` vào thư mục skill của trợ lý, mở lại trợ lý rồi gõ `/lumio`.

| Trợ lý | Thư mục skill, tính từ thư mục người dùng |
| --- | --- |
| Claude Code | `.claude/skills` |
| Codex, Gemini CLI, Copilot CLI, Cursor | `.agents/skills` |
| Antigravity | `.gemini/config/skills` |

Gọi bằng `/lumio`, rồi gõ luôn việc cần làm:

| Bạn gõ | Trợ lý làm |
| --- | --- |
| `/lumio` | Hỏi bạn muốn làm gì. Chưa quét nhà thì mời quét toàn bộ trước; quét rồi thì gợi ý việc nên làm tiếp |
| `/lumio quét toàn bộ nhà` | Tìm lỗi, thiết bị mất kết nối, pin yếu. Chỉ xem, không đổi gì |
| `/lumio màn bếp ban đêm sáng quá` | Mở phác thảo độ sáng mới cho màn bếp, bạn đồng ý mới đổi |
| `/lumio thẻ năng lượng trống` | Tìm nguyên nhân rồi đề nghị sửa |
| `/lumio tôi cắm màn vào máy tính rồi, kiểm giúp` | Mở bảng yêu cầu; bạn đồng ý thì xem tình trạng màn qua cáp |

Codex gõ `$lumio`. Trợ lý không có lệnh gạch chéo thì gõ `lumio`. Đang dùng bản 1.0.0 thì cứ cập nhật khi được hỏi, trợ lý sẽ hỏi để bật `/lumio`.

Trợ lý làm được:

- **Kiểm và sửa.** Mỗi lỗi có nút **Đồng ý** và **Từ chối**. Việc khó lùi lại thì sao lưu trước. Sửa xong, Home Assistant có một thông báo ghi việc đã làm.
- **Lumio Panel.** Cài, cập nhật, ghép màn, và tự cập nhật ban đêm vào giờ bạn chọn.
- **Năng lượng.** Chọn cảm biến cho bảng Năng lượng và thẻ trên màn.
- **Thẻ Điện mặt trời.** Sắp ô số và hình ngôi nhà trên thẻ theo ý bạn (ứng dụng 1.2.1).
- **Từng thẻ khác.** Đổi hàng nút, hình công tắc, tên, màu, số lẻ của một thẻ. Chính màn vẽ hình xem thử, bạn đồng ý rồi thẻ mới đổi (ứng dụng 1.2.2).
- **Phòng và tên.** Xếp thiết bị vào phòng, đặt lại tên khó hiểu; tự động hóa cũ vẫn chạy.
- **Giao diện từng phòng.** Vẽ phác thảo từ thiết bị thật của nhà, bạn chọn rồi mới tạo.
- **Chỉnh màn.** Độ sáng, màn chờ, âm lượng, màu, chế độ đơn giản cho người lớn tuổi; xem trước rồi mới đổi.
- **Cắm cáp kiểm màn.** Nối màn với máy tính bằng cáp USB-C. Trợ lý tự cài công cụ ADB của Google nếu thiếu, xem Wi-Fi, nhiệt độ, bộ nhớ, lỗi; chép ảnh, gõ hộ mật khẩu Wi-Fi, khởi động lại màn. Mỗi việc hỏi riêng trong một bảng yêu cầu, và bạn nhập PIN ngay trên màn. Không nạp ROM, không cài hay gỡ ứng dụng.
- **Xem ở đâu tùy bạn.** Phác thảo hiện cạnh cuộc trò chuyện, trong trình duyệt của trợ lý, hoặc trong trình duyệt bạn hay dùng.
- **Hỏi đáp và báo cáo.** Tra hướng dẫn Lumio; lỗi khó thì gói một báo cáo đã che thông tin riêng để bạn xem và tự gửi.

Cần biết trước:

- Máy tính phải ở trong mạng nhà và có Python 3.9 trở lên. Trợ lý chạy trên đám mây không vào được nhà bạn.
- Bạn tự gõ mật khẩu trên trang của Home Assistant. Quyền truy cập nằm trong một tệp trên máy bạn và hết hạn sau 7 ngày; nói "thu hồi quyền truy cập Home Assistant" để xóa ngay.
- Tên thiết bị và lỗi mà trợ lý đọc sẽ đi qua dịch vụ AI bạn đang dùng; phác thảo bạn chọn xem cạnh cuộc trò chuyện cũng nằm ở đó. Trợ lý không gửi gì về Lumio.
- Mỗi ngày một lần, trợ lý xem kho này có bản mới không và hỏi bạn có cho cập nhật không. Nói "đừng hỏi cập nhật nữa" để tắt.
- Đã thử với Claude trên Home Assistant 2026.12.4 và một nhà mẫu. OpenCode, Gemini CLI, Copilot CLI mới thử tới bước nhận skill. Chưa thử Codex, Antigravity, Cursor, VS Code, macOS và Home Assistant OS; trên Windows mới thử phần cắm cáp. Phần cắm cáp đã xem tình trạng và chụp màn trên P1 (4G) Ver 1 thật với ROM 1.2.1. Chép ảnh, gõ hộ, khởi động lại mới thử trong máy ảo. Bước nhập PIN trên màn và V1s thật chưa thử.

## Khắc phục sự cố

- **Không thấy panel.** Kiểm tra Home Assistant và panel có thể kết nối với nhau và mạng cho phép multicast mDNS. Nếu dùng bộ giả lập, kiểm tra tường lửa. Nếu panel dùng WSS vẫn chưa xuất hiện, mở [cấu hình thủ công trong Home Assistant](https://my.home-assistant.io/redirect/config_flow_start/?domain=lumio_panel) hoặc **Cài đặt → Thiết bị & dịch vụ → Thêm tích hợp → Lumio Panel**. Nhập địa chỉ panel và cổng (mặc định **8766**), sau đó nhập mã ghép nối.
- **Mục Sửa chữa ghi Home Assistant có lỗ hổng bảo mật.** Sao lưu, rồi mở **Cài đặt → Hệ thống → Cập nhật** và cập nhật Home Assistant lên 2026.12.2 trở lên. Cập nhật xong, lời nhắc tự mất.
- **Mã không được chấp nhận.** Mở lại **Cài đặt › Kết nối › Ghép nối với Home Assistant** trên panel để lấy mã mới. Nếu Home Assistant yêu cầu xác thực lại, hãy kiểm tra đúng panel trước khi ghép lại.
- **Cập nhật panel thất bại.** Kiểm tra panel đang trực tuyến, có thể kết nối tới Home Assistant và có bản phát hành trên kênh firmware đã chọn. Nếu dùng kho riêng, kiểm tra quyền truy cập kho và quyền của token trên GitHub.

## Quyền riêng tư và phản hồi

**Bạn chọn có chia sẻ hay không.** Panel hỏi lúc thiết lập; không thu gì cho tới khi bạn đồng ý trên panel. Từ Lumio Panel 1.2.1, khi bạn bật *Gửi số liệu sử dụng định kỳ*, Lumio biết cách màn được dùng để cải tiến đúng chỗ:

| Có gửi, là số đếm theo ngày | Không bao giờ gửi |
|---|---|
| Loại trang và mục Cài đặt đã mở | Tên thiết bị, tên phòng, entity ID |
| Loại thẻ đã chạm: đèn, rèm, điều hòa… | Giờ của từng lần bấm hay bật tắt |
| Tính năng đã dùng hoặc bỏ dở, tùy chọn đang bật | Lời nói với trợ lý, hình, âm thanh |
| Lỗi, phiên bản, nhiệt độ, sóng Wi-Fi theo mức | Địa chỉ mạng, tên Wi-Fi, số serial, vị trí |

Số đếm đi từ Home Assistant của bạn tới máy chủ Lumio mỗi ngày một lần. Máy chủ giữ số liệu từng máy 30 ngày, sau đó chỉ còn số tổng của mọi nhà. Người đọc là tác giả và trợ lý AI Claude. Màn đã đồng ý từ trước sẽ được hỏi lại, vì chính sách đã đổi.

Mỗi panel có hai công tắc trên Home Assistant để tắt từng lựa chọn: *Gửi số liệu sử dụng định kỳ* và, với panel mới, *Gửi báo cáo lỗi từng lần*. Khi panel dừng đột ngột, cập nhật lỗi hoặc mất kết nối 30 phút, một mục Sửa chữa (Repairs) mời bạn gửi báo cáo sự cố; trang của từng màn có mục Phản hồi, và có các hành động `send_feedback`, `delete_analytics_data`. Integration không giữ bí mật nào: góp ý bạn gửi đi tới máy chủ Lumio, giữ 90 ngày trong một kho riêng tư. Đọc [chính sách quyền riêng tư](docs/PRIVACY.vi.md).

## Bảo mật và giấy phép

Báo lỗ hổng riêng qua nút **Report a vulnerability** trong thẻ Security của kho. Nếu không thấy nút, hãy xin kênh liên hệ riêng từ người bảo trì và giữ chi tiết lỗ hổng cũng như thông tin xác thực ngoài các issue công khai. [GitHub Security](https://github.com/Felix-Nguyen05/lumio-ha/security) · [Người bảo trì](https://github.com/Felix-Nguyen05)

Phát hành theo giấy phép [Apache-2.0](LICENSE). Xem [NOTICE](NOTICE).

## Tác giả

Lumio Panel do **Felix Nguyễn (Nguyễn Tiến Thành)** tạo ra và duy trì · [felixnguyen.tech](https://felixnguyen.tech/gioi-thieu/) · [@Felix-Nguyen05](https://github.com/Felix-Nguyen05). © 2026 Felix Nguyễn.

Bản sao và bản fork phải giữ tệp [LICENSE](LICENSE), [NOTICE](NOTICE) và dòng ghi công này (Apache-2.0, mục 4). App panel, Lumio Core và ROM Lumio là phần mềm độc quyền, không thuộc giấy phép này. Home Assistant hiện tác giả ở trang thiết bị (nhà sản xuất và liên kết **Truy cập**), ở **Cài đặt › Hệ thống › Sửa chữa › Thông tin hệ thống** và trong chẩn đoán.
