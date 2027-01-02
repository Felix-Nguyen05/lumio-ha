# Nhật ký thay đổi · Changelog

Trợ lý Lumio (`lumio-ha-support`). Bản mới nằm trên cùng. · Newest first.

## 1.3.1 · 2027-01-03

Tiếng Việt

- Nói rõ đời máy nào lên Lumio 1.2.2 qua mạng được. V1s Ver 1 hiện chỉ nạp bằng cáp, mà nạp cáp xóa cài đặt trên màn, nên trợ lý khuyên chờ.
- Báo trước khi bạn cập nhật: lúc phát hành, 1.2.2 mới chạy thử trong máy ảo, chưa chạy trên màn thật.
- Ghi đúng số bản: các phần mới của màn cần tiện ích 0.10.0.

English

- Says which models get Lumio 1.2.2 over the network. V1s Ver 1 installs it by cable only for now, and that erases the settings on the panel, so the assistant suggests waiting.
- Tells you before you update: at its release, 1.2.2 had run on emulators only, not on a real panel.
- Names the right version: the new parts of the panel need integration 0.10.0.

## 1.3.0 · 2027-01-03

Tiếng Việt

- Chỉnh giúp từng thẻ trên màn: hàng nút và thứ tự, phần hiện trên thẻ, hình của công tắc, tên, màu, số lẻ của cảm biến. Hình xem thử do chính màn vẽ; bạn bấm Đồng ý thì thẻ mới đổi, làm được cho nhiều màn một lúc và lùi lại được. Cần ứng dụng Lumio Panel 1.2.2. Mới thử với màn giả.
- Biết nút Gọi giúp của Lumio 1.2.2: bật ở đâu, ai nhận tin, khi nào không báo được.
- Biết mục Hiện pin của máy và ba cảm biến pin trong Home Assistant: bật ở đâu, vì sao mất, khi nào số không đúng.
- Biết từ Lumio 1.2.2, chạm thẻ ổ cắm hay công tắc là bật tắt: cách đổi lại để mở trang lớn, và cách giữ cho tủ lạnh, router không bị tắt vì chạm nhầm.
- Biết chế độ Trò chuyện trực tiếp với Gemini Live của Lumio 1.2.2: ba điều cần nói trước khi bật, bật tắt ở đâu, chọn giọng, giới hạn thời gian, và làm gì khi màn báo hết lượt.
- Biết ADB qua Wi-Fi của Lumio 1.2.2: khi nào mới nên mở, tự tắt lúc nào, làm gì khi màn hỏi về một máy tính lạ. Màn vừa cắm cáp vừa nối Wi-Fi thì trợ lý chọn đường cáp.
- Biết chương trình Beta của Lumio 1.2.2: màn tham gia tự cài ROM mới ban đêm, hoãn hay rời chương trình thế nào.
- Biết phần camera của màn trong Lumio 1.2.2: độ sáng Tự động hay Chỉnh tay, ảnh bị ngược, màn không tự sáng khi phòng tối.
- Biết lỗi màn rớt khỏi Home Assistant khoảng 30 phút một lần khi loa Bluetooth đã ghép mà đang tắt: cách nhận ra, cách tránh ở 1.2.1.
- Cắm cáp: nhận ra màn vừa bật lại sau khi đồng hồ mất nguồn, và gợi ý riêng cho máy có pin, máy không pin. Trước đây lúc đó trợ lý báo 0 lần bật và bỏ sót lỗi ứng dụng, vì nhật ký của màn mất ngày giờ.

English

- Changes single tiles of a panel for you: controls and their order, what the tile shows, the picture of a switch, name, colour, decimals of a sensor. The panel itself draws the preview; the tile changes only after you press Agree, on several panels at once if you like, and it can be taken back. Needs the Lumio Panel app 1.2.2. Tried with a simulated panel so far.
- Knows Show the panel battery and its three sensors in Home Assistant: where to turn it on, why they are gone, and when the level is wrong.
- Knows the Call for help button of Lumio 1.2.2: where to turn it on, who is told, and when nobody can be.
- Knows that from Lumio 1.2.2 a tap on a plug or switch tile turns it on or off: how to make it open the large page again, and how to keep a stray tap from turning off a fridge or a router.
- Knows Live conversation with Gemini Live in Lumio 1.2.2: three things to say before it is turned on, where to turn it on and off, voices, time limits, and what to do when the key has no requests left.
- Knows ADB over Wi-Fi in Lumio 1.2.2: when it is worth opening, when it closes by itself, and what to do when the panel asks about a computer you do not know. A panel on the cable and on Wi-Fi at once is reached over the cable.
- Knows the Beta program of Lumio 1.2.2: panels in it install a new ROM at night by themselves; how to put that off or leave.
- Knows the camera of the panel in Lumio 1.2.2: brightness Auto or Manual, pictures that are upside down, a panel that does not light up in a dark room.
- Knows why a panel may leave Home Assistant about every 30 minutes while its paired Bluetooth speaker is switched off: how to tell, and what to do on 1.2.1.
- Cable: notices that the panel started again after its clock had lost power, with advice of its own for panels with and without a battery. Until now it reported 0 starts then and missed app errors, because the panel's log had lost its dates.

## 1.2.1 · 2027-01-02

Tiếng Việt

- Cắm cáp: màn P1 (4G) hiện đúng phần trăm pin, trước đây để trống.
- Phần cắm cáp đã chạy với màn P1 (4G) Ver 1 thật trên Windows 11: xem tình trạng và chụp màn. Chưa thử với V1s thật, macOS, bước nhập PIN trên màn.

English

- Cable: a P1 (4G) panel shows its battery level, which was empty before.
- The cable part has run with a real P1 (4G) Ver 1 panel on Windows 11: reading its state and taking a picture of the screen. Not tried yet: a real V1s, macOS, entering the PIN on the panel.

## 1.2.0 · 2027-01-01

Tiếng Việt

- Cắm màn Lumio vào máy tính bằng cáp USB-C: trợ lý tự cài công cụ ADB của Google nếu máy thiếu, xem màn có ổn không, chụp màn hình, chép ảnh gia đình, gõ hộ mật khẩu Wi-Fi bằng bàn phím máy tính, mở lại ứng dụng hoặc khởi động lại màn. Mọi việc nằm trong một bảng yêu cầu ghi rõ đổi gì, lùi lại thế nào; bạn bấm Đồng ý từng mục và nhập PIN ngay trên màn. Mới thử trên Linux với ROM 1.2.0 trong máy ảo; màn thật, Windows, macOS chưa thử trọn đường.

English

- Plug a Lumio panel into your computer with a USB-C cable: the assistant installs Google's ADB tools if they are missing, tells how the panel is, takes a picture of the screen, copies family pictures, types a long Wi-Fi password from your keyboard, and restarts the app or the panel. One request page states what every step changes and how to take it back; you agree to each step and enter the PIN on the panel itself. Tried on Linux with firmware 1.2.0 in an emulator so far; a real panel, Windows and macOS are not tried from start to end yet.

## 1.1.0 · 2027-01-01

Tiếng Việt

- Gọi bằng `/lumio` rồi gõ việc cần làm, trợ lý làm luôn. Chỉ gõ `/lumio` thì trợ lý hỏi bạn muốn làm gì: chưa quét nhà thì mời quét toàn bộ trước, quét rồi thì gợi ý việc nên làm tiếp. Codex gõ `$lumio`; AI không có lệnh gạch chéo thì gõ `lumio`. Đang dùng bản 1.0.0 thì trợ lý hỏi để bật cách gọi này.
- Kho kiến thức theo tiện ích 0.9.0: báo khói, gas, rò nước tới khi bấm Đã biết, hẹn giờ bằng giọng nói, thông báo cho cả nhà, một hay nhiều biến tần Luxpower, thẻ Điện mặt trời tự sắp, thiết bị Tuya trong mạng nhà, loa Bluetooth, tự kiểm tra máy và chụp màn hình.
- Sắp giúp các ô số trên thẻ Điện mặt trời: xem ô nào thiếu cảm biến, vẽ phác thảo với số thật của nhà, khách bấm Đồng ý thì màn mới đổi, lùi lại được. Chọn luôn hình ngôi nhà giống nhà bạn: kiểu nhà, tấm pin, tủ pin, xe điện, ngày đêm, tông màu, màu tường và mái; đường điện chạy kiểu gì, nhanh chậm, dày mảnh, màu nào. Kèm trang hướng dẫn riêng.
- Xem phác thảo và tổng kết ở nơi bạn chọn: ngay cạnh cuộc trò chuyện, trong trình duyệt của trợ lý AI, hoặc trong trình duyệt bạn hay dùng. AI không có Artifacts, như Codex, thì xem trong trình duyệt. Mới thử với Claude; các AI khác làm theo tài liệu của hãng, chưa thử.
- Xếp thiết bị vào phòng và đặt lại tên khó hiểu trên một sơ đồ các phòng. Mã thực thể giữ nguyên nên tự động hóa cũ vẫn chạy.
- Chỉnh màn Lumio: độ sáng, màn chờ, đồng hồ, âm lượng, màu, chế độ đơn giản cho người lớn tuổi. Có bốn mẫu sẵn và hình xem trước.
- Mở thẳng trình sắp thẻ Điện mặt trời trong Home Assistant cho ai thích tự kéo thả.
- Chọn đúng cảm biến năng lượng khi màn Lumio đọc thẳng biến tần.

English

- Call it with `/lumio` and what you need, and it starts right away. `/lumio` alone asks what you would like to do: a look at the whole home first, and after that ideas from the last look. Type `$lumio` in Codex, or just `lumio` where there are no slash commands. Coming from 1.0.0, it asks before it turns this on.
- Knows Lumio Panel 0.9.0: smoke, gas and water alerts until somebody presses I know, timers by voice, telling everybody at home, one or more Luxpower inverters, a Solar tile you arrange yourself, Tuya devices inside the home network, a Bluetooth speaker, the self test and the picture of the screen.
- Arranges the numbers of the Solar tile for you: tells which ones lack a sensor, sketches the tile with the readings of your home, changes the panel only after you press Agree, and can take it back. You can also choose a house that looks like yours: its type, solar panels, battery box, electric car, day or night, tone, colours of walls and roof; and how the power lines move, their speed, thickness and colours. With its own guide.
- Shows sketches and the summary where you choose: beside the chat, in the browser of the AI assistant, or in the browser you always use. Assistants without Artifacts, such as Codex, use a browser. Tried with Claude so far; the others follow their makers' documentation and are not tried yet.
- Puts devices into rooms and replaces unclear names on a map of your rooms. Entity ids stay, so your automations keep working.
- Sets up a Lumio panel: brightness, screensaver, clock, volume, colours, simple mode for grandparents. With four ready-made sets and a preview.
- Opens the Solar tile editor in Home Assistant for those who like to drag things themselves.
- Picks the right energy sensors when a Lumio panel reads the inverter itself.

## 1.0.0 · 2027-01-01

Tiếng Việt

- Bản đầu tiên: kiểm và sửa lỗi Home Assistant với từng mục bạn đồng ý, cài và cập nhật Lumio Panel, nối thẻ năng lượng, phác thảo giao diện từng phòng, trả lời câu hỏi, trang tổng kết, gói báo cáo lỗi.

English

- First release: check and fix Home Assistant with your consent for every item, install and update Lumio Panel, connect the energy cards, sketch the dashboard room by room, answer questions, a summary page, and a problem report.
