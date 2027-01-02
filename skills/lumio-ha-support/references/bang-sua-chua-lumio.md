# Mục của Lumio trong Sửa chữa (Repairs)

Mở tệp này khi: Home Assistant hiện một mục sửa chữa của Lumio Panel. Tệp dài: tìm bằng mã hoặc vài chữ trong câu, đừng đọc hết.

Lấy từ tiện ích 0.10.0.
Chữ trong ngoặc nhọn là chỗ Home Assistant điền tên màn, số bản.
Tiện ích từ 0.9.0 trở về trước gọi màn là "panel" trong các câu này.

## Home Assistant {version} có lỗ hổng bảo mật · home_assistant_holes

Home Assistant {version} has known security holes

Các bản trước {safe} có lỗ hổng nghiêm trọng trong thư viện đọc dữ liệu. Hãy sao lưu, rồi cập nhật Home Assistant lên {safe} trở lên ở **Cài đặt › Hệ thống › Cập nhật**. Cập nhật xong thông báo này tự mất.

## {name}: một màn khác đang ở {host} · wrong_device

{name}: a different panel answers at {host}

Home Assistant kết nối được tới {host} nhưng màn Lumio ở đó không phải {name}. Thường do router cấp địa chỉ IP mới cho màn. Cứ để {name} bật: Home Assistant thường tự tìm lại sau vài phút và thông báo này tự mất. Sau 10 phút vẫn còn? Xem địa chỉ hiện tại trên màn ở `Cài đặt › Máy và cập nhật › Thông tin máy`, rồi mở tích hợp Lumio Panel, chọn **Cấu hình lại** và nhập địa chỉ đó. Nếu {name} vừa được cài lại, hãy bấm **Thêm** ở thẻ Lumio Panel vừa được phát hiện, rồi chọn {name} khi được hỏi.

## {name} gặp sự cố ({problem}) · panel_problem_feedback

{name} had a problem ({problem})

Màn Lumio báo sự cố: **{problem}** (crash = ứng dụng dừng, anr = không phản hồi, ota_error = cập nhật lỗi, boot_loop = khởi động lặp, offline = mất kết nối hơn 30 phút). Màn có thể khởi động lại hoặc bỏ lỡ lệnh cho tới khi được sửa. Bấm **Gửi** để gửi báo cáo cho tác giả Lumio: ghi chú của bạn bên dưới, phiên bản app/HA và, nếu là crash, stack trace đã lọc. Tick ô để kèm log cảnh báo gần đây; địa chỉ IP/MAC, tên Wi-Fi, token, URL và entity ID được xóa trước khi gửi. Chọn **Bỏ qua** thì không gửi gì. Đừng ghi thông tin cá nhân.

## {name} đã quay về ROM {from} · rom_rolled_back_install

{name} went back to ROM {from}

ROM {version} chưa cài được nên màn Lumio đã quay về bản trước. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## {name} đã quay về ROM {from} · rom_rolled_back_menu

{name} went back to ROM {from}

Có người đã chọn “Khôi phục bản trước” trong menu khôi phục của màn Lumio, nên ROM {version} được gỡ. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## {name} đã quay về ROM {from} · rom_rolled_back_hang

{name} went back to ROM {from}

Màn Lumio không khởi động được với ROM {version} nên đã quay về bản trước. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## {name} đã quay về ROM {from} · rom_rolled_back_health

{name} went back to ROM {from}

ROM {version} khởi động được nhưng Lumio chạy không ổn, nên màn Lumio đã quay về bản trước. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## {name} đã quay về ROM {from} · rom_rolled_back_key

{name} went back to ROM {from}

Sau khi lên ROM {version}, màn Lumio không đọc được liên kết với Home Assistant nên đã quay về bản trước. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## {name} đã quay về ROM {from} · rom_rolled_back_unknown

{name} went back to ROM {from}

Màn Lumio đã bỏ ROM {version} và quay về bản trước. Chưa rõ lý do. Màn đang chạy ROM {from} và sẽ không cài lại {version}. Khi có bản mới hơn, Home Assistant vẫn báo như thường. Mục này tự mất khi màn chạy ROM khác.

## Không đủ chỗ cho bản ROM Lumio mới · rom_no_space

Not enough space for the new Lumio ROM

Home Assistant chưa tải được ROM mới cho màn Lumio. Hãy giải phóng ít nhất {missing} MB trên ổ của Home Assistant; trong vòng 6 giờ sau đó nó tự tải. Màn cũng tự lấy ROM qua internet được: mở **Cài đặt › Cập nhật** trên màn. Mục này tự biến mất khi tải xong.

## Kiểm tra VAT của tiền điện · vat_cut_ended

Check the VAT in your electricity cost

Lumio đang cộng VAT 8 % vào tiền điện. Mức giảm này có hạn đến hết 31/12/2026, nên hóa đơn lập từ 01/01/2027 có thể tính 10 %. Hãy xem mức VAT trên hóa đơn tiền điện lập từ 01/01/2027 rồi chọn. Chưa có hóa đơn đó thì cứ để mục này lại. Muốn đổi sau, mở tích hợp Lumio Panel, chọn **Cấu hình › Tiền điện (EVN)**.

## Lumio chưa biết nhà có bán điện · grid_export_not_declared

Lumio does not know that this home sells power

Nhà đang đẩy điện lên lưới nhưng chưa khai với Lumio, nên số kWh nhà dùng hôm nay trên màn Lumio cao hơn thật. Chọn cách hợp với nhà bạn: - **Nhà không có điện mặt trời hay pin lưu trữ:** có lẽ cảm biến báo ngược chiều. Nếu Lumio lấy số từ bảng Năng lượng, mở mục lưới điện trong bảng đó, ở phần kiểu đo công suất chọn loại đảo chiều (**Inverted**). Nếu bạn tự chọn cảm biến, bật **Đảo chiều công suất lưới**. - **Số lấy từ bảng Năng lượng:** thêm cảm biến điện năng trả về lưới vào bảng đó. - **Bạn tự chọn cảm biến:** chọn cảm biến cho ô **Lưới điện: điện năng bán**. Không có thì bật **Nhà có bán điện lên lưới**; màn sẽ để trống số nhà dùng hôm nay. Các ô này nằm trong tích hợp Lumio Panel, **Cấu hình › Cảm biến năng lượng**. Khai đúng rồi thì mục này tự mất.

## {name} vẫn dùng kênh cập nhật {panel} · update_channel_mismatch

{name} still uses the {panel} update channel

Home Assistant đã đặt kênh **{channel}** cho {name} nhưng màn Lumio vẫn dùng **{panel}**. Màn có thể cài bản khác với bản Home Assistant đang mời. Hãy khởi động lại màn, Home Assistant sẽ đặt lại kênh. Nếu bạn muốn dùng **{panel}**, mở tích hợp Lumio Panel rồi chọn kênh đó ở **Cấu hình › Nguồn firmware**. Mục này tự mất khi hai bên khớp.

## {name}: app Lumio {version} trên màn quá cũ để điều khiển · outdated_firmware

{name}: panel app {version} is too old for controls

{name} đang chạy app Lumio {version}, chỉ hỗ trợ các tính năng Lumio Link cơ bản. Chủ đề, bố cục, màn chờ, âm lượng, Wi-Fi và PIN sẽ chưa dùng được cho tới khi bạn cài app Lumio mới nhất từ thực thể cập nhật **App Lumio** của màn. Mục này tự biến mất khi màn cập nhật xong và kết nối lại.

## GitHub từ chối token firmware Lumio · github_token_rejected

GitHub rejected the Lumio firmware token

Lumio không đọc được kho firmware riêng vì GitHub từ chối token (hết hạn hoặc đã thu hồi). Tạo token chỉ đọc mới, rồi mở integration Lumio Panel, chọn **Cấu hình › Nguồn firmware** và dán vào. Trong lúc đó cập nhật từ bản mirror công khai vẫn hoạt động.

## Gemini Live đã hết lượt · live_quota

Gemini Live has run out of requests

Google báo khóa Gemini đã hết lượt trò chuyện trực tiếp. Trong một giờ tới các màn dùng trợ lý Lumio thường, lệnh trong nhà vẫn chạy. Gặp thường xuyên thì mở trang hạn mức của khóa trong Google AI Studio để xem giới hạn, hoặc tắt trò chuyện trực tiếp trong cài đặt trợ lý. Thông báo này tự biến mất khi gọi lại được.

## Cài nhận và đọc giọng cho Lumio · local_voice_suggested

Set up speech for Lumio

Trợ lý giọng nói Lumio chưa có bộ đọc giọng cục bộ hoặc chưa có bộ nhận giọng nào trên Home Assistant này. Thêm **Piper** (Wyoming) với giọng `{tts_voice}` để đọc. Để nhận giọng, bộ nhận giọng Google AI chạy được trên mọi máy chủ. Muốn nhận giọng cục bộ thì dùng add-on **Whisper** với `model: {stt_model}` và `language: vi`; cách này cần CPU mạnh (nên đọc xong câu 2 giây trong dưới 5 giây, máy ảo nhỏ quá chậm). Sau đó chọn cả hai trong pipeline Assist của Lumio. Piper dùng giấy phép GPL-3.0 và chạy thành dịch vụ riêng; Lumio không đóng gói Piper. Thông báo này tự biến mất khi đã có bộ đọc giọng cục bộ và một bộ nhận giọng bất kỳ.

## Cài giọng đọc cho trợ lý Lumio · local_voice_install

Install a voice for the Lumio assistant

Trợ lý đang đọc bằng giọng qua Internet. Piper là ứng dụng của chính Home Assistant, đọc bằng giọng chạy ngay trên máy chủ này: nhanh hơn và không cần Internet. Lumio sẽ cài Piper từ kho ứng dụng của Home Assistant rồi nối vào, mất vài phút. Piper dùng giấy phép GPL-3.0 và không nằm trong Lumio.

## Gọi “Okay Nabu” cần openWakeWord · wake_word_engine_missing

“Okay Nabu” needs openWakeWord

Đã bật câu gọi cho một máy Lumio, nhưng Home Assistant này chưa có gì để nghe câu gọi. Lumio sẽ cài openWakeWord từ kho ứng dụng của Home Assistant rồi nối vào, mất vài phút. Mô hình câu gọi của openWakeWord chỉ cho dùng phi thương mại (CC BY-NC-SA 4.0) và không nằm trong Lumio.

## Gọi “Okay Nabu” cần openWakeWord · wake_word_engine_missing_manual

“Okay Nabu” needs openWakeWord

Đã bật câu gọi cho một máy Lumio, nhưng Home Assistant này chưa có gì để nghe câu gọi. Bản cài đặt này không có kho ứng dụng: hãy chạy openWakeWord bằng container rồi thêm vào bằng tích hợp **Wyoming Protocol**. Lumio tự dùng khi có. Trong lúc chờ, dùng nút micro trên máy.

## {name} nhận kết nối nhưng không trả lời · tuya_silent

{name} accepts a connection but does not answer

Lumio nối được tới {name} trong mạng nhà nhưng thiết bị không trả lời. Thường do một trong hai lý do: - Thiết bị vừa được ghép lại trong app Tuya nên khóa đã đổi. Mở `Cài đặt › Thiết bị & dịch vụ › Lumio Panel`, ở mục Tuya chọn **Cấu hình lại** và quét lại mã. - LocalTuya, Tuya Local hoặc một app khác đang giữ kết nối. Tắt bên đó, vì phần lớn thiết bị chỉ nhận một kết nối. Thông báo này tự mất khi thiết bị trả lời lại.
