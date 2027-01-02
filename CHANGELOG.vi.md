# Nhật ký thay đổi

Ghi các thay đổi người dùng thấy được của Lumio Panel cho Home Assistant. Bản tiếng Anh: [CHANGELOG.md](CHANGELOG.md).

## [Chưa phát hành]

## [0.10.0] - 2027-01-03

### Thêm mới

- **Nút Gọi giúp trên màn.** Giữ nút đỏ 2 giây thì các màn khác kêu và điện thoại nhận tin lặp lại, tới khi có người bấm Đã biết. Người gọi thấy lời gọi đã gửi tới bao nhiêu màn, bao nhiêu điện thoại và ai đã nhận; không báo được cho ai thì chính màn đó kêu to. Nút tắt sẵn, bật trên từng màn ở Cài đặt › Kết nối › Gọi thoại, gọi giúp. Nút chỉ báo cho người nhà, không gọi cấp cứu. Cần Lumio Panel 1.2.2.
- **Tùy chỉnh được mọi thẻ, không chỉ thẻ Điện mặt trời.** Ở trang Thiết bị, mở một thiết bị hoặc chạm một thẻ ở cột *Trên màn*, rồi bấm *Tùy chỉnh thẻ này*: chọn hàng nút của điều hòa, đèn, quạt và kéo để đổi thứ tự, ẩn phần không cần, cho công tắc mang hình thiết bị đang cắm vào nó, đặt tên và màu riêng trên màn này. Hình thẻ lúc chọn do chính màn vẽ, bấm *Xong* là thẻ trên màn đổi ngay. Dùng được trên máy tính, điện thoại và ngay trên màn. Thẻ đang báo động thì luôn hiện đủ. Cần app Lumio Panel 1.2.2. Trong tự động hóa dùng hành động **Tùy chỉnh thẻ** (`lumio_panel.set_card_look`).
- **Độ sáng camera của màn: Tự động hoặc Chỉnh tay.** Để Tự động thì camera tự lấy thêm sáng khi phòng tối, nên dễ nhận ra người tới gần hơn; Chỉnh tay thì chọn một trong năm mức. Đổi ở trang của màn, mục Màn hình › Camera và cảm biến, hoặc ngay trên màn, hai nơi luôn giống nhau. Camera không có đèn hồng ngoại nên phòng tối đen hẳn thì không thấy được. Cần app Lumio Panel 1.2.2; mức Sáng nhất cần cả ROM 1.2.2.
- **Mức pin và trạng thái sạc của màn còn gắn pin.** Bật *Hiện pin của máy* trên màn, ở Cài đặt › Máy và cập nhật › Nguồn và nhiệt, thì Home Assistant có phần trăm pin, trạng thái pin (đang sạc, đã đầy, cắm điện không sạc, đang dùng pin) và cảm biến đang sạc, dùng được trong tự động hóa. Trang Màn Lumio và trang của từng màn cũng hiện. Tắt trên màn thì các cảm biến này mất khỏi Home Assistant; Home Assistant không bật được mục này, vì muốn bật phải đọc cảnh báo cháy nổ của pin và nhập mã PIN trên màn. Máy đã thay pin bằng mạch cấp nguồn thì đừng bật, số sẽ không đúng. Cần app Lumio Panel 1.2.2.
- **Trò chuyện trực tiếp với Gemini Live.** Trợ lý có thêm một chế độ: nói qua lại liên tục như gọi điện, trả lời gần như ngay, chạm màn để ngắt lời, vẫn bật đèn, mở nhạc như thường. Một công tắc đổi chế độ, có ở trang của màn, trong Cài đặt của màn và ở bảng kéo xuống; đổi chỗ nào thì chỗ kia đổi theo. Chọn giọng riêng cho chế độ này trong 30 giọng, hoặc theo giọng trợ lý. Tắt sẵn. Lần bật đầu có hộp hỏi: tiếng nói được gửi tới Google, tính tiền vào khóa Google của bạn, chỉ dành cho người từ 18 tuổi. Mỗi cuộc tối đa 5 phút, cả nhà 30 phút mỗi ngày; không nối được Google thì trợ lý thường trả lời thay. Chưa thử rộng trên nhiều nhà. Cần app Lumio Panel 1.2.2.
- **Gõ câu gọi của riêng bạn,** khi Home Assistant có bộ nghe Alkove qua tích hợp Wyoming. Chưa có bộ nghe này thì vẫn chọn câu trong danh sách như trước.

### Thay đổi

- **Chạm vào thẻ ổ cắm, công tắc trên màn là bật tắt ngay,** không bung trang toàn màn hình nữa. Muốn mở to như trước thì bật lại cho cả nhóm ở trang của màn, mục Giao diện › Màn chính, hoặc cho từng thẻ ở trang Thiết bị; nên làm vậy với tủ lạnh, router hay thứ không được tắt nhầm. Công tắc mang tên cổng, cửa cuốn vẫn phải giữ nút trên thẻ 1 giây. Cần app Lumio Panel 1.2.2.
- **Trang của Lumio dùng cùng phông chữ với màn.** Trang chủ, Phòng, Màn Lumio và Thiết bị dùng Be Vietnam Pro, có sẵn trong tiện ích và tải từ chính Home Assistant nhà bạn. Thẻ bạn đặt trong bảng riêng vẫn theo phông của Home Assistant. Logo của tiện ích theo bộ nhận diện Lumio hiện nay.
- **Tiếng Việt gọi máy là "màn".** Trước đây chỗ ghi "panel", chỗ ghi "màn". Mã thực thể, mã hành động và tự động hóa của bạn không đổi.
- **Trên điện thoại, nút ở mục Việc cần làm không còn ép chữ bên cạnh thành nhiều hàng.**

### Đã sửa

- **Khởi động lại cả màn từ Home Assistant nay chạy được.** Nút *Khởi động lại máy* và hành động `lumio_panel.reboot` có từ trước nhưng màn luôn trả lời không hỗ trợ. Màn lên lại sau khoảng một phút. Màn từ chối, kèm lý do, trong 5 phút đầu sau khi bật, khi đang cài bản cập nhật và khi đang báo động, nên tự động hóa không làm màn khởi động lại mãi được. Cần app Lumio Panel 1.2.2 trên màn; màn cũ hơn thì nút mờ đi.
- **Ảnh từ camera của màn nằm ngang và đúng chiều.** Trước đây ảnh bị lộn ngược. Bật *Lật màn hình 180°* thì ảnh tự lật theo. Nếu bạn từng xoay ảnh này trong Double Take, CompreFace hay thẻ dashboard thì bỏ phần xoay đó. Cần app Lumio Panel 1.2.2 trên màn.
- **Loa của màn giữ trạng thái đang phát cho tới hết bài.** Trước đây bài nào dài hơn hai phút cũng bị ghi là nghỉ sau hai phút.
- **Nhạc chạy tiếp sau một thông báo vẫn được ghi là đang phát.** Trước đây từ lúc đó Home Assistant ghi loa là nghỉ. Cần app Lumio Panel 1.2.2 trên màn.

## [0.9.0] - 2027-01-01

### Thêm mới

- **Báo khói, gas, khí CO và rò nước lặp lại tới khi có người bấm Đã biết.** Mọi màn Lumio sáng lên và kêu, kể cả đang ở màn chờ hay trong giờ im lặng; điện thoại dùng app Home Assistant nhận tin lại nhiều lần, có nút Đã biết. Bấm ở một chỗ là cả nhà ngừng báo. Trang Nhà hiện thẻ báo động có cùng nút đó. Chọn cảm biến, điện thoại và bấm thử ở trang Màn Lumio, mục Báo khói, gas, rò nước. Mặc định bật với mọi cảm biến khói, gas, CO, nước trong nhà, trừ cảm biến mưa và tưới cây. Màn cần app Lumio Panel 1.2.1; app cũ hơn vẫn hiện một thông báo đỏ.
- **Hẹn giờ bằng giọng nói.** Nói "hẹn giờ 10 phút", "hẹn giờ một tiếng rưỡi" hay "nhắc tôi sau nửa tiếng" với màn nào thì màn đó đếm ngược và kêu khi hết giờ, kể cả khi đang mất kết nối Home Assistant. Nói "thêm 5 phút", "còn bao lâu", "hủy hẹn giờ" cũng được. Chạm vào đồng hồ đếm ngược ở cạnh dưới màn chính để tạm dừng hoặc hủy. Mỗi màn có thêm thực thể Hẹn giờ cho tự động hóa. Khởi động lại Home Assistant hay màn đều không mất. Cần app Lumio Panel 1.2.1 và Home Assistant 2026.12 trở lên.
- **Thông báo cho cả nhà.** Nói "thông báo cả nhà xuống ăn cơm" hay "nhắn cho phòng bếp là tôi về muộn" với một màn, các màn kia hiện câu đó bằng chữ lớn và đọc to. Trợ lý Gemini cũng nhắn giúp được. Loa trợ lý của hãng khác, nếu đọc được thông báo, cũng đọc câu này. Trong tự động hóa dùng hành động **Thông báo cho cả nhà**, ví dụ khi máy giặt xong. Cần ứng dụng 1.2.0 trở lên để hiện chữ lớn.
- **Thực thể Trợ lý cho mỗi màn** cho biết trợ lý đang chờ, đang nghe, đang xử lý hay đang trả lời, để dùng trong tự động hóa như giảm tiếng tivi lúc có người nói với màn.
- **Đủ số của biến tần điện mặt trời, từ màn Lumio đọc thẳng biến tần (thử nghiệm).** Nhập biến tần Luxpower trên màn, Home Assistant tự có một thiết bị cho nó: công suất, mức pin, điện áp, dòng sạc và xả, điện năng hôm nay và tổng, nhiệt độ, trạng thái, mã lỗi. Nhà có nhiều biến tần thì nhập từng cái, tối đa 10: mỗi cái là một thiết bị riêng, thẻ năng lượng trên màn hiện tổng cả nhà. Dùng được trong bảng Năng lượng của Home Assistant. Lumio chưa chạy thử với biến tần thật, nên hãy so số với màn của biến tần. Cần Lumio Panel 1.2.1 trở lên.
- **Điện áp và dòng của pin lưu trữ, cho thẻ Điện mặt trời bạn tự sắp.** Trên màn, sửa thẻ Điện mặt trời, chọn *Tùy chỉnh* rồi kéo vào các số bạn muốn: phần trăm pin, điện áp, dòng xả, công suất, số kWh hôm nay và các số khác. Home Assistant tự tìm hai cảm biến này trên thiết bị của pin; không thấy hoặc lấy nhầm thì chọn ở Cấu hình › Cảm biến năng lượng, kể cả khi bạn dùng bảng Năng lượng. Cần Lumio Panel 1.2.1 trở lên.
- **Tùy chỉnh thẻ Điện mặt trời ngay trong Home Assistant.** Ở trang Thiết bị, chạm thẻ Điện mặt trời rồi bấm *Tùy chỉnh thẻ này*. Kéo thả các ô số, đổi cỡ thẻ, chọn mẫu có sẵn, kiểu nhà, chi tiết nhà, kiểu đường điện và màu sắc; hình thẻ bên cạnh hiện đúng như trên màn, với số đang chạy của nhà bạn. Dùng được bằng chuột, ngón tay hoặc bàn phím, có Hoàn tác. Cần Lumio Panel 1.2.1 trở lên.
- **Ngôi nhà của riêng bạn trên thẻ Điện mặt trời.** Trên màn, mục *Tùy chỉnh* cho chọn một trong tám kiểu nhà và những gì có quanh nhà: tấm pin, tủ pin, cột điện, xe điện, đường điện, ngày hay đêm, tông màu, rồi đặt cạnh các số bạn muốn xem. Tường và mái sơn được theo màu nhà bạn. Ánh sáng chạy trên đường điện theo đúng chiều dòng điện, công suất lớn thì chạy nhanh; chọn được kiểu chạy, tốc độ, độ dày, màu, hoặc cho đứng yên. Cần Lumio Panel 1.2.1 trở lên.
- **Biết màn có ổn không, từng phần một.** Người đứng trước màn chạy bài tự kiểm tra trong Cài đặt › Máy và cập nhật › Thông tin máy. Bài này mất chưa đầy một phút, thử cảm ứng, loa, micro, camera, Wi-Fi, Home Assistant, nguồn điện và nhiệt độ. Home Assistant hiện kết quả ở trang của màn, mục Máy và cập nhật › Kiểm tra máy, và ở một cảm biến chẩn đoán. Tiếng và hình của bài kiểm không lưu, không gửi đi. Cần app Lumio Panel 1.2.1.
- **Chụp màn hình của panel** để gửi kèm khi báo lỗi. Quản trị viên bấm nút ở cùng trang đó. Màn nhập PIN, mã ghép và ô mật khẩu bị che trước khi ảnh rời panel, và panel báo cho người đứng trước biết. Home Assistant chỉ giữ ảnh gần nhất trong bộ nhớ. Cần app Lumio Panel 1.2.1.
- **Thiết bị Tuya chạy ngay trong mạng nhà (thử nghiệm).** Đèn, công tắc, ổ cắm, rèm, cửa cuốn, điều hòa và cảm biến Tuya nhận lệnh thẳng từ Home Assistant, không qua máy chủ Tuya và không cần cài thêm tiện ích nào. Mở **Thêm thiết bị** ở mục Lumio Panel, chọn **Thiết bị Tuya trong nhà**, rồi quét một mã bằng app Smart Life hoặc Tuya Smart. Internet chỉ cần lúc đó, và khi bạn mua thêm hoặc ghép lại thiết bị. Thiết bị hiện trên dashboard và trên màn như mọi thiết bị khác trong nhà. Với app Lumio Panel 1.2.1, bạn làm được ngay trên màn, ở **Cài đặt › Thiết bị trong nhà › Thiết bị Tuya**: quét mã, xem thiết bị nào không trả lời, đổi tên, chọn phòng. Không thêm tài khoản thì không có gì chạy. Camera, khóa cửa, điều khiển hồng ngoại và cảm biến Wi-Fi chạy pin vẫn dùng app Tuya. Phần này mới chạy với thiết bị giả lập, chưa thử đủ thiết bị thật.
- **Giúp Lumio biết tính năng nào được dùng, chỉ khi bạn đồng ý.** Bật *Gửi số liệu sử dụng định kỳ* thì Home Assistant gửi tới máy chủ Lumio, mỗi ngày một lần, số đếm theo loại: trang nào mở, loại thẻ nào chạm, tính năng nào dùng hoặc bỏ dở, tùy chọn nào đang bật. Không gửi tên thiết bị, tên phòng, giờ bấm hay lời nói. Chính sách riêng tư có phiên bản 2, nên màn đã đồng ý từ trước được hỏi lại; chưa đồng ý lại thì không gửi gì, và số liệu cũ chưa gửi bị xóa. Cần Lumio Panel 1.2.1 trở lên.
- **Nhắc khi Home Assistant đang chạy bản có lỗ hổng bảo mật.** Các bản trước 2026.12.2 có lỗ hổng nghiêm trọng. Mục Sửa chữa của Home Assistant hiện lời nhắc và chỗ cập nhật, cập nhật xong thì tự mất. Ứng dụng Lumio Panel 1.2.1 cũng nhắc trên màn, mỗi tuần một lần.
- **Trang Hướng dẫn thêm ba việc có ảnh:** nối biến tần điện mặt trời, thêm thiết bị Tuya, kiểm tra máy khi nghi hỏng.

### Đã sửa

- **Vài câu nói có chữ "cho" nay được hiểu,** như "gọi cho phòng bếp". Trước đây các tệp câu lệnh của Lumio đè lên nhau nên Home Assistant bỏ mất một phần.
- **Bảng Lumio không mời cài bản tiện ích cũ hơn bản đang chạy.** Trước đây khi bản mới được chép thẳng vào Home Assistant, trang Màn Lumio vẫn mời bản mà Marketplace biết.
- **Thẻ quạt trên bảng điều khiển chỉ quay cánh.** Trước đây cả hình quạt xoay, chân đế bay vòng quanh cánh. Quạt trần nay có hình riêng, nhìn từ dưới lên: nhận theo biểu tượng `ceiling-fan` trong Home Assistant hoặc theo tên, như "Quạt trần phòng khách".
- **Góp ý và báo cáo lỗi bạn bấm Gửi nay tới được Lumio.** Trước đây chỗ nhận chưa chạy, nên báo cáo nằm lại trong hộp thư đi.
- Bản tiếng Anh của trang từng màn gọi ba nhóm cài đặt đúng như trên màn: Look, Connections, Panel and updates.
- Một mục số liệu lạ không còn làm mất cả ngày số liệu hay cả báo cáo lỗi của màn.

## [0.8.1] - 2027-01-01

### Đã sửa

- **Màn không còn bị đòi ghép lại khi địa chỉ mạng của nó chuyển sang màn khác.** Nhà có hai màn, router có thể đưa địa chỉ cũ của màn này cho màn kia. Trước đây Home Assistant gọi nhầm rồi báo màn cũ cần ghép lại, mọi thực thể của nó mất tới khi khởi động lại Home Assistant. Nay Home Assistant chờ, tự tìm ra địa chỉ mới và nối lại.
- Mục đang báo lỗi cũng tự nạp lại khi Home Assistant thấy màn ở địa chỉ mới, và lời đòi ghép lại tự mất.
- Mục **Sao lưu** gọi tên hai màn trùng tên bằng phòng hoặc số thứ tự, giống phần còn lại của trang.
- Màn chưa có bản lưu nào thì trang cho biết bản đầu tiên tự có khoảng 10 phút sau khi màn kết nối.

## [0.8.0] - 2027-01-01

### Thêm mới

- **Sao lưu từng màn, để đổi máy hoặc đổi Home Assistant.** Home Assistant nay tự giữ bản lưu cài đặt và cách xếp thẻ của mỗi màn, mỗi ngày và sau mỗi lần sửa. Khi máy hỏng, ghép máy mới rồi chọn máy cũ trong danh sách, máy mới nhận lại cài đặt và cách xếp thẻ của máy cũ trong khoảng một phút.
- **Chuyển sang Home Assistant khác:** ở trang Màn Lumio, mục **Sao lưu**, bấm **Tải tệp về**, rồi mở tệp đó ở cùng trang bên Home Assistant kia. Lumio tìm lại thiết bị của bạn kể cả khi mã thực thể đã khác: dò theo chính thiết bị trước, rồi tới tên và phòng. Bước xem trước cho biết thiết bị nào nhận ra, thiết bị nào cần xem lại, thiết bị nào chưa thấy; bạn chọn thiết bị khác hoặc bỏ thẻ rồi mới khôi phục. Thiết bị chưa thấy vẫn được giữ chỗ. Bấm **Hoàn tác** để đưa màn về như cũ.
- Trong tệp có tên thiết bị và tên phòng. Không có mã PIN, mật khẩu Wi-Fi, mã truy cập hay khóa của trợ lý. Ảnh thêm ngay trên màn không kèm theo. Những mục cần bạn đồng ý, như câu gọi trợ lý, không tự bật khi khôi phục. Dành cho quản trị viên. Dùng được với Lumio Panel 1.1 trở lên; bản 1.2.1 lưu thêm vài cài đặt.
- **Thêm được nhiều loại thẻ hơn cho màn Lumio.** Máy cắt cỏ, còi, nút bấm, danh sách lựa chọn, ô số, hẹn giờ, người trong nhà, lịch, việc cần làm, chuông cửa và cảm biến loại nào cũng được, từ trang Thiết bị. Chỉ máy cắt cỏ và còi tự lên màn; các loại còn lại hiện ở chỗ bạn đặt. Cần Lumio Panel 1.2.1 trở lên.
- **Chọn giọng trợ lý trong một danh sách, nghe thử rồi mới chọn.** Trang của từng màn, mục Âm thanh, có mọi giọng mà Home Assistant đọc được bằng ngôn ngữ của trợ lý: Piper, các giọng Gemini, Google Cloud, Google Dịch và bộ đọc giọng khác bạn đã cài. Bấm **Nghe** để nghe ngay trên điện thoại hay máy tính, lọc giọng nữ hoặc giọng nam, chạm để chọn. **Tự động** vẫn là mặc định và dùng giọng nhanh nhất đang có; giọng Gemini tự nhiên hơn nhưng mỗi câu trả lời chậm thêm vài giây và tính vào hạn mức của khóa Google.
- Danh sách này cũng có trong phần cấu hình của màn, và ngay trên màn từ Lumio Panel 1.2.1. Đổi giọng ở nơi nào, kể cả trang Assist của Home Assistant, thì các nơi kia đổi theo. Tự động hóa dùng trường `reader` của `lumio_panel.configure_voice`; các trường cũ vẫn dùng được.
- **Chọn thẻ nào chạm vào thì mở toàn màn hình.** Tắt cho cả nhóm Ổ cắm, công tắc hay nhóm khác ở trang của màn, mục Giao diện › Màn chính; hoặc chọn từng thẻ ở trang Thiết bị và mục Thẻ thiết bị, cùng chỗ đổi cỡ và sắp xếp. Thẻ đã tắt thì chạm nhầm không mở gì và không bật tắt thiết bị, các nút trên thẻ vẫn dùng được. Đổi trên máy hay trong Home Assistant thì bên kia theo ngay. Mặc định mọi thẻ vẫn mở như cũ. Có thêm hành động `lumio_panel.set_card_tap`. Dành cho quản trị viên. Cần Lumio Panel 1.2.1 trở lên.
- **Cập nhật tiện ích và khởi động lại Home Assistant ngay trên màn.** Cài đặt › Máy và cập nhật › Cập nhật hiện phiên bản tiện ích đang chạy và bản mới nhất. Cả hai nút đều hỏi mã PIN và hỏi lại trước khi làm; cập nhật xong màn không tự khởi động lại Home Assistant. Cần Lumio Panel 1.2.1 trở lên, và tiện ích phải được cài từ Marketplace hoặc HACS.
- **Gọi sang phòng khác từ màn Lumio.** Nói chuyện giữa hai màn qua chính Home Assistant của bạn: tiếng chỉ được chuyển đi, không lưu lại và không ra khỏi nhà. Gọi từ bảng kéo xuống của màn, từ thẻ mới **Gọi phòng**, hoặc nói với trợ lý "gọi phòng bếp". Màn bên kia đổ chuông và micro của nó chỉ mở sau khi có người bấm **Nghe**. Mỗi lúc một bên nói để hai màn gần nhau không hú; giữ nút để được nói trước. Muốn tắt bằng giọng nói thì đọc câu gọi trợ lý rồi nói "tắt cuộc gọi". Mặc định tắt, bật ở Cài đặt › Kết nối trên cả hai màn. Cả hai màn cần Lumio Panel 1.2.1 trở lên.
- **Xem bản ROM mới có gì trước khi cập nhật.** Mục cập nhật ROM trong Home Assistant nay có đường dẫn tới trang của bản đó.

### Thay đổi

- Trong phần cấu hình của màn, một ô **Giọng trợ lý** thay cho hai ô **Giọng đọc** (nhanh hay tự nhiên) và **Giọng Gemini**. Lựa chọn cũ của bạn được giữ.
- Cảm biến, người, lịch và hẹn giờ trên các trang của Lumio có biểu tượng và chữ giống thẻ trên màn.

### Đã sửa

- **Màn chính tự xếp không còn thẻ bị cắt ở mép màn.** Thẻ rộng như đèn, rèm, camera nay đứng trước thẻ nhỏ. Màn chính bạn tự xếp giữ nguyên.
- **Hộp thoại trong bảng Lumio không còn tự đóng** khi có phòng, thiết bị hay thực thể thay đổi trong Home Assistant. Trước đây cả bảng tải lại sau mỗi thay đổi như vậy, nên việc chép cài đặt hoặc cập nhật lần lượt nhiều màn có thể dừng giữa chừng.

## [0.7.0] - 2027-01-01

### Thêm mới

- **Mỗi màn có một trang quản lý riêng.** Hình của màn ở bên trái, sáu nhóm cài đặt cùng tên và cùng thứ tự với Cài đặt trên máy: Giao diện, Màn hình, Âm thanh, Kết nối, Hệ thống, Máy và cập nhật. Kiểu màn chính, chủ đề, màu, hình nền, màn chờ, chế độ camera và chiều treo chọn bằng hình. Có ô tìm cài đặt, gõ không dấu cũng được, và bốn ô cho biết ngay Wi-Fi, nguồn điện, nhiệt độ, bản mới. Dùng được trên điện thoại. Mở từ trang Màn Lumio, hoặc bấm **Truy cập** ở trang thiết bị của Home Assistant, kể cả khi chưa thêm bảng Lumio.
- **Thêm ảnh nền màn chính ngay trên trang đó,** chọn ảnh từ điện thoại hay máy tính.
- **Chép cài đặt của một màn sang các màn khác.** Ở trang Màn Lumio, bấm **Chép sang…**, chọn màn nhận và phần cần chép: bố cục, màu chủ đề, màn chờ, hình nền. Có bước xem trước, cho biết phần nào sẽ đổi rồi mới chép. Tên, phòng, âm lượng, mã PIN, Wi-Fi và ngôn ngữ của màn nhận giữ nguyên. Bấm **Hoàn tác** để đưa màn về như cũ trong 7 ngày; ảnh thêm ngay trên màn chỉ bị xóa khi bạn đồng ý và không lấy lại được. Có thêm hai hành động `lumio_panel.copy_settings` và `lumio_panel.undo_copy`. Dùng được với ứng dụng Lumio Panel đang có, không cần cập nhật màn.
- **Nhắn chữ giữa các màn.** Gõ một câu trên màn này, chữ hiện lớn giữa màn khác tới khi có người chạm **Đã xem** hoặc **Trả lời**. Nhắn một màn, vài màn hay cả nhà; trang Màn Lumio cũng nhắn được như vậy. Người nhận thấy tên màn hoặc tên người gửi. Giờ yên lặng thì tin chờ, không kêu. Lumio không lưu nội dung tin và không gửi ra ngoài nhà. Màn nhận cần Lumio Panel 1.2.0 trở lên; màn cũ hơn nhận như thông báo thường.
- **Đổi theme và bộ tiếng cho cả nhà từ trang Màn Lumio.** Mục Áp dụng cho mọi màn cho biết các màn đang dùng theme và bộ tiếng nào; bấm **Đổi** thì Kho giao diện mở đúng thẻ với mọi màn được đánh dấu sẵn. Dành cho quản trị viên.
- **Chế độ bảo trì cho màn Lumio.** Ở trang Màn Lumio, bấm **Bảo trì**, ghi lý do và dự kiến bao lâu. Màn chỉ còn hiện trang Đang bảo trì, không ai bấm nhầm trong lúc sửa chữa. Báo khói, gas, rò nước, báo động và chuông cửa vẫn hiện. Tắt ngay tại đó, hoặc bằng mã PIN Cài đặt trên màn, kể cả khi mất Home Assistant. Bật hay tắt đều không gửi lệnh nào tới thiết bị trong nhà. Để dùng trong tự động hóa có công tắc **Chế độ bảo trì** và hành động `lumio_panel.set_maintenance`. Dành cho quản trị viên. Cần Lumio Panel 1.2.0 trở lên.
- **Ghép xong, trả lời hai câu là dùng được.** Hộp thoại hỏi tiếp phòng đặt panel và trợ lý giọng nói, rồi liệt kê phần nào đã chạy, phần nào còn thiếu, có nút thử trợ lý. Mở lại lúc nào cũng được bằng **Cài nhanh và kiểm tra** trong cấu hình của panel.
- **Trợ lý giọng nói tự cài.** Dán khóa Google AI Studio và chọn có trả lời khi gọi "Okay Nabu" hay không. Trên Home Assistant OS, Lumio tự cài openWakeWord và Piper từ kho ứng dụng chính thức rồi nối vào; nơi khác thì chỉ rõ cần chạy gì. Với Lumio Panel 1.2.0 trở lên, không còn công tắc nào phải bật trên máy. Micro chỉ luôn mở khi bạn tự bật mục đó.
- **Trợ lý trả lời nhanh hơn.** Lời bạn nói được gửi tới Google ngay ở quãng nghỉ cuối câu, không đợi hết khoảng im lặng; bạn nói tiếp thì Lumio gửi lại cả câu, nên câu không bị cắt. Câu có nhiều quãng nghỉ dùng thêm vài lượt gọi của khóa.
- **Một bộ cài đặt trợ lý cho cả màn và Home Assistant.** Sửa tên, quy tắc, ngôn ngữ, câu gọi hay hội thoại liên tục ở bên nào thì bên kia đổi theo ngay. Phía màn cần Lumio Panel 1.2.0 trở lên.
- **Bật tắt và chọn câu gọi có sẵn,** như "Okay Nabu", không cần huấn luyện. Mục này tắt cho tới khi bạn bật; bật thì micro của màn luôn mở khi màn hình sáng.
- **Ảnh minh họa ngay chỗ cần làm.** Các bước ghép màn, chọn phòng, đổi Wi-Fi, đặt tiền điện, cài lại địa chỉ, bật bảo trì và trang trợ lý đều có ảnh; ảnh màn máy là ảnh thật, khoanh số chỗ cần chạm. Trang trợ lý có thêm cách lấy khóa Google từng bước.
- **Trang Hướng dẫn trong bảng Lumio.** Tám việc hay hỏi, từ sắp xếp màn chính tới xử lý khi màn mất kết nối, mỗi việc có ảnh, các bước và nút mở đúng chỗ. Người không phải quản trị viên thấy bốn việc họ làm được.
- **Thêm trang Lumio vào thanh bên bằng một lần bấm,** ở cuối hộp thoại đó, trong thông báo sau khi ghép, hoặc trong cấu hình của panel.
- **Tên và phòng chỉ phải chọn một lần.** Tên và phòng chọn lúc cài đặt trên máy tự sang Home Assistant; phòng chọn trong Home Assistant được chọn sẵn trên máy. Tên hoặc phòng bạn đặt trong Home Assistant luôn được giữ, mã thực thể không đổi. Cần Lumio Panel 1.2.0 trở lên.
- Mục Sửa chữa báo khi đã bật "Okay Nabu" mà Home Assistant chưa có gì để nghe, và cài openWakeWord ở nơi cài được.
- **Đổi được kiểu thẻ của máy.** Kho giao diện có mục Bộ thẻ: đổi khung, hình, nút và cỡ chữ của các thẻ trên từng máy hay cả nhà, xem thử trước khi dùng và bấm Hoàn tác nếu không ưng. Cần Lumio Panel 1.2.0 trở lên. Khóa cửa, báo động, báo khói, gas và rò nước luôn giữ hình của máy.
- **Trọn bộ cho dịp lễ, và màn chờ mới.** Kho giao diện có mục Theo dịp: một bộ đổi luôn màu, hình nền, thẻ, tiếng và màn chờ của máy; gỡ bộ thì máy về như cũ. Máy có thể tự đổi sang bộ của dịp đang tới, tắt được ngay trên máy. Mục Màn chờ có từng cảnh động riêng. Cần Lumio Panel 1.2.0 trở lên.
- **Mục Hay dùng ở trang Nhà.** Những thứ cả nhà bấm nhiều nhất, trên màn Lumio hay trong Home Assistant, tự hiện ngay đầu trang, ưu tiên thứ hay dùng vào buổi đó. Đèn, công tắc, quạt, điều hòa bật tắt bằng một chạm; khóa, cửa và cổng chỉ mở bảng điều khiển. Mới cài thì mục này còn trống, bấm một thiết bị hai lần là có. Số đếm chung cả nhà, không ghi ai đã bấm và không gửi ra ngoài.
- **Thẻ Cả nhà cho màn Lumio.** Thẻ này đếm đèn, điều hòa, khóa, camera, cổng, rèm và quạt của cả nhà. Màn nào chưa ai xếp thẻ thì thẻ tự hiện dưới đồng hồ; màn đã xếp thì thêm ở trang Thiết bị. Cần Lumio Panel 1.2.0 trở lên.
- **Ba thẻ mới: mặt đồng hồ, lịch âm và đếm ngược.** Thẻ đếm ngược đếm tới Tết, Trung thu, Giáng sinh và chín ngày lễ khác, hoặc tới ngày riêng bạn đặt trên máy. Thêm thẻ và đổi kiểu ngay ở trang bố cục. Cần Lumio Panel 1.2.0 trở lên.
- **Nhiệt độ của máy.** Chip xử lý (SoC), trong khoang máy, bo mạch, chip nguồn và chip Wi-Fi nay mỗi chỗ có một cảm biến, trong mục Chẩn đoán ở trang thiết bị. Trang Màn Lumio hiện hai số đầu. Máy vốn đã đo các số này để tự bảo vệ, nên không thêm việc và không thêm dịch vụ nào trên máy. Dùng được với ứng dụng Lumio Panel đang có. Cảm biến vùng nhiệt bạn đã tự bật giữ nguyên mã thực thể và lịch sử.

### Thay đổi

- **Trang thiết bị của Home Assistant xếp theo nhóm.** Tên thực thể nay bắt đầu bằng nhóm, như "Màn chờ · Đồng hồ" hay "Camera · Chế độ", nên các mục cùng nhóm nằm cạnh nhau và không còn hai mục trùng tên. Entity ID của màn đã ghép giữ nguyên, tự động hóa không phải sửa; tên bạn tự đặt cũng giữ nguyên. Màn ghép mới có entity ID theo tên mới.
- Hai mục **Độ thoáng** và **Trang mở đầu** của bố cục được tắt, vì màn không còn dùng tới. Cần cho tự động hóa thì bật lại ở trang thực thể. **Kiểu bố cục** chuyển vào Chẩn đoán.
- **Cài đặt trợ lý gọn trong một trang.** Các mục ít dùng nằm trong **Cài đặt thêm**. Lựa chọn của bạn được giữ nguyên.
- **Nói tiếp được lâu hơn.** Màn chờ câu hỏi tiếp 8 giây thay vì 6, một cuộc trò chuyện tới 10 câu thay vì 5. Mức bạn đã tự chọn thì giữ.
- Bỏ ba hành động `lumio_panel.collect_logs`, `lumio_panel.rollback` và `lumio_panel.set_dev_mode`: chưa bản ứng dụng nào từng thực hiện chúng. Tự động hóa nào còn gọi thì xóa bước đó.

### Đã sửa

- Thẻ của công tắc và mục trợ giúp có tên như "Quạt trần", "Khóa cửa" hay "Rèm phòng khách" hiện đúng biểu tượng trong Home Assistant như trên màn, thay vì chữ "i".
- **Trang Lumio trong Home Assistant không còn lúc mở được lúc không.** Khi trình duyệt tải tệp của Lumio nhanh hơn tệp của Home Assistant, trang báo lỗi "Timeout waiting for strategy element" thay vì hiện ra. Bản 0.6.0 trở về trước cũng bị.
- **Home Assistant khởi động xong nhanh hơn khi màn đang nghe câu gọi.** Trước đây Home Assistant báo "đang khởi động" hơn 5 phút sau mỗi lần khởi động lại, nên tự động hóa chạy lúc khởi động bị trễ theo. Bản 0.6.0 cũng bị.
- Khóa kiosk và Gửi số liệu sử dụng định kỳ (khi tắt) hiện lại biểu tượng.
- Bộ nhận giọng hoặc giọng đọc bạn tự chọn ở trang Assist của Home Assistant không còn bị đổi lại khi lưu cài đặt khác của Lumio.
- Gỡ rồi ghép lại màn không còn để lại thêm một trợ lý "Lumio" trong danh sách Assist.
- **Piper không còn đọc tiếng Việt bằng giọng Anh.** Nay Lumio nêu tên giọng khi chọn Piper. Trợ lý đang dùng Piper từ trước sẽ có giọng đúng ở lần lưu cài đặt trợ lý kế tiếp.
- Đổi hai cài đặt trợ lý sát nhau thì cả hai đều được giữ; trước đây cái sau có thể xóa mất cái trước.
- Panel đang tắt lúc cài trợ lý thì nay nhận được cài đặt ngay khi Home Assistant nối lại sau lần khởi động lại.

### Cần làm khi nâng cấp

- **Khởi động lại Home Assistant sau khi cập nhật.**

## [0.6.0] - 2026-12-31

### Cần làm khi nâng cấp

- **Khởi động lại Home Assistant sau khi cập nhật.**
- **Màn chính của panel có thể bớt thẻ.** Màn nào chưa ai xếp thẻ thì chỉ còn thiết bị đã gán phòng. Thiếu thiết bị nào thì gán phòng cho nó trong Home Assistant, hoặc bật **Cho phép tất cả** ở trang Màn Lumio.

### Thêm mới

- **Trang Nhà, trang đầu tiên của dashboard Lumio.** Mở ra là thấy việc cần để ý (khói, gas, rò nước, cửa đang mở, khóa chưa khóa, pin yếu, thiết bị mất kết nối), ngữ cảnh, các phòng và những gì đang bật. Tắt đèn cả phòng hay cả nhà bằng một chạm, lỡ tay thì bấm **Bật lại**.
- **Trang Màn Lumio, quản lý mọi màn ở một chỗ.** Trang cho biết màn nào mất kết nối, quá nóng, Wi-Fi yếu hay có bản mới. Một nút cập nhật ứng dụng cho tất cả, lần lượt từng màn. Chỉnh độ sáng, âm lượng, bật tắt màn hình và gửi tin nhắn cho mọi màn một lần.
- **Đổi được bộ tiếng của máy.** Kho giao diện có mục Tiếng: chọn bộ tiếng cho từng máy hay cả nhà. Nghe thử thì bấm ngay trên máy. Cần Lumio Panel 1.1.0 trở lên; bộ Gỗ ấm có sẵn trong máy. Tiếng báo động không đổi theo bộ.
- **Robot hút bụi, bình nóng lạnh, van nước và thêm loại cảnh báo trên màn.** Với Lumio Panel 1.1.0 trở lên, trang Thiết bị và trang bố cục cho thêm robot hút bụi, bình nóng lạnh, van nước, cảm biến khói, gas, khí CO, rò nước, hiện diện và bụi mịn PM2.5. Màn nào chưa vẽ được thì trang không mời thêm.
- **Cập nhật ROM qua Home Assistant.** Khi Lumio phát ROM cho đời máy của bạn, Home Assistant tự tải và mời ở thực thể cập nhật **ROM** của panel. Dùng được từ ROM 1.0.0. Lumio chưa mở đường này cho đời máy nào; ROM mới vẫn nạp bằng cáp. Home Assistant chỉ tải khi có panel cần, không đưa vào bản sao lưu, và báo ở mục Sửa chữa khi ổ đĩa không đủ chỗ.

### Thay đổi

- **Thiết bị chưa gán phòng không còn tự lên màn chính.** Áp dụng cho màn chính của Lumio và trang Nhà. Gán phòng cho thiết bị trong Home Assistant là nó tự lên, hoặc bấm **Xem và thêm** để chọn tay. Màn chính bạn đã tự xếp thẻ thì giữ nguyên, và trang Màn Lumio có nút **Dọn** để bỏ các thẻ chưa gán phòng, xem lại rồi mới lưu. Báo khói, gas, rò nước và báo động luôn hiện. Muốn như trước thì bật **Cho phép tất cả** ở trang Màn Lumio.
- **Dashboard Lumio gọn lại.** Các tab nay là Nhà, Phòng, Màn Lumio, Thiết bị; thêm Kho giao diện khi có. Cài đặt của từng panel mở từ trang Màn Lumio thay vì mỗi panel một tab. Trang Phòng hiện từng phòng, chọn bằng hàng nút trên cùng, theo thứ tự khu vực của Home Assistant. Người không phải quản trị viên không còn thấy tab Thiết bị vì họ không lưu được ở đó. Đường dẫn cũ vẫn mở được.
- **Cổng, cửa và cửa gara trong thẻ phòng phải giữ nút một giây mới mở,** như trên màn Lumio. Đóng và dừng vẫn một chạm. Rèm không đổi. Cổng đang hiện như rèm thì mở cổng đó trong Home Assistant, đặt **Hiển thị dưới dạng** là Cổng.
- Các màn trùng tên được phân biệt bằng tên phòng hoặc số thứ tự ở mọi trang. Trang Màn Lumio nhắc đặt tên riêng.
- Nhiệt độ phòng lấy từ cảm biến bạn đã chọn cho khu vực trong Home Assistant; chưa chọn thì lấy trung bình, bỏ qua tủ lạnh và bình nóng lạnh.
- **Kho giao diện lấy theme và bộ icon từ kho riêng [lumio-themes](https://github.com/Felix-Nguyen05/lumio-themes).** Cập nhật tích hợp này thì mới thấy theme.
- Kho giao diện nhận theme có hai nửa sáng và tối. Panel để nền tối cho tới khi bạn chọn Tự động hoặc Luôn sáng trong Cài đặt của máy.

### Đã sửa

- **Nút Tắt tất cả trong thẻ phòng không còn tắt nhầm màn Lumio.** Trước đây nút này tắt luôn màn hình, màn chờ và tiếng chạm của panel đặt trong phòng, và các công tắc cài đặt của thiết bị khác. Nay nút chỉ tắt đèn, ổ cắm, quạt, điều hòa, máy tạo ẩm và loa, TV, và có nút **Bật lại**.
- Một thiết bị không nhận lệnh tắt không còn làm hỏng lệnh của cả phòng.
- Cảm biến khói, gas, rò nước và chuyển động trong thẻ phòng nói rõ "Có khói", "Khô", "Có người" thay cho chữ chung chung như "Trống" của Home Assistant.
- Cổng, cửa gara, cửa sổ và mái hiên có hình riêng thay cho hình rèm.
- Trang Thiết bị mở sẵn một màn đang kết nối khi bạn chưa chọn màn nào.
- Trang Thiết bị không còn báo "Chưa có màn Lumio nào" khi màn đã ghép nhưng đang chạy ứng dụng bản cũ.

## [0.5.21] - 2026-12-27

### Thay đổi

- **Chính sách riêng tư nói rõ mục “Đăng ký máy với Lumio”.** Mục này có trên Lumio Panel 1.0.0, mặc định tắt. Tài liệu nay ghi máy gửi gì, lúc nào, Lumio làm được gì từ xa, và cách tắt rồi xóa. Phần phân tích không đổi nên panel không hỏi lại.
- README ghi rõ cập nhật ứng dụng qua mạng ở kênh Ổn định chưa mở; ROM mới nạp bằng cáp với LumioFlasher.

### Đã sửa

- Home Assistant nhận ra Lumio Core 1.0.0. Khi có bản cập nhật cần Core mới hơn, Home Assistant không mời bản mà panel chưa cài được.

## [0.5.20] - 2026-12-27

### Cần làm khi nâng cấp

- **Trợ lý giọng nói trên panel không còn mở được khóa, cửa, cổng, cửa cuốn, và rèm chưa khai loại.** Lệnh khóa lại, đóng lại vẫn chạy. Muốn mở bằng giọng nói thì quản trị viên bật cho từng panel và chọn từng thiết bị. Rèm bị từ chối nhầm: mở rèm đó trong Home Assistant, đặt **Hiển thị dưới dạng** là Rèm.
- **Cập nhật tích hợp này và khởi động lại Home Assistant trước, rồi mới cập nhật Lumio Panel lên 1.0.0 khi bản đó phát hành.** Bước kiểm cửa nằm trong tích hợp; còn chạy bản tích hợp cũ thì chưa có bước kiểm đó.

### Thêm mới

- **Trang Thiết bị trong bảng điều khiển Lumio.** Trang liệt kê mọi thiết bị trong nhà, cho biết thiết bị nào đang có trên màn, ở trang nào, và vì sao có thứ không đặt được. Tìm hoặc lọc, bấm **Thêm** hay **Bỏ**, xem hình màn vẽ ngay bên cạnh, rồi lưu. Dùng được cả trên điện thoại. Nhà có nhiều màn thì chọn màn ở đầu trang. Ai cũng xem được; chỉ quản trị viên đổi được bố cục.
- **Công tắc mở khóa, cửa, cổng bằng giọng nói,** mặc định tắt, kiểm ngay trong Home Assistant chứ không dựa vào lời dặn trợ lý. Nói vòng qua script, ngữ cảnh hay tự động hóa cũng bị từ chối, và trợ lý bảo bạn chạm trên màn hình. Cổng mở bằng công tắc, nút bấm, script thì Lumio không tự nhận ra: đánh dấu chúng là cửa ở trang Thiết bị, cho từng panel. Khi ghép panel mới thay cho panel cũ, công tắc này tự tắt; danh sách cửa vẫn giữ. Nhóm khóa hay cổng Zigbee chưa được thử với thiết bị thật.

- **Hỏi "hôm nay thứ mấy"** nay do chính Home Assistant trả lời, không phải hỏi AI. Hỏi ngày và hỏi giờ thì trước đây đã vậy.
- **Cảm biến cho thẻ năng lượng của bản Lumio Panel sắp tới.** Lumio tự lấy điện mặt trời, lưới, pin lưu trữ và điện nhà dùng từ bảng Năng lượng của Home Assistant, không phân biệt hãng. Ở tùy chọn mới **Cảm biến năng lượng**, bạn tự chọn được, ví dụ khi nhà tự lắp nhiều dàn; một cài đặt dùng chung cho mọi panel. Giờ nào thiếu số thì để trống, không tính là 0. Nhà đẩy điện lên lưới mà chưa khai bán thì Home Assistant hiện một mục sửa chữa, vì khi đó số điện nhà dùng hôm nay cao hơn thật. Panel bản cũ không bị ảnh hưởng.
- **Trình sửa bố cục có thẻ năng lượng.** Với panel có hỗ trợ, bạn đặt được thẻ Điện mặt trời và Điện nhà dùng, chọn kiểu hiển thị và kiểu nhà ngay trong Home Assistant. Trang lưới mịn chỉ đổi kiểu được ở đây.
- **Home Assistant quyết định kênh cập nhật của app trên panel.** Với bản Lumio Panel sắp tới, mỗi lần kết nối panel nhận kênh bạn chọn ở **Cấu hình › Nguồn firmware**, và không đổi kênh trên panel được nữa. Trước đây panel để kênh beta có thể tự cài bản beta mà Home Assistant không hiện. Panel giữ kênh khác quá một phút thì Home Assistant hiện một mục sửa chữa.
- **Xem lại được kết quả lần cập nhật gần nhất.** Thực thể cập nhật của app và ROM hiện thêm cập nhật từ bản nào lên bản nào, lúc nào, kể cả sau khi panel khởi động lại. Có thêm cảm biến cho biết panel kiểm tra cập nhật lần cuối khi nào (cần bản Lumio Panel sắp tới).
- **Panel báo một lần khi có bản ROM mới,** bằng một thông báo trên màn hình. Mỗi bản chỉ báo một lần trên mỗi panel (cần Lumio Panel 1.0.0).
- **Tệp chẩn đoán của panel có mốc giờ 20 lượt nói gần nhất:** nghe xong, hiểu xong, trả lời xong lúc nào, và lượt đó kết thúc ra sao. Không có nội dung câu nói. Danh sách mất khi khởi động lại Home Assistant.
- **Máy tạo ẩm và máy hút ẩm trong phòng Lumio.** Thẻ hiện độ ẩm, máy đang làm gì và độ ẩm đặt; thẻ lớn chỉnh được độ ẩm đặt và chế độ. Bạn cũng đặt được thẻ này lên trang của màn; màn hình hiện thẻ từ Lumio Panel 1.0.0.
- **Phần chuẩn bị cho Kho giao diện,** nơi có theme và bộ biểu tượng tải về được. Bản này chưa hiện trang đó; trang mở ở một bản tích hợp sau, cho panel có Lumio Panel 1.0.0.

### Thay đổi

- **Bảng điều khiển Lumio nay mở ở trang Thiết bị;** mỗi panel vẫn có tab riêng. Trong trình sửa bố cục, nút **Chọn thiết bị** thay cho danh sách **Thêm thẻ** dài, và mở trang này cho đúng trang bạn đang sửa. Dashboard bạn đã tự chỉnh (Take control) thì không đổi.
- **Chỉ quản trị viên đặt hoặc đổi được khóa Google,** ngay trong Home Assistant. Panel không gửi khóa lên được nữa; Lumio Panel từ 0.5.0 vốn đã không gửi.
- **Phần cài đặt trợ lý nay nói rõ những gì được gửi tới Google** và khóa miễn phí khác khóa có thanh toán ra sao.
- **Khi Google báo hết lượt miễn phí, panel được báo đúng lý do** thay vì đọc một câu lỗi tiếng Anh. Lệnh nhà mà Home Assistant tự hiểu thì không tốn lượt của trợ lý. Nếu Gemini cũng làm phần nghe (mặc định) thì mỗi câu nói vẫn tốn một lượt để nhận giọng; muốn ra lệnh được cả khi hết lượt thì chọn bộ nhận giọng khác.
- Khi panel từ chối bản cập nhật vì ROM còn cũ, Home Assistant nay chỉ rõ cần nạp ROM Lumio mới hơn bằng cáp một lần, thay cho mã NEEDS_NEWER_UPDATER.
- Các thao tác *Khôi phục phiên bản trước*, *Thu thập nhật ký panel* và *Đặt chế độ nhà phát triển* nay ghi rõ là chưa có panel nào hỗ trợ.
- Khi panel không cài được bản cập nhật, Home Assistant nay chỉ chỗ xem lý do trên panel, thay cho mã lỗi.
- **Bản Lumio Panel chỉ dành cho một số đời máy thì máy đời khác không thấy mời cập nhật nữa.**

### Sửa lỗi

- **Có câu nói xong không được trả lời gì.** Đôi khi Google không hồi âm yêu cầu nhận giọng. Nay nếu Gemini chưa hồi âm sau 3 giây kể từ khi bạn nói xong, Lumio gửi lại đúng đoạn ghi âm đó một lần nữa và dùng hồi âm nào tới trước. Lệnh của bạn vẫn chỉ được làm một lần. Nếu sau 9 giây kể từ khi nói xong vẫn chưa có câu trả lời, panel được báo lỗi rõ ràng thay vì chờ mãi; nếu không lần gửi nào ra chữ và có lần bị Google từ chối vì hết lượt thì lỗi nói đúng lý do đó. Lượt chậm có thể tốn thêm một lượt nhận giọng, tính chung khoảng 9 %; khóa Gemini miễn phí cho 15 yêu cầu mỗi phút. Khi Google vừa từ chối vì hết lượt thì trong một phút Lumio không gửi lần hai. Tệp chẩn đoán cho biết mỗi lượt cần mấy lần gửi và lần nào bị Google từ chối vì hết lượt.
- **Câu gọi không chạy khi cài openWakeWord sau lúc bật câu gọi.** Lumio nay tự nhận bộ nghe ngay khi nó chạy; bạn chưa chọn câu thì dùng câu mặc định của bộ nghe.
- **Không dùng Piper khi Piper sẵn sàng sau lúc lưu cài đặt giọng nói.** Với giọng Nhanh, trợ lý nay tự chuyển sang Piper, và chỉ quay về Google Translate hoặc Gemini khi Piper bị gỡ. Giọng bạn tự chọn trong pipeline Assist được giữ nguyên. Nếu trước bản này bạn đã chọn Google Translate hoặc Gemini ở đó, trợ lý có thể chuyển sang Piper một lần; chọn lại thì được giữ.
- **Trình sửa bố cục không lưu được khi một thẻ không có dữ liệu,** ví dụ thêm thẻ Thời tiết khi Home Assistant chưa có thực thể thời tiết, hoặc thiết bị trên trang đã bị xóa khỏi Home Assistant. Thẻ đó nay hiện "Chưa có dữ liệu" và nút **Lưu lên panel** vẫn dùng được.
- **Panel nạp lại hoặc đặt lại không lấy lại được cài đặt.** Khi ghép và chọn panel cũ mà nó thay, nút **Khôi phục từ HA** trên panel báo không có bản sao lưu. Nay bản sao lưu đi theo panel.
- **Panel nạp lại thì mất các ảnh đã gửi từ Home Assistant.** Khi ghép và chọn panel cũ mà nó thay, Home Assistant nay tự đặt lại hình nền cuối cùng, và cả màn chờ nếu màn chờ dùng ảnh gửi từ Home Assistant. Việc này làm một lần, và chỉ khi bạn chưa chọn cái khác trên panel. Home Assistant phải thấy hình nền đó sau bản cập nhật này, nên hãy cập nhật trước khi nạp. Ảnh mà bản sao lưu cài đặt cần thì được giữ chừng nào bản sao lưu còn, và không tính vào giới hạn 24 ảnh. Gỡ panel khỏi Home Assistant thì vẫn xóa các ảnh của nó.
- **Panel nạp lại mà đổi địa chỉ thì bấm Gửi là thành máy mới.** Trong ca này Home Assistant nay để bạn tự chọn panel mới hay panel cũ.
- **Ghép nối lại từ mục cũ của panel đã nạp lại thì báo không kết nối được.** Nay báo đúng là panel đã khác và chỉ chỗ thêm lại.
- **Nâng từ 0.5.16 trở về trước, xóa panel rồi thêm lại thì không đổi được tên và quy tắc của trợ lý.** Lumio nay nhận ra trợ lý do mình tạo. Áp dụng cho panel bị xóa sau khi lên bản này.
- **Lỡ bấm sao lưu là mất bản sao lưu duy nhất.** Home Assistant nay giữ hai bản gần nhất có nội dung khác nhau. Chạy thao tác **Khôi phục cấu hình panel** và bật **Dùng bản sao lưu trước đó** để khôi phục bản ngay trước; chạy lại lần nữa thì về bản vừa thay. Panel khôi phục xong thì có thông báo cho biết bản đó được sao lưu lúc nào.
- **Video camera có thể đứng ở một hình trong khi vẫn ghi "Trực tiếp" và làm Home Assistant chạy nặng.** Lỗi xảy ra khi camera đi qua go2rtc, Frigate hoặc bộ chuyển tiếp tương tự khởi động lại lúc đang có người xem.
- **Camera chạy pin vẫn có thể bị panel đánh thức khi panel chưa nhận được lựa chọn.** Home Assistant nay gửi lại lựa chọn **Camera trên panel** khi panel đang bận.
- **Thẻ phòng Lumio liên tục đánh thức camera chạy pin.** Camera có cảm biến pin nay chỉ tải ảnh khi bạn bấm làm mới hoặc phóng to.
- **Số liệu thống kê cũ có thể nằm trong Home Assistant quá 30 ngày.** Khi bạn đã đồng ý gửi thống kê mà năm lần liền không gửi được tới máy chủ của Lumio, việc dọn hằng ngày ngừng cho tới khi gửi lại được, và mỗi giờ có một lỗi trong nhật ký. Nay việc dọn luôn chạy.

## [0.5.19] - 2026-12-25

### Cần làm khi nâng cấp

- **Tự động hóa, script hoặc dashboard có dùng cảm biến pin của chính panel, hoặc trạng thái `battery`, `wall_dummy` của cảm biến *Nguồn điện*:** hãy bỏ phần đó. Phần này ngừng chạy từ bản này.

### Thêm mới

- **Xem video của camera chỉ có luồng.** Với bản Lumio Panel có hỗ trợ, camera có luồng RTSP hoặc tương tự, không phân biệt hãng, nay xem to được bằng video thay vì từng ảnh. Home Assistant chuyển đổi video khi có người xem; các panel cùng xem một camera dùng chung một luồng. Tối đa 2 camera cùng lúc cho cả nhà, đổi ở tùy chọn mới **Video camera**; đặt 0 thì chỉ xem ảnh. Quá số này, hoặc khi Home Assistant đang bận, panel hiện ảnh làm mới. Mỗi panel xem một video một lúc; 10 phút không ai chạm màn thì video chuyển về ảnh, bấm để xem tiếp. Camera chỉ có WebRTC vẫn phải xem trong ứng dụng Home Assistant.
- Khi panel tự quay về ROM trước, Home Assistant hiện một mục sửa chữa cho biết máy đang chạy bản nào, đã rời bản nào và vì sao. Thực thể cập nhật ROM không mời lại đúng bản đã rời; bản mới hơn vẫn được mời như thường (cần Lumio Panel 1.0.0).
- Cập nhật ROM không thành thì hiện câu dễ hiểu thay cho mã, khi panel từ chối bản nó từng phải bỏ và khi phần khôi phục báo E1 đến E5.

### Thay đổi

- **Thẻ camera trên panel làm mới ảnh 3 giây một lần, trước là 1 giây.** Với nhiều camera, Home Assistant phải chạy một lượt chuyển đổi cho mỗi ảnh, nên mỗi giây một lần là quá nặng. Camera trả ảnh chậm hoặc đang lỗi thì cách lâu hơn. Cần bản Lumio Panel xem được video camera.
- **Panel được coi là chạy bằng nguồn trực tiếp.** Cảm biến pin và cảm biến nhiệt độ pin của panel được gỡ; *Nguồn điện* luôn hiện *Nguồn trực tiếp*, kể cả với panel chạy bản Lumio Panel cũ. *Điện áp nguồn* vẫn còn.
- **Không còn từ chối cập nhật ROM khi pin dưới 30 %.** Panel tự kiểm nguồn điện trước khi cài.
- **Tiền điện (EVN): VAT mặc định đi theo ngày.** Đến hết 31/12/2026 là 8 %, từ 01/01/2027 là 10 %, khi mức giảm hết hạn. Nếu tùy chọn đã lưu đang là 8 %, Lumio không tự đổi: từ ngày đó Home Assistant hiện một mục sửa chữa để bạn đổi sang 10 % hoặc giữ nguyên 8 %. Hãy đối chiếu hóa đơn.
- **Không còn mời bản cập nhật mà panel chưa cài được:** bản đã chuẩn bị nhưng chưa mở cho panel nào, hoặc bản cần Lumio Core mới hơn Core trên panel (Lumio Core đi kèm ROM). Trước đây Home Assistant báo có bản mới, rồi panel từ chối cài.

### Bảo mật

- **Panel này không còn chiếm quyền được panel khác.** Từ một panel, kể cả script và ngữ cảnh bạn bấm trên đó, vẫn chỉnh được đèn nền, độ sáng, màu nhấn, âm lượng, màn chờ của panel khác, đánh thức màn và gửi lời nhắn thường hiện lên màn. Việc khác trên panel đó bị từ chối, ví dụ đổi bố cục, đổi cài đặt camera, đọc to, gửi cảnh báo khẩn. Script có việc bị từ chối sẽ dừng ở bước đó. Các mẫu màu đã lưu là của chung, nên panel nào cũng sửa được.
- **Chỉ quản trị viên mới thu hồi được quyền của panel, khởi động lại ứng dụng hoặc thiết bị, và đổi công tắc "Hiện Cài đặt trên panel".** Script do người dùng khác chạy cũng theo luật này.
- **Tự động hóa do quản trị viên viết vẫn chạy đủ, dù được bấm từ panel nào.** Việc bạn cần mà bị từ chối thì hãy dùng tự động hóa hoặc tài khoản quản trị; tự động hóa làm việc nhạy cảm nên có điều kiện.
- Bản này không đổi việc ai xem được camera: mọi tài khoản trong Home Assistant của bạn vẫn xem được các camera đã đưa vào đó.

### Sửa lỗi

- **Tiền điện (EVN) còn tính theo giá cũ.** Mặc định nay là 5 bậc giá sinh hoạt áp dụng từ 01/11/2026 (QĐ 2892/QĐ-BCT). Nhà còn dùng nguyên mặc định cũ được tự chuyển; bậc giá bạn đã sửa thì giữ nguyên.
- **Cảm biến điện năng tính bằng Wh hoặc MWh hiện sai lượng điện và số tiền,** với Wh là cao gấp 1.000 lần. Nay được đổi ra kWh.
- **Thẻ camera trên panel làm camera chạy pin nhanh hết pin** vì mỗi giây lại hỏi một ảnh mới. Với Lumio Panel 1.0.0 trở lên, thẻ của camera có cảm biến pin chỉ tải hình khi bạn chạm. Thêm hoặc bỏ camera ở tùy chọn mới **Camera trên panel**. Camera khác vẫn tự làm mới.

## [0.5.18] - 2026-12-24

### Cần làm khi nâng cấp

- **Panel đứng ở bước kết nối Home Assistant dù Home Assistant đã nhận panel:** cập nhật, khởi động lại Home Assistant rồi chờ khoảng một phút. Không cần ghép lại hay chỉnh gì trên panel.
- **Panel được sửa địa chỉ sẽ hiện lại tất cả thiết bị.** Nếu bạn từng chọn thiết bị nào được hiện, hãy chọn lại một lần trên panel. Panel không đổi địa chỉ thì giữ nguyên lựa chọn.

### Sửa lỗi

- **Ở nhà có nhiều thiết bị, panel có thể nối được rồi lại ngắt liên tục.** Home Assistant gộp danh sách thiết bị và thực thể thành một gói tin quá lớn so với Lumio Panel 0.5.6 trở về trước. Nay từng danh sách được gửi riêng cho panel; trình duyệt và ứng dụng khác không bị ảnh hưởng. Ở nhà rất lớn, khoảng 1.300 thiết bị hoặc 6.000 thực thể, riêng một danh sách vẫn quá lớn với các bản panel đó và cần bản Lumio Panel mới hơn.
- **Home Assistant đã đổi sang cổng khác, ví dụ 80, nhưng URL mạng nội bộ (dạng `http://` với địa chỉ IP hoặc tên `.local`) còn ghi cổng cũ:** panel nay nhận đúng cổng Home Assistant đang dùng. Cổng nào vẫn trả lời thì được giữ nguyên, nên reverse proxy và cổng ánh xạ của Docker vẫn chạy.
- **URL mạng nội bộ dạng `http://` có đuôi `.local`:** panel không tra được tên này, nên nay nhận địa chỉ IP tương ứng.

## [0.5.17] - 2026-12-24

### Cần làm khi nâng cấp

- **Lumio không còn tự tạo dashboard.** Dashboard bạn đang có được giữ nguyên và vẫn chạy. Chỉ nhà chưa có mới cần thêm một lần: **Cài đặt → Dashboard → Thêm bảng điều khiển → Lumio**.
- **Đa số không phải làm gì.** Dashboard Lumio giữ nguyên màu, trợ lý giọng nói vẫn chạy; vẫn đổi được tên, quy tắc và khóa của trợ lý trong Lumio.
- **Bạn đã tự chỉnh dashboard Lumio (Take control), hoặc dùng theme Lumio ở nơi khác,** ví dụ trong hồ sơ người dùng hay ở dashboard khác: kiểm tra `configuration.yaml` có hai dòng dưới đây; cấu hình mặc định của Home Assistant đã có sẵn. Nếu của bạn chưa có, hãy thêm vào rồi khởi động lại Home Assistant; nếu không, những chỗ đó hiện màu của Home Assistant.

  ```yaml
  frontend:
    themes: !include_dir_merge_named themes
  ```

### Thay đổi

- **Lumio không còn tự tạo dashboard.** Hãy thêm một lần ở **Cài đặt → Dashboard → Thêm bảng điều khiển → Lumio**; màn cuối khi ghép panel, trang tùy chọn của tích hợp và README đều có hướng dẫn. Dashboard do bản cũ tạo cùng mục **Lumio** ở thanh bên được giữ nguyên và vẫn chạy. Tùy chọn **Dashboard Lumio** đã bỏ: quản lý dashboard đó trong **Cài đặt → Dashboard**. Nếu trước đây bạn đã tắt tùy chọn này, mở `/lumio` nay hiện lại dashboard thay vì thông báo đang tắt; thanh bên vẫn không hiện.
- **Theme Lumio nay là một tệp**, `/config/themes/lumio_panel.yaml`, do Lumio tự ghi, tự cập nhật và tự xóa cùng panel cuối cùng. Nếu Home Assistant không đọc thư mục đó, dashboard Lumio dùng đúng bộ màu ấy có sẵn trong các thẻ.
- **Lumio không còn sửa mục Google Gemini của bạn.** Lumio chỉ sửa mục Gemini do chính Lumio tạo. Nếu khóa bạn nhập đã thuộc mục của bạn, Lumio dùng trợ lý hội thoại sẵn ở đó. Trợ lý do Lumio 0.5.16 trở về trước thêm vào vẫn do Lumio quản lý, dù nằm ở mục nào; khi nhập khóa mới, Lumio tạo mục Gemini riêng, còn mục cũ giữ nguyên tới khi bạn xóa.

### Thêm mới

- Công tắc **Lật màn hình 180°** xoay panel sang hướng ngang ngược lại, dùng khi treo panel lộn ngược. Cần Lumio Panel 0.5.6 và ROM có bản vá lật màn, cả hai chưa phát hành; trước đó công tắc không hiện.
- Sau lần ghép panel đầu tiên, có một thông báo dẫn tới trang Dashboard.

### Sửa lỗi

- Bản cập nhật cũ hơn bản đang chạy không còn được mời hay cài được; kênh ROM chưa mở thì không mời gì, kể cả khi đã có tệp trên mạng.
- Home Assistant chỉ tải ROM cho đời máy bạn đã ghép, kiểm chỗ trống trước, tải tiếp khi bị ngắt giữa chừng và không còn bỏ cuộc sau 10 phút khi mạng chậm. Bản không đổi thì không tải lại sau khi khởi động lại.
- Thẻ cập nhật không còn đứng ở "đang cài" 10 phút khi panel đang bận, đã có phiên bản đó, hoặc gặp lại đúng lỗi cũ: Home Assistant báo trong vòng một phút.
- Khóa Google AI Studio mới bị sai hoặc chưa kết nối được không còn ghi đè khóa đang chạy tốt; lỗi kết nối không còn bị báo là sai khóa.
- Khi cài ROM, Home Assistant chờ panel tối đa 60 phút thay vì 10 phút, nên lần cập nhật ROM bình thường không còn kết thúc bằng thông báo hết giờ.

### Thêm

- Chuẩn bị cho **đăng ký thiết bị** (Lumio Fleet): Home Assistant có thể chuyển hộ gói đã ký của panel tới máy chủ Lumio khi panel không tự ra được mạng. **Chưa có gì dùng tới phần này:** chưa có máy nào gọi đường chuyển tiếp, máy chủ chưa mở cho khách, chưa có dữ liệu nào được gửi. Phần này chỉ bắt đầu ở một bản Lumio sau, và chỉ khi bạn đồng ý trên panel.

### Thay đổi

- [Chính sách quyền riêng tư](docs/PRIVACY.vi.md) có thêm mục về đăng ký thiết bị, sẽ được hỏi riêng, tách khỏi phần phân tích. Những gì phần phân tích và phản hồi thu không đổi.

## [0.5.16] - 2026-12-22

### Thay đổi

- Lumio Core nay chỉ được cập nhật cùng ROM, để Core luôn giữ vai trò cứu máy lúc khởi động. Thực thể cập nhật **Lumio Core** chỉ hiện bản đang cài, không còn nút cài; bản ROM mới mang theo Core mới.

## [0.5.15] - 2026-12-22

### Sửa lỗi

- Phần mô tả của hành động `add_wallpaper_image` đạt lại bộ kiểm tích hợp của Home Assistant. Ngoài ra không đổi gì so với 0.5.14.

## [0.5.14] - 2026-12-22

### Sửa lỗi

- Mở dashboard Lumio không còn hiện câu lỗi gốc của Home Assistant "Error loading the dashboard strategy". Lỗi này xảy ra ở thẻ trình duyệt đã mở sẵn từ trước khi cài hoặc cập nhật Lumio Panel. Nay Lumio nạp phần của mình trước; nếu vẫn có thứ không nạp được thì hiện thông báo của Lumio kèm cách xử lý.
- Tệp Lumio bị thiếu trong chốc lát không còn bị trình duyệt nhớ là "không có" suốt một tháng.
- Panel V1s bỏ qua mọi bản ROM dành cho Sunmi P1, kể cả bản thử có tag khác thường.

### Cải tiến

- Mục **Lumio** ở thanh bên mở được dashboard trong mọi thẻ trình duyệt, không cần tải lại trang trước. Dashboard do bạn tự sửa được giữ nguyên.

### Thêm

- **Bố cục lưới mịn** (cần Lumio Panel 0.5.6 trở lên): thẻ bố cục chuyển được một trang sang lưới 12 hoặc 24 cột, kéo thẻ tới vị trí và cỡ bất kỳ, đặt tên, biểu tượng, cỡ chữ, số thập phân, biểu đồ và màu cho từng thẻ. `lumio_panel.set_layout` nhận bố cục phiên bản 3 và trả về các thiết lập mà panel bỏ qua. Panel dùng app cũ vẫn giữ trình sửa bố cục hiện tại.
- **Hình nền màn chính từ Home Assistant** (cần Lumio Panel 0.5.6 trở lên): chọn nền mặc định, một màu, một ảnh hoặc album, kèm độ mờ và độ tối, bằng thực thể hoặc các hành động `set_wallpaper`, `add_wallpaper_image`, `remove_wallpaper_image`.
- Hai công tắc (cần Lumio Panel 0.5.6 trở lên) để hiện hoặc ẩn **nút micro** và **trạng thái cảm biến chuyển động** trên thanh bên của panel.

## [0.5.13] - 2026-12-11

### Thêm

- Cập nhật ROM từ xa nay nhận biết **Sunmi P1 (4G)**: thêm kênh ROM `rom-e1` (P1 Ver 1) và `rom-h1` (P1 Ver 2) theo tag phát hành GitHub `v<phiên bản>-p1-e1` và `v<phiên bản>-p1-h1`. Panel P1 chỉ được đề xuất ROM P1; panel V1s (`rom-j2`, `rom-j3`) bỏ qua mọi bản phát hành P1. Khi bản phát hành chưa có tệp kê khai ROM đã ký cho kênh đó, màn cập nhật vẫn báo "không có bản mới" như trước.

## [0.5.12] - 2026-12-05

### Thay đổi

- Câu lệnh giọng nói không nói nơi chốn, như "tắt hết đèn", giờ áp dụng cho phòng của panel: Lumio cho Home Assistant biết panel nào đã nghe câu đó. Panel chưa được gán phòng trong Home Assistant thì các câu này vẫn do trợ lý xử lý như trước. Gán phòng cho từng panel trong **Cài đặt › Thiết bị & dịch vụ › Lumio Panel**.
- Giọng **Nhanh** của trợ lý Lumio giờ dùng giọng Piper cục bộ khi Home Assistant của bạn có Piper (add-on Piper hoặc container `wyoming-piper`) với giọng đúng ngôn ngữ của trợ lý. Piper chạy ngay trên máy chủ của bạn; với wyoming-piper 2.0.0 trở lên, Piper bắt đầu đọc câu đầu trong lúc phần sau của câu trả lời còn đang được viết. Không có Piper thì giọng Nhanh vẫn dùng Google Translate như trước. Sau khi cài Piper, lưu lại cài đặt giọng nói một lần để pipeline Lumio chọn Piper.

### Thêm mới

- Công tắc tùy chọn **Nhận giọng Google Cloud** trong cài đặt giọng nói nâng cao. Công tắc chỉ hiện khi đã cài tích hợp Google Cloud và mặc định tắt. Khi bật, lời nói trên panel được Google Cloud nhận dạng (đặt mô hình `latest_short` trong tùy chọn của tích hợp đó), thường nhanh hơn với lệnh ngắn; khi tắt, hoặc khi tích hợp đó bị gỡ sau này, dùng nhận giọng Gemini như trước.

## [0.5.11] - 2026-12-05

### Thay đổi

- Thêm nhiều câu lệnh giọng nói tiếng Việt được Home Assistant tự xử lý, không cần trợ lý AI, nên chạy nhanh hơn: đặt độ sáng đèn, tốc độ quạt, vị trí rèm theo phần trăm ("chỉnh đèn phòng khách lên 50%"), bật/tắt hết đèn trong một phòng ("tắt hết đèn phòng khách") hoặc cả nhà khi bạn nói rõ ("tắt hết đèn trong nhà"), ổ cắm hoặc công tắc theo tên ("bật ổ cắm tivi"), hỏi nhiệt độ phòng ("nhiệt độ phòng khách bao nhiêu"). Câu hỏi mở vẫn do trợ lý trả lời. Câu hỏi "đèn có đang bật không" vẫn qua trợ lý khi trợ lý được quyền điều khiển thiết bị; đây là cách Home Assistant hoạt động.
- Tệp câu tiếng Việt tự cập nhật ở lần khởi động đầu sau khi cập nhật nếu bạn chưa sửa nó. Nếu câu mới chưa được nhận, khởi động lại Home Assistant thêm một lần.

### Sửa lỗi

- Câu tiếng Việt của Lumio cho rèm theo phòng ("mở rèm phòng khách") giờ chỉ điều khiển rèm, không bao giờ chạm cửa cuốn, cửa gara hay cổng trong phòng đó. Ổ cắm và công tắc không bao giờ bật/tắt theo phòng, chỉ theo tên. Câu không nói nơi chốn, như "tắt hết đèn", không còn bị câu Lumio bắt và được xử lý như trước; chỉ khi nói "cả nhà" hoặc "trong nhà" thì mới chạy cục bộ cho cả nhà. "Tăng", "giảm", "hạ" kèm phần trăm chỉ chạy cục bộ khi có từ rõ nghĩa như "lên", "xuống", "tới".
- Rèm theo phòng chỉ chạy cục bộ khi thực thể rèm có loại thiết bị (device class) curtain, blind hoặc shade; rèm chưa khai loại sẽ chuyển sang trợ lý. Muốn chạy cục bộ, đặt loại thiết bị cho thực thể rèm đó trong Home Assistant.

## [0.5.10] - 2026-12-05

### Sửa lỗi

- Thẻ phòng Lumio và dashboard Lumio không còn dừng vì lỗi khi lần vẽ đầu nhận dữ liệu chưa đủ từ Home Assistant, trường hợp có thể gặp khi một thẻ khác truyền dữ liệu của nó sang. Giờ thẻ vẽ bình thường và tự điền khi danh sách thực thể về.

## [0.5.9] - 2026-12-05

### Thay đổi

- Bản cập nhật hệ thống (ROM) của panel giờ đi theo đời bo trong chính panel đó. Panel báo cho Home Assistant biết nó là V1s Ver 1 hay V1s Ver 2, và Home Assistant chỉ đề xuất bản hệ thống dựng cho đời bo đó. Bản của đời bo kia không bao giờ được đề xuất hay phục vụ.
- Panel không báo đời bo thì thực thể cập nhật hệ thống hiện không khả dụng, và action `lumio_panel.install_rom` trả lỗi rõ ràng thay vì đoán. Panel dùng app Lumio Panel 0.5.0 trở về trước chưa báo đời bo; cập nhật app lên 0.5.1 để thực thể hoạt động lại.

Hiện chưa có bản hệ thống nào phát qua Home Assistant, nên hôm nay panel của bạn không có gì thay đổi.

## [0.5.8] - 2026-12-05

### Thay đổi

- Dashboard Lumio và thẻ phòng làm ít việc hơn mỗi khi một thiết bị đổi trạng thái. Trước đây mỗi lần đổi chúng dò lại toàn bộ thực thể của nhà; giờ chúng giữ danh sách ngắn các thực thể Lumio và chỉ lập lại khi Home Assistant thêm, xóa hoặc đổi tên thực thể. Với nhà có 2000 thực thể, một lần cập nhật thẻ phòng còn 0,4-0,8 ms thay vì 1,3-2,1 ms, thẻ panel còn khoảng 0,05 ms thay vì 0,3-0,6 ms. Giao diện không đổi.

## [0.5.7] - 2026-12-04

### Thêm mới

- Dashboard Lumio, mục Quản trị: một dòng cho biết bản Lumio Panel đang cài và có bản mới hơn hay không. Nút **Cập nhật ngay** cài bản mới sau khi bạn xác nhận, rồi nhắc khởi động lại Home Assistant (không tự khởi động lại). Có liên kết mở trang blueprint để bật blueprint tự cập nhật. Chỉ tài khoản quản trị thấy khối này. Nếu Lumio Panel được cài bằng tệp ZIP thì không có thông tin bản mới, khối này sẽ hướng dẫn cài qua Marketplace. Bản bạn đã chọn bỏ qua được ghi là đã bỏ qua và vẫn cài được.

## [0.5.6] - 2026-12-04

### Sửa lỗi

- Blueprint tự cập nhật: thông báo "đã cập nhật" không còn mất khi Home Assistant khởi động lại sau khi cài. Sau khi khởi động lại có một thông báo ghi bản đã cài.
- Blueprint tự cập nhật: bấm chạy tay khi không có bản mới thì không còn khởi động lại Home Assistant, chỉ báo "Không có bản mới".
- Blueprint và câu lệnh Assist đi kèm Lumio Panel giờ tự lên bản mới trên máy đã cài từ trước. Tệp bạn chưa sửa được thay bằng bản mới và tự động hóa được nạp lại; tệp bạn đã sửa được giữ nguyên, có một dòng cảnh báo trong nhật ký.

## [0.5.5] - 2026-12-04

### Sửa lỗi

- Ở ô xem trước màn hình chờ, mặt đồng hồ Số lớn giờ có đúng cỡ như trên panel: co theo cột ở bố cục chia đôi và phủ ảnh (196 px và 174 px trên màn 1280 px), giữ đủ 324 px ở bố cục xếp chồng và đặt giữa. Trước đây ô xem trước vẽ to hơn panel.

## [0.5.4] - 2026-12-04

### Sửa lỗi

- Với phông chữ rộng (ví dụ Be Vietnam Pro Light), ô đồng hồ lớn vẫn có thể đè lên cột thời tiết ở thẻ phòng rộng 548–600 px. Giờ thời tiết chuyển xuống dưới chữ giờ khi ô hẹp hơn 600 px (trước là 480 px).

## [0.5.3] - 2026-12-04

### Sửa lỗi

- Ở thẻ phòng trên điện thoại, ô đồng hồ lớn không còn đè lên cột thời tiết: chữ giờ co theo ô, ô hẹp thì thời tiết chuyển xuống dòng dưới. Ô điều hòa rộng cho các nút chế độ xuống dòng thay vì tràn.
- Ở theme sáng của Home Assistant, chữ trạng thái và biểu tượng của ô đang bật (điều hòa, khóa, media, cảnh) dễ đọc.
- Ô xem trước màn hình chờ và Trang chủ sát với panel hơn: dòng trong nhà và hoạt động dùng số thật, dòng chất lượng không khí có tên dải và màu, cung mặt trời tô phần ngày đã qua, cỡ đồng hồ và thanh trái khớp, đèn đang bật ghi "Đang bật" như trên panel.

### Thay đổi

- Blueprint tự cập nhật bỏ qua lượt chạy khi bất kỳ thực thể nào của tích hợp Backup báo đang sao lưu hoặc khôi phục; mô tả nói rõ trường hợp không có tích hợp Backup.

## [0.5.2] - 2026-12-04

### Thêm

- Blueprint **Tự cập nhật**: tới giờ bạn chọn (mặc định 03:00) sẽ cài bản Lumio Panel mới từ Marketplace, gửi thông báo bản cũ và bản mới, và có thể khởi động lại Home Assistant. Bỏ qua lượt chạy khi đang sao lưu hoặc đang có bản cập nhật khác; cài lỗi thì chỉ thông báo. Bật bằng cách tạo automation từ blueprint.
- README có mục Cập nhật: Home Assistant báo bản mới ở **Cài đặt → Cập nhật** khi Lumio Panel được cài từ Marketplace; cài bằng tệp ZIP thì không có báo.
- Màn trạng thái kiểu Lumio cho dashboard: chưa ghép panel nào (ba bước và nút **Thêm panel** cho quản trị viên), panel chưa sẵn sàng, panel mất kết nối (kèm lần cuối thấy máy), đang tải, phòng chưa có thiết bị, và mục không hiển thị được (kèm mã ngắn).
- Công tắc theo từng người dùng **Giao diện Lumio cho dashboard Lumio** trong mục Giao diện. Tắt thì dashboard Lumio theo theme Home Assistant của bạn.

### Thay đổi

- Theme Lumio chỉ áp cho các trang của dashboard Lumio. Dashboard khác và theme mặc định được giữ nguyên.
- Ô xem trước màn hình chờ và bố cục Trang chủ dựng theo đúng quy tắc bố cục của panel (bốn bố cục màn chờ, năm kiểu đồng hồ, lưới Trang chủ xếp theo cột); dòng chất lượng không khí ẩn khi Home Assistant không có số liệu.

### Sửa lỗi

- Chữ tối trên nền tối ở dashboard Lumio khi máy còn theme sáng cũ tên "Lumio".
- Thẻ phòng giữ chữ và biểu tượng dễ đọc ở theme sáng của Home Assistant; ô đồng hồ lớn có cột thời tiết.
- Bước **Add from link** trong hướng dẫn cài ghi địa chỉ GitHub đầy đủ.

## [0.5.1] - 2026-12-04

### Sửa lỗi

- Sửa chuỗi mô tả trường `config` của `set_screensaver` làm hỏng kiểm hassfest (dấu ngoặc nhọn bị đọc thành placeholder).

## [0.5.0] - 2026-12-04

### Thêm

- Kiểu đồng hồ màn chờ cho panel hỗ trợ (app Lumio có khả năng `saver_clock`): danh sách chọn cấu hình `screensaver_clock` gồm Số, Kim, Cung mặt trời, Âm lịch và Số lớn, cùng trường `clock_style` của hành động `set_screensaver`. Panel cũ không có danh sách chọn này, và hành động trả `unsupported` thay vì gửi kiểu đồng hồ.
- Tên tiếng Việt và tiếng Anh cho 13 cảnh màn chờ trong ROM ở danh sách chọn chủ đề màn chờ. Cảnh bản này chưa biết thì hiện nguyên id.
- Mục **Màn chờ** trong card panel chọn cảnh trong lưới ảnh xem trước nhỏ và chọn kiểu đồng hồ trong hàng 5 mặt; cả hai lưu cùng các thay đổi màn chờ khác.
- Thông báo rõ khi panel từ chối cập nhật ROM: ROM cũ hơn ROM đang cài (`ROM_DOWNGRADE`), hoặc không đọc/so được phiên bản ROM (`ROM_VERSION_UNKNOWN`). Thực thể cập nhật ROM hiện lý do trong kết quả lần trước.

### Thay đổi

- Trường `config` của `set_screensaver` nay tùy chọn, nên tự động hóa có thể chỉ đổi kiểu đồng hồ.
- Cài mới thì cảm biến điện áp nguồn và nhiệt độ từng vùng tắt mặc định, vì chúng đổi liên tục và làm đầy recorder. Thực thể đã có giữ nguyên thiết lập. Cảm biến và sự kiện quá nhiệt vẫn bật.
- Kênh firmware chưa có manifest đăng tải chỉ ghi log một lần ở mức info, thay vì cảnh báo mỗi 6 giờ. Kênh ROM, mà bản này cố ý chưa phát, không ghi gì.
- Thực thể cập nhật ROM chỉ gợi ý ROM khi panel báo phiên bản ROM Lumio dạng `x.y.z` (hoặc `x.y.z-dev`) và bản phát hành mới hơn. ROM gốc, panel cũ báo tên bản dựng, hoặc thiếu phiên bản thì hiện không rõ, thay vì gợi ý một bản cập nhật mà panel sẽ từ chối.

## [0.4.0] - 2026-12-03

### Thêm

- Màu chủ đề cho panel hỗ trợ (app Lumio có khả năng `accent`): 16 màu gốc cùng sắc độ và đậm nhạt, đổi trên panel hoặc từ Home Assistant qua Lumio Link. Ba thực thể cấu hình: danh sách chọn `accent` (Màu chủ đề) và giá trị số `accent_shade` (Sắc độ), `accent_tone` (Đậm nhạt). Panel giữ màu dễ đọc và khác màu thiết bị, nên giá trị số có thể dừng ở mức hơi khác mức bạn đặt. Panel cũ không có các thực thể này và giữ màu hổ phách mặc định.
- Card phòng Lumio theo màu chủ đề của panel, kể cả nút gạt công tắc. Không có panel hỗ trợ thì giữ màu hổ phách.
- Màn chờ tùy biến cho panel hỗ trợ: mục **Màn chờ** trong card panel Lumio (xem trước, 5 mẫu, nền cảnh/màu/ảnh, thư viện ảnh có tải lên và hộp duyệt Media, khối theo vùng, cảm biến, kiểu ngày và đêm), danh sách chọn `screensaver_preset` và `screensaver_background`, giá trị số `screensaver_photo_interval`, hành động `set_screensaver`, `add_screensaver_image`, `remove_screensaver_image`, device action **Đổi kiểu màn chờ** và blueprint `screensaver_context.yaml`.

### Thay đổi

- Khi panel chuyển sang màn chờ tùy biến, chủ đề cũ `flat` thành mẫu Cổ điển với kiểu đêm tối hơn; các chủ đề khác thành mẫu Kính & kim loại với cảnh đó.
- Mẫu mặc định Kính & kim loại để khối không khí (AQI) tắt. Bật trong **Màn chờ → Khối**.

### Sửa lỗi

- Các test integration chập chờn (vòng kết nối lại và thời gian của bộ giả lập) nay chạy ổn định.

## [0.3.11] - 2026-12-02

### Sửa lỗi

- Các công cụ protocol chạy riêng lại import được package mà không cần Home Assistant (một lệnh import thêm ở 0.3.9 chạy quá sớm).
- `hacs.json` bỏ khóa `render_readme`, khóa này không còn trong tài liệu HACS.

## [0.3.10] - 2026-12-02

### Sửa lỗi

- Bộ câu lệnh Assist tiếng Việt (`custom_sentences/vi/lumio_panel.yaml`) nay có trong tệp ZIP phát hành. Khi khởi động, integration chép vào `/config/custom_sentences/vi/` nếu chưa có, không ghi đè bản bạn đã sửa. Khởi động lại Home Assistant một lần để Assist nạp câu lệnh.

## [0.3.9] - 2026-12-02

### Thêm mới

- Nút "Thu hồi quyền panel" trên mỗi thiết bị panel. Bấm là panel mất quyền vào Home Assistant ngay, kể cả khi đang offline; panel đang kết nối sẽ hiện màn ghép lại. Entry chờ ghép lại bằng mã 6 số.

### Thay đổi

- User Home Assistant của mỗi panel mang tên phòng ("Lumio Panel <tên> · <phòng>"). Panel đã ghép được đổi tên ở lần kết nối sau, giữ nguyên user và token.

## [0.3.8] - 2026-12-02

### Thêm mới

- Hai công tắc trên mỗi thiết bị panel: "Hiện Cài đặt trên panel" và "Cho phép chỉnh sửa bố cục". Cả hai bật sẵn và chỉ hiện khi panel hỗ trợ.
- Action `lumio_panel.set_edit_visible`, đi kèm lệnh Link `edit_visible`. Panel cũ trả `unsupported`, entry vẫn chạy bình thường.

## [0.3.7] - 2026-12-01

### Sửa lỗi

- Bộ lọc ẩn danh viết quy tắc địa chỉ MAC giống app Lumio (`[-:]`), để cả hai an toàn trên Android 6 và vẫn khớp bộ vector test chung.

## [0.3.6] - 2026-12-01

### Sửa lỗi

- Mục sửa chữa "offline" của panel nay tự biến mất ngay khi panel kết nối lại, kể cả sau khi nạp lại ROM.

### Thay đổi

- Giọng nói: pipeline Lumio gợi ý nay là nhận giọng Google AI với đọc giọng Piper cục bộ. Đo trên máy ảo Home Assistant, PhoWhisper (transformers) hết RAM hoặc treo nên Lumio không gợi ý nữa; nhận giọng cục bộ chỉ được gợi ý là faster-whisper `small-int8` trên máy CPU mạnh. Mục sửa chữa giọng nói tính mọi bộ nhận giọng, kể cả đám mây, và không hiện lại khi đã có đọc giọng cục bộ.

## [0.3.5] - 2026-12-01

### Sửa lỗi

- `lumio_panel.speak` chạy được trên panel không có giọng đọc văn bản tự do: Home Assistant dùng bộ đọc giọng mặc định (ví dụ Piper) theo ngôn ngữ đã chọn rồi phát lên loa panel như một thông báo. Không có bộ đọc giọng thì hành động báo thiếu bộ TTS.
- Panel gửi thanh bên rỗng với bảng chính mặc định `home` không còn bị từ chối bố cục.
- Khóa kiosk dùng được trên panel có cap `kiosk` (bản app Lumio mới).

## [0.3.4] - 2026-12-01

### Sửa lỗi

- Hướng dẫn giọng tiếng Việt cục bộ: PhoWhisper là model transformers, nên add-on Whisper cần `model: custom`, `custom_model_type: transformers` và `language: vi`. Mục sửa chữa, tùy chọn trợ lý giọng nói và `docs/voice-local.vi.md` đã ghi đúng; gợi ý "faster-whisper int8" trước đây là sai.
- Mục sửa chữa giọng cục bộ nay tự biến mất (hoặc hiện lại) ngay khi thêm hoặc gỡ bộ nhận giọng hay đọc giọng, không cần tải lại integration.

## [0.3.3] - 2026-12-01

### Thêm mới

- Hai lựa chọn quyền riêng tư riêng cho mỗi panel: **Gửi số liệu sử dụng định kỳ** (công tắc phân tích cũ, đổi tên) và công tắc mới **Gửi báo cáo lỗi từng lần**, hiện với panel có báo lựa chọn này. Tắt ô nào chỉ xóa dữ liệu của ô đó. Panel cũ vẫn chạy; báo cáo lỗi của panel cũ đi theo lựa chọn số liệu như trước.
- Gợi ý nhận và đọc giọng tiếng Việt cục bộ: tùy chọn trợ lý giọng nói và một mục sửa chữa gợi ý faster-whisper với PhoWhisper (`base` int8 cho ARM hoặc máy nhỏ, `small` int8 cho x86) và giọng Piper `vi_VN-vais1000-medium`, cả hai qua Wyoming. Chỉ gợi ý bộ xử lý cục bộ. Hướng dẫn kèm giấy phép: `docs/voice-local.vi.md` (Piper dùng GPL-3.0, chạy thành dịch vụ riêng).
- Tùy chọn **Tiền điện (EVN)**: chọn cảm biến điện năng; Lumio gửi cho panel có hỗ trợ lượng điện 24 giờ, 30 ngày qua và tiền điện tháng này theo bậc thang sinh hoạt EVN (QĐ 1279/QĐ-BCT, sửa được, VAT chỉnh được). Lệnh Link mới `energy_summary` (hợp đồng C-015); biểu đồ trên panel sẽ có ở bản app sau.
- Chế độ đơn giản (khách): công tắc *Chế độ đơn giản* và action `lumio_panel.set_simple_mode` (kèm 4–6 ô) cho panel có hỗ trợ (hợp đồng C-012). Panel không báo ngược chế độ về, nên công tắc giữ trạng thái Home Assistant gửi gần nhất.

- Sensor chẩn đoán *Nguồn điện* (pin, điện lưới qua mạch giả pin, không có pin) và *Điện áp nguồn* cho panel có báo (hợp đồng C-013). Sensor pin báo không khả dụng khi panel không chạy pin thật.

### Thay đổi

- Quyền riêng tư: kho riêng của tác giả nay giữ báo lỗi và phản hồi 90 ngày, số liệu thô theo ngày 30 ngày (trước là 180 ngày).

### Sửa lỗi

- Panel chạy điện lưới qua mạch giả pin hoặc không có pin cài được bản cập nhật ROM; quy tắc pin 30 % chỉ áp dụng cho pin thật.
- Lưu tùy chọn nguồn cập nhật không còn làm mất các tùy chọn khác của integration.
- Ví dụ trong tài liệu dùng địa chỉ IP dành cho tài liệu (192.0.2.x) và không còn liên kết tới ghi chú nội bộ.

## [0.3.2] - 2026-12-01

### Thêm mới

- Mục sửa chữa khi panel chạy app Lumio quá cũ, không có điều khiển (chỉ Lumio Link v1). Mục tự biến mất khi panel đã cập nhật kết nối lại.
- Mục sửa chữa khi GitHub từ chối token của kho firmware riêng. Mục tự biến mất sau lần kiểm thành công với token mới.
- Tài liệu tham chiếu tiếng Việt và tiếng Anh (`docs/reference.vi.md`): thiết bị và chức năng hỗ trợ, thông số cài đặt và cấu hình, cách cập nhật dữ liệu, tình huống sử dụng, ví dụ, giới hạn đã biết và khắc phục sự cố.
- Dashboard Lumio có dòng ghi công tác giả nhỏ kèm liên kết tới trang tác giả.

### Thay đổi

- Mã integration được chú thích kiểu đầy đủ và kiểm bằng `mypy --strict`. Mọi module có độ phủ test trên 95 %.
- Thang chất lượng: các quy tắc tài liệu, strict typing và độ phủ test đã hoàn thành.

## [0.3.1] - 2026-12-01

### Thêm mới

- Phân tích tôn trọng quyền riêng tư (PLAN-048): panel đã đồng ý trên màn hình sẽ chia sẻ số tổng ẩn danh theo ngày. Mỗi panel có công tắc *Chia sẻ dữ liệu phân tích ẩn danh* để tắt (chỉ bật lại được với chính sách đã đồng ý trên panel). Không kéo, không gửi gì khi chưa đồng ý.
- Phản hồi: mục Sửa chữa mời gửi báo cáo khi panel dừng đột ngột, cập nhật bị hoàn tác hoặc mất kết nối 30 phút. Bảng điều khiển Lumio có tab Phản hồi, thêm action `send_feedback` và `delete_analytics_data`.
- Thông báo hỏi ý kiến một lần, ba ngày sau mỗi bản cập nhật integration.
- Báo cáo chưa gửi được nằm trong hộp thư đi (30 ngày, 5 MB), tải được từ tab Phản hồi.
- Chính sách quyền riêng tư tiếng Việt và tiếng Anh (`docs/PRIVACY.vi.md`).

### Bảo mật

- Dữ liệu cá nhân (IP, MAC, tên Wi-Fi, URL, token, số điện thoại, email, đường dẫn, entity ID) bị xóa khỏi văn bản và log trước khi lưu hoặc gửi. Chẩn đoán chỉ hiện trạng thái đồng ý và số lượng.

## [0.3.0] - 2026-12-01

### Thêm mới

- Camera panel: ảnh chụp `camera.<panel>`, công tắc bật/tắt camera, chọn chế độ (tắt, chuyển động, phát trực tiếp) và số khung hình/giây. Hành động `show_camera` mở camera trên các panel đã chọn.
- Báo động: `alarm_disarm` nhận PIN Lumio hoặc mã báo động của Home Assistant. Blueprint "báo động kích hoạt" gửi cảnh báo khẩn, bật màn hình và đọc thông báo trên mọi panel.
- Trợ lý giọng nói: các bước tùy chọn cho trợ lý Lumio (tên, quy tắc, giọng nhanh hoặc tự nhiên, hội thoại nối tiếp, câu đánh thức qua bộ nhận câu gọi của Home Assistant), hành động `configure_voice` và `end_voice_session`, gói giọng offline gửi tới Lumio Core. Bộ nhận câu gọi do bạn tự cài trên Home Assistant; Lumio không kèm bộ này và không kèm mô hình câu gọi.
- Tự động hóa: device trigger khi chạm thẻ, bật cảnh, giữ để mở khóa, đổi trang, có người và màn chờ; device action và condition; `send_notification` có mức ưu tiên và tag; `backup_config` và `restore_config`. Bốn blueprint được chép vào thư mục blueprint khi cài.
- Thực thể mới `event.<panel>_panel_touch` trên panel có báo chạm, dùng để tạo tự động hóa trong giao diện.
- Trang tình trạng hệ thống (Cài đặt › Hệ thống › Sửa chữa › Thông tin hệ thống) hiện phiên bản, tác giả, giấy phép và số panel đang kết nối.
- Chẩn đoán có thêm khối Giới thiệu với tác giả và giấy phép.
- Thực thể cập nhật báo kết quả lần cuối (đã cài, đã hoàn tác, cứu hộ, lỗi). Thêm kênh gói giọng.
- Luồng cấu hình lại. Ghép lại panel vừa nạp lại vẫn giữ entry và entity ID cũ.

### Thay đổi

- PIN panel nhận từ 4 đến 8 số.
- Thẻ dashboard v4 theo bố cục panel v2 (trang, thanh bên), có lịch sử, dự báo và âm lịch. Băng đỏ **Tải lại** hiện khi bố cục panel bị đổi ở nơi khác.
- Các bước cài đặt và tùy chọn có đánh số và mô tả từng ô bằng tiếng Việt và tiếng Anh.
- Lỗi khi thiết lập (không kết nối được panel, thông tin đăng nhập đã đổi, Home Assistant chưa có địa chỉ nội bộ) đã được dịch.
- Trang thiết bị ghi nhà sản xuất "Lumio · Felix Nguyễn" và có liên kết tới trang tác giả.

### Sửa lỗi

- Trạng thái panel sai định dạng không còn làm ngắt kết nối Link. Integration tự kết nối lại sau lỗi bất ngờ.

### Ghi công

- Lumio Panel do Felix Nguyễn (Nguyễn Tiến Thành) tạo ra. NOTICE, README và mọi tệp mã nguồn ghi tên tác giả; tệp ZIP phát hành nay kèm LICENSE và NOTICE.

## [0.2.0] - 2026-11-23

### Thêm mới

- Dashboard Lumio tự tạo tại `/lumio`, kèm thẻ và theme. Tùy chọn của integration cho phép ẩn hoặc tạo lại dashboard gốc mà vẫn giữ các chỉnh sửa của người dùng.
- Trên panel tương thích: chỉnh theme, bố cục, màn chờ, độ sáng, âm lượng và hiệu ứng âm thanh. Quản trị viên quản lý được Wi-Fi, việc hiện Cài đặt, chế độ kiosk và PIN.
- Ghép nối bằng mã QR hiện trên panel được hỗ trợ, hoặc nhập mã sáu số.

### Thay đổi

- Đổi Wi-Fi phải được xác nhận trên panel. Nếu không kết nối lại được sau khi chuyển, panel trở về mạng cũ.

## [0.1.0]

### Thêm mới

- Cài qua Home Assistant Marketplace cho Core 2026.11.0 trở lên, kèm tệp ZIP phát hành để cài thủ công.
- Tìm panel trong mạng nội bộ và ghép nối WSS bằng mã sáu số qua Lumio Link v1; hỗ trợ WS có chữ ký cho panel đã cài sẵn khóa.
- Điều khiển đèn nền, đọc màn hình và pin, phát hiện chuyển động, nút đánh thức và khởi động lại, gửi thông báo tới panel.
- Thực thể cập nhật ứng dụng Lumio và Lumio Core, có kênh firmware ổn định và beta, bản sao công khai, và tùy chọn truy cập chỉ đọc vào kho firmware riêng.
- Hướng dẫn cài đặt tiếng Anh và tiếng Việt, cùng trình giả lập Python để thử ghép nối, điều khiển và tiến trình cập nhật.

[0.3.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.3.0
[0.2.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.2.0
[0.1.0]: https://github.com/Felix-Nguyen05/lumio-ha/releases/tag/v0.1.0
