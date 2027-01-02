# Câu báo lỗi của Lumio

Mở tệp này khi: khách chép lại một dòng báo lỗi của Lumio, hoặc nhật ký có mã lỗi lumio_panel. Tệp dài: tìm bằng mã hoặc vài chữ trong câu, đừng đọc hết.

Lấy từ tiện ích 0.10.0.
Chữ trong ngoặc nhọn là chỗ Home Assistant điền tên màn, số bản.
Tiện ích từ 0.9.0 trở về trước gọi màn là "panel" trong các câu này.

## Báo lỗi khi bấm nút hoặc chạy hành động

| Mã | Tiếng Việt | English |
|---|---|---|
| `timer_length` | Hẹn giờ từ 1 giây tới 100 giờ. | Set a timer between 1 second and 100 hours. |
| `too_many_messages` | Nhắn quá nhiều lần trong một phút. Chờ giây lát rồi thử lại. | Too many messages in one minute. Wait a moment, then try again. |
| `too_many_timers` | Màn này đang chạy {most} hẹn giờ. Hủy bớt một cái rồi thử lại. | This panel already has {most} timers running. Cancel one first. |
| `admin_only` | Chỉ quản trị viên Home Assistant mới làm được việc này. Hãy dùng tài khoản quản trị hoặc chạy bằng tự động hóa. | Only a Home Assistant administrator can do this. Use an administrator account or run it from an automation. |
| `other_panel` | Một màn Lumio không được làm việc này trên màn khác. Hãy chạy bằng tự động hóa hoặc tài khoản quản trị. | One Lumio panel cannot do this on another panel. Run it from an automation or an administrator account. |
| `board_unknown` | Không xác định được đời máy (V1s Ver 1 hay V1s Ver 2) nên chưa thể cập nhật ROM. Hãy cập nhật ứng dụng Lumio trên máy rồi thử lại. | Cannot tell the device model (V1s Ver 1 or V1s Ver 2), so the ROM cannot be updated yet. Update the Lumio app on the device, then try again. |
| `stale_revision` | Bố cục trên màn Lumio đã thay đổi. Hãy kiểm tra bố cục hiện tại rồi thử lại. | The panel layout changed. Review its current layout and try again. |
| `template_order` | Danh sách phải có đủ ID của các mẫu đã lưu, mỗi ID đúng một lần. | Template IDs must include every saved template exactly once. |
| `template_size` | Bộ mẫu quá lớn để gửi trong một khung Lumio Link. | The template collection is too large to send in a Lumio Link frame. |
| `install_failed` | Màn Lumio chưa cài được bản cập nhật. Để xem lý do, mở Cài đặt trên màn, vào mục Cập nhật. | The panel did not install the update. To see why, open Settings on the panel, then Updates. |
| `update_rolled_back` | Màn Lumio đã quay về bản trước và sẽ không tự cài lại bản vừa gỡ. | The panel went back to the previous version. It will not reinstall the removed one by itself. |
| `needs_cable` | Bản này cần ROM mới hơn trên màn Lumio. Hãy nạp bằng cáp một lần với LumioFlasher. Màn vẫn chạy bình thường với bản hiện tại. | This version needs a newer Lumio ROM on the panel. Flash it by cable once with LumioFlasher. The panel still works normally on its current version. |
| `rom_blocked` | Màn Lumio đã bỏ bản này để quay về bản trước nên không cài lại. Bản mới hơn vẫn cài được. | The panel left this version to go back to the previous one, so it will not install it again. Newer versions can still be installed. |
| `rom_recovery_e1` | Lần cập nhật gần nhất chưa cài được (mã E1). Màn Lumio vẫn dùng bản trước. Hãy thử lại sau; nếu vẫn lỗi, nạp bằng LumioFlasher. | The last update could not be installed (code E1). The panel still uses the previous version. Try again later; if it still fails, use LumioFlasher. |
| `rom_recovery_e2` | Lần cập nhật gần nhất chưa cài được, và màn Lumio đã gặp lỗi khi khôi phục bản trước (mã E2). Nếu màn chạy không ổn, nạp bằng LumioFlasher. | The last update could not be installed, and the panel had trouble restoring the previous version (code E2). If it does not run well, use LumioFlasher. |
| `rom_recovery_e3` | Không khôi phục được bản trước (mã E3). Màn Lumio vẫn dùng bản hiện tại. Nếu màn chạy không ổn, nạp bằng LumioFlasher. | The previous version could not be restored (code E3). The panel still uses the current version. If it does not run well, use LumioFlasher. |
| `rom_recovery_e4` | Lần cập nhật gần nhất bị dở dang vì màn Lumio không đọc được bộ nhớ (mã E4). Nếu màn chạy không ổn, nạp bằng LumioFlasher. | The last update was left unfinished because the storage could not be read (code E4). If the panel does not run well, use LumioFlasher. |
| `rom_recovery_e5` | Màn Lumio chưa cập nhật ROM qua mạng được (mã E5). Hãy nạp bằng cáp với LumioFlasher một lần, sau đó cập nhật như thường. | This panel cannot update its ROM over the network yet (code E5). Flash it once over a cable with LumioFlasher, then update as usual. |
| `clock_not_set` | Màn Lumio chưa có giờ đúng, thường là do vừa mất điện, nên chưa cập nhật ROM. Màn không bị hỏng. Hãy nối Internet hoặc Home Assistant để màn lấy giờ; đêm tới màn sẽ tự thử lại. | The panel does not have the correct time yet, usually after a power cut, so the ROM was not updated. Nothing is broken. Connect it to the internet or Home Assistant to get the time; it will try again the next night. |
| `rom_downgrade` | Màn Lumio từ chối ROM này vì cũ hơn ROM đang cài. | The panel refused this ROM because it is older than the installed one. |
| `rom_not_published` | Chưa có bản ROM cập nhật qua mạng cho màn Lumio này. Màn vẫn dùng bình thường. | No ROM update over the network has been released for this panel yet. The panel keeps working as usual. |
| `rom_version_unknown` | Màn Lumio từ chối cập nhật ROM vì không đọc hoặc không so được phiên bản ROM (ví dụ ROM gốc). Hãy nạp Lumio bằng LumioFlasher. | The panel refused the ROM update because it cannot read or compare the ROM version (for example a stock ROM). Flash Lumio with LumioFlasher instead. |
| `update_not_started` | Màn Lumio chưa bắt đầu cập nhật: màn đang bận hoặc đã có phiên bản này. Hãy thử lại sau một phút. | The panel did not start the update: it was busy, or it already has this version. Try again in a minute. |
| `install_timeout` | Hết thời gian chờ màn Lumio xác nhận phiên bản mới. | Timed out waiting for the panel to report the new version. |
| `command_failed` | Màn Lumio không thực hiện được lệnh. | The panel could not complete the command. |
| `device_not_found` | Chọn thiết bị Lumio. | Select a Lumio device. |
| `not_loaded` | Màn Lumio đang ngoại tuyến. | The panel is offline. |
| `unsupported` | Màn Lumio chưa hỗ trợ thao tác này. | This panel does not support the action. |
| `restart_unsupported` | Màn này chưa khởi động lại được từ Home Assistant. Hãy cập nhật màn lên Lumio 1.2.2. | This panel cannot be restarted from Home Assistant yet. Update the panel to Lumio 1.2.2. |
| `restart_just_started` | Màn này vừa khởi động xong. Chờ 5 phút rồi thử lại, hoặc khởi động lại trong Cài đặt trên màn. | This panel has only just started. Wait 5 minutes and try again, or restart it in Settings on the panel. |
| `restart_updating` | Màn này đang cài bản cập nhật, khởi động lại lúc này có thể làm hỏng bản cài. Chờ cài xong rồi thử lại. | This panel is installing an update, and a restart now could break it. Try again when the update is done. |
| `restart_alarm` | Màn này đang báo động hoặc có người gọi giúp. Xong việc đó rồi hãy khởi động lại. | An alarm or a call for help is going on at this panel. Restart it when that is over. |
| `screenshot_busy` | Màn này đang ở phần cài đặt lần đầu, hoặc đang chụp dở một ảnh khác. Chờ một chút rồi chụp lại. | This panel is being set up or is still taking another picture. Try again in a moment. |
| `screen_off` | Màn này đang tắt nên không có gì để chụp. Hãy bật màn rồi thử lại. | The screen of this panel is off, so there is nothing to see. Turn it on and try again. |
| `unknown_command` | Màn Lumio không nhận diện được lệnh. | The panel does not recognize the command. |
| `invalid_args` | Kiểm tra giá trị và thử lại. | Check the values and try again. |
| `insecure_transport` | Kênh bảo mật không khả dụng. | The secure channel is unavailable. |
| `busy` | Màn Lumio đang chờ xử lý yêu cầu trước. | A panel request is already pending. |
| `not_authenticated` | Ghép nối lại với màn Lumio. | Pair with the panel again. |
| `disconnected` | Màn Lumio đã ngắt kết nối. | The panel disconnected. |
| `timeout` | Màn Lumio không phản hồi kịp thời. | The panel did not respond in time. |
| `wifi_declined` | Người dùng đã từ chối đổi Wi-Fi trên màn Lumio. | The change was declined on the panel. |
| `wifi_timeout` | Đã hết thời gian xác nhận Wi-Fi. | Wi-Fi confirmation timed out. |
| `critical_unsupported` | Màn Lumio chưa hỗ trợ thông báo khẩn hoặc nhãn. Hãy cập nhật app Lumio. | This panel does not support critical alerts or tags yet. Update the Lumio app. |
| `backup_unsupported` | Màn Lumio chưa hỗ trợ sao lưu từ Home Assistant. | This panel does not support backups from Home Assistant yet. |
| `backup_missing` | Chưa có bản sao lưu của màn Lumio này. | There is no backup for this panel yet. |
| `backup_copy_missing` | Bản lưu này không còn nữa. Hãy tải lại trang rồi chọn bản khác. | That copy is not there any more. Reload the page and choose another one. |
| `backup_previous_missing` | Màn Lumio này chỉ có một bản sao lưu, chưa có bản trước đó. Tắt ô "Dùng bản sao lưu trước đó" để khôi phục bản đang có. | This panel has only one backup, so there is no previous one. Turn off "Use the previous backup" to restore the one it has. |
| `backup_failed` | Sao lưu hoặc khôi phục cấu hình màn Lumio thất bại. | Backing up or restoring the panel settings failed. |
| `page_unsupported` | Màn Lumio chưa hỗ trợ mở trang từ Home Assistant. | This panel cannot open pages from Home Assistant yet. |
| `voice_no_key` | Hãy nhập khóa API Google AI Studio trước. | Enter a Google AI Studio API key first. |
| `voice_invalid_key` | Google từ chối khóa API này. Chép lại khóa từ aistudio.google.com. | Google rejected this API key. Copy it again from aistudio.google.com. |
| `voice_cannot_connect` | Không kết nối được Google AI. Kiểm tra mạng của Home Assistant rồi thử lại. | Cannot reach Google AI. Check the internet connection of Home Assistant and try again. |
| `voice_not_ready` | Trợ lý giọng nói chưa sẵn sàng. Chờ giây lát rồi thử lại. | The voice assistant is not ready yet. Wait a moment and try again. |
| `voice_reader_gone` | Home Assistant không còn giọng này. Mở lại danh sách rồi chọn giọng khác. | Home Assistant no longer has this voice. Open the list again and pick another one. |
| `voice_gemini_read_only` | Mục Google Gemini này là của bạn nên Lumio không sửa. Hãy đổi hướng dẫn của trợ lý ở Cài đặt › Thiết bị & dịch vụ › Google Gemini, hoặc nhập khóa chưa có mục Gemini nào. | This Google Gemini entry is yours, so Lumio does not change it. Edit the assistant's instructions in Settings › Devices & services › Google Gemini, or enter a key that has no Gemini entry yet. |
| `voice_gemini_no_agent` | Khóa này thuộc mục Google Gemini của bạn nhưng mục đó chưa có trợ lý hội thoại (conversation agent). Hãy thêm ở Cài đặt › Thiết bị & dịch vụ › Google Gemini rồi lưu lại ở đây. | This key belongs to your own Google Gemini entry, which has no conversation agent. Add one in Settings › Devices & services › Google Gemini, then save here again. |
| `voice_unlock_refused` | Không được mở {entity} bằng giọng nói. Muốn mở, hãy chạm trên màn hình. | Voice may not open {entity}. To open it, touch the screen. |
| `alarm_code_missing` | Báo động này cần mã nhưng chưa lưu mã. Thêm mã ở Lumio › Cấu hình › Bảo mật, hoặc nhập mã báo động trên màn Lumio. | This alarm needs a code and none is stored. Add it in Lumio › Configure › Security, or enter the alarm code on the panel. |
| `auth_changed` | Màn Lumio không còn chấp nhận thông tin đã lưu. Hãy ghép nối lại. | The panel no longer accepts the saved credentials. Pair it again. |
| `panel_unavailable` | Không kết nối được màn Lumio trong mạng nội bộ. | The panel is not reachable on the local network. |
| `ha_url_unavailable` | Home Assistant chưa có địa chỉ nội bộ để màn Lumio kết nối. Đặt ở Cài đặt › Hệ thống › Mạng. | Home Assistant has no local URL the panel can reach. Set one under Settings › System › Network. |
| `panel_user_invalid` | Tài khoản dùng cho màn Lumio phải đang hoạt động và không phải quản trị viên. | The Lumio panel user must be active and must not be an administrator. |
| `credentials_rejected` | Màn Lumio không chấp nhận thông tin đăng nhập Home Assistant. | The panel did not accept the Home Assistant credentials. |
| `analytics_consent_on_panel` | Chỉ bật chia sẻ lần đầu được trên chính màn Lumio, nơi hiển thị chính sách quyền riêng tư. Ở đây bạn có thể tắt bất cứ lúc nào. | Sharing can only be turned on for the first time on the panel itself, where the privacy policy is shown. You can turn it off here at any time. |
| `tts_unavailable` | Không có bộ đọc giọng nào đọc được tin này. Hãy cài một bộ TTS (ví dụ Piper) cho ngôn ngữ này. | No text-to-speech engine can read this message. Set up a TTS engine (for example Piper) for this language. |
| `panel_revoked` | Quyền của màn Lumio này đã bị thu hồi từ Home Assistant. Hãy ghép lại màn để dùng tiếp. | Access for this panel was revoked from Home Assistant. Pair the panel again to restore it. |
| `panel_offline` | Màn Lumio đang offline. Đánh thức màn hoặc kiểm tra mạng rồi thử lại. | The panel is offline. Wake it or check its network, then try again. |
| `saver_stale` | Màn chờ vừa được đổi ngay trên màn Lumio. Đọc lại thiết lập hiện tại rồi thử lại. | The screensaver changed on the panel meanwhile. Read the current settings and try again. |
| `storage_full` | Màn Lumio hết chỗ chứa ảnh. Xóa bớt ảnh rồi thử lại. | The panel has no room for more photos. Remove some photos and try again. |
| `too_large` | Ảnh quá lớn. Dùng ảnh dưới 15 MB và 40 megapixel. | This photo is too large. Use a photo under 15 MB and 40 megapixels. |
| `unsupported_type` | Tệp này không phải ảnh được hỗ trợ. Dùng ảnh JPEG, PNG hoặc WebP. | This file is not a supported photo. Use a JPEG, PNG or WebP image. |
| `library_full` | Màn Lumio đã có 24 ảnh. Xóa một ảnh trước khi thêm ảnh mới. | The panel already has 24 photos. Remove one before adding another. |
| `not_found` | Không tìm thấy màn Lumio hoặc ảnh. | The panel or photo was not found. |
| `layout_v3_unsupported` | Màn Lumio chưa hỗ trợ bố cục lưới mịn, hãy cập nhật Lumio Panel ≥ 0.5.6. | The panel does not support the fine-grid layout yet. Update Lumio Panel to 0.5.6 or later. |
| `voice_test_no_answer` | Trợ lý chưa trả lời. | The assistant did not answer. |
| `voice_test_no_sound` | Máy chưa phát được câu trả lời. | The panel could not play the answer. |
| `copy_panel_offline` | Màn Lumio đang tắt hoặc mất mạng nên phần này chưa đổi. Kiểm tra nguồn điện và mạng của màn rồi chạy lại. | The panel is off or not connected, so this part was not changed. Check its power and network, then run this again. |
| `copy_unsupported` | Màn Lumio chưa hỗ trợ phần này nên phần này được bỏ qua. Cập nhật app Lumio trên màn rồi chạy lại. | The panel does not support this part yet, so it was skipped. Update the Lumio app on the panel, then run this again. |
| `copy_layout_v3_unsupported` | Màn nhận chưa hiện được bố cục lưới mịn của màn nguồn nên bố cục không được chép. Cập nhật Lumio Panel lên 0.5.6 trở lên rồi chạy lại. | The target panel cannot show the source panel's fine-grid layout yet, so the layout was not copied. Update Lumio Panel to 0.5.6 or later, then run this again. |
| `copy_stale_revision` | Có người vừa sửa phần này trên màn Lumio nên phần này chưa đổi. Chờ sửa xong rồi chạy lại. | Someone just edited this part on the panel, so it was not changed. Wait until they finish, then run this again. |
| `copy_library_full` | Mỗi màn Lumio chỉ giữ được 24 ảnh, chép thêm sẽ vượt mức này nên phần này chưa đổi. Xóa bớt ảnh rồi chạy lại. | A panel can keep only 24 photos and this would go over that, so this part was not changed. Remove some photos, then run this again. |
| `copy_storage_full` | Màn nhận không đủ chỗ chứa ảnh nên phần này chưa đổi. Xóa bớt ảnh trên màn nhận rồi chạy lại. | The target panel has no room for the photos, so this part was not changed. Remove some photos from the target panel, then run this again. |
| `copy_not_found` | Không tìm thấy màn Lumio hoặc ảnh cần dùng. Kiểm tra màn đã chọn; nếu ảnh đã bị xóa, chọn ảnh khác trên màn nguồn rồi chạy lại. | The panel or a photo it needs was not found. Check the panels you selected; if a photo was deleted, choose another one on the source panel, then run this again. |
| `copy_timeout` | Màn Lumio không trả lời kịp nên chưa rõ phần này đã đổi hay chưa. Chạy xem trước: phần nào đã chép xong sẽ báo là giống nhau. | The panel did not answer in time, so it is not clear whether this part changed. Run a preview: parts that were copied are reported as the same. |
| `copy_command_failed` | Màn Lumio không áp dụng được phần này. Chạy lại; nếu vẫn lỗi, khởi động lại màn rồi thử tiếp. | The panel could not apply this part. Run this again; if it still fails, restart the panel and try once more. |
| `copy_layout_too_large` | Bố cục của màn nguồn quá lớn nên không gửi được. Bớt thẻ hoặc trang trên màn nguồn rồi chạy lại. | The source panel's layout is too large to send. Remove some cards or pages on the source panel, then run this again. |
| `copy_device_images_skipped` | Ảnh thêm ngay trên màn nguồn không chép được ({count} ảnh). Muốn dùng chúng ở màn khác, hãy thêm các ảnh đó từ Home Assistant. | Photos added directly on the source panel cannot be copied ({count}). To use them on other panels, add them from Home Assistant. |
| `copy_target_device_images` | Chép màn chờ sẽ xóa hẳn ảnh thêm ngay trên màn nhận ({count} ảnh) nên màn chờ chưa được chép. Nếu đồng ý mất các ảnh này, bật “Cho phép mất ảnh trên màn nhận” rồi chạy lại. | Copying the screensaver would permanently delete photos added directly on the target panel ({count}), so it was not copied. If you agree to lose them, turn on “Allow losing photos on the target panels”, then run this again. |
| `copy_scene_missing` | Màn nhận không có cảnh mà màn nguồn đang dùng làm màn chờ nên màn chờ chưa được chép. Chọn cảnh khác trên màn nguồn, hoặc cập nhật màn nhận, rồi chạy lại. | The target panel does not have the screensaver scene used on the source panel, so the screensaver was not copied. Choose another scene on the source panel, or update the target panel, then run this again. |
| `copy_entities_other_area` | Bố cục có thẻ của phòng khác với phòng của màn nhận ({count} thẻ). Thẻ vẫn được chép; sau đó bạn có thể đổi thẻ trên màn nhận. | The layout has cards from an area other than the target panel's ({count}). They are still copied; you can change them on the target panel afterwards. |
| `copy_undo_missing` | Màn Lumio này không còn điểm hoàn tác: chưa chép lần nào, đã hoàn tác rồi, hoặc lần chép đã quá {days} ngày. Muốn đổi cấu hình, hãy chép từ một màn khác. | This panel has no copy to undo: nothing was copied to it, the copy was already undone, or it is more than {days} days old. To change its settings, copy from another panel. |
| `copy_changed_since_copy` | Màn Lumio đã được sửa sau lần chép nên chưa hoàn tác gì. Nếu đồng ý bỏ các sửa đổi đó, bật “Hoàn tác dù màn đã đổi” rồi chạy lại. | The panel was edited after the copy, so nothing was undone. If you agree to lose those edits, turn on “Undo even if the panel changed”, then run this again. |
| `copy_device_images_lost` | Ảnh thêm ngay trên màn nhận sẽ bị xóa hẳn ({count} ảnh). Hoàn tác không lấy lại được; hãy lưu các ảnh này ở nơi khác trước khi chép. | Photos added directly on the target panel will be permanently deleted ({count}). Undo cannot bring them back; save them elsewhere before copying. |
| `copy_scene_kept` | Màn nhận không có cảnh màn chờ của màn nguồn nên giữ cảnh đang có. Phần còn lại của màn chờ vẫn được chép, bạn không cần làm gì thêm. | The target panel does not have the source panel's screensaver scene, so it keeps its own. The rest of the screensaver is still copied; you do not need to do anything. |
| `copy_entities_missing` | Bố cục có thẻ trỏ tới thiết bị không còn trong Home Assistant ({count} thẻ). Thẻ vẫn được chép; hãy gỡ hoặc đổi chúng trên màn Lumio. | The layout has cards for devices that are no longer in Home Assistant ({count}). They are still copied; remove or change them on the panel. |
| `copy_model_differs` | Hai màn Lumio khác đời máy hoặc khác phiên bản nên bố cục có thể trông hơi khác. Hãy xem lại trên màn nhận sau khi chép. | The two panels are different models or versions, so the layout may look slightly different. Check the target panel after copying. |
| `copy_disk_error` | Home Assistant không ghi được tệp nên phần này chưa đổi. Kiểm tra dung lượng trống của Home Assistant rồi chạy lại. | Home Assistant could not write a file, so this part was not changed. Check its free disk space, then run this again. |
| `tuya_unreachable` | Không tới được {name} trong mạng nhà. Kiểm tra điện và Wi-Fi của thiết bị. | {name} cannot be reached on the home network. Check its power and Wi-Fi. |
| `tuya_lost` | Mất dữ liệu thiết bị Tuya đã lưu. Mở mục Tuya, chọn Cấu hình lại để quét lại. | The saved Tuya devices are gone. Open the Tuya entry and choose Reconfigure to scan again. |
| `live_first_time` | Chưa bật được trò chuyện trực tiếp. Lần đầu, hãy bật trên màn Lumio ở Cài đặt › Âm thanh › Trợ lý giọng nói, hoặc trong trang Màn Lumio ở Home Assistant, mục Âm thanh. Ở đó có ba điều cần biết trước khi dùng. Những lần sau bật được từ công tắc này. | Live conversation is not on yet. The first time, turn it on from the Lumio screen in Settings › Sound › Voice assistant, or from the page of this screen in Home Assistant, under Sound. Three things to know before use are shown there. After that this switch works too. |
| `voice_wake_short` | Câu gọi riêng cần từ hai tiếng trở lên và đủ dài, ví dụ "Xin chào Lumio". Câu ngắn dễ bị gọi nhầm. | A phrase of your own needs two words or more, such as "Xin chào Lumio". Short ones wake the assistant by mistake. |
| `voice_wake_typed` | Bộ nghe câu gọi trong Home Assistant chỉ nhận câu có trong danh sách. Muốn gõ câu riêng, cài thêm bộ nghe Alkove trước. | The wake word engine in Home Assistant only hears the phrases of the list. To type one of your own, add the Alkove engine first. |

## Báo lỗi khi ghép màn

| Mã | Tiếng Việt | English |
|---|---|---|
| `rate_limited` | Vui lòng chờ 30 giây rồi nhập mã mới đang hiển thị trên màn. | Wait 30 seconds, then enter the current code from the panel. |
| `cannot_connect` | Không thể kết nối đến màn. Kiểm tra địa chỉ và kết nối mạng. | Cannot connect to the panel. Check the address and network connection. |
| `invalid_code` | Mã ghép nối sai. Nhập mã đang hiển thị trên màn. | Incorrect pairing code. Enter the code displayed on the panel. |
| `too_many_attempts` | Đã thử sai quá nhiều lần. Nhập mã mới trên màn. | Too many attempts. Enter the new code displayed on the panel. |
| `pairing_closed` | Mở mục Ghép nối với Home Assistant trên màn rồi thử lại. | Open Pair with Home Assistant on the panel and try again. |
| `invalid_auth` | Màn không chấp nhận khóa. Kiểm tra khóa được cấp cho màn. | Panel authentication failed. Check the key provisioned for this panel. |
| `unsupported_api` | Phiên bản Lumio Link của màn chưa được hỗ trợ. | This panel uses an unsupported version of Lumio Link. |
| `unknown` | Đã xảy ra lỗi khi kết nối với màn. | An unexpected error occurred while connecting to the panel. |
| `wrong_device` | Địa chỉ này là một màn khác. Nhập địa chỉ hiện trên màn đã ghép ở "Cài đặt › Máy và cập nhật › Thông tin máy". | A different panel answers at this address. Enter the address shown on the paired panel under "Settings › Panel and updates › Device info". |
| `panel_reflashed` | Màn ở địa chỉ này không còn khớp với mục đang ghép, thường vì màn vừa được cài lại. Hãy đóng ô này, bấm "Thêm" ở thẻ Lumio Panel vừa được phát hiện, rồi chọn màn cũ khi được hỏi. | The panel at this address no longer matches this entry, usually because it was just re-flashed. Close this dialog, press "Add" on the newly discovered Lumio Panel card, then pick the old panel when asked. |
| `tuya_library` | Chưa tải được thư viện của Tuya. Kiểm tra internet của Home Assistant rồi thử lại. | The Tuya library could not be downloaded. Check the internet connection of Home Assistant and try again. |
| `tuya_refused` | Tuya không nhận. Kiểm tra User Code và internet của Home Assistant rồi thử lại. | Tuya did not accept this. Check the User Code and the internet connection of Home Assistant, then try again. |
| `tuya_not_scanned` | Tuya chưa báo đã quét. Hãy quét mã mới này, bấm xác nhận trong app, rồi bấm Gửi. | Tuya has not reported a scan yet. Scan this new code, confirm in the app, then press Submit. |
| `already_configured` | Màn Lumio này đã được thêm. | This panel has already been configured. |
| `reauth_successful` | Đã ghép nối lại với màn Lumio. | Successfully paired with the panel again. |
| `already_in_progress` | Đang ghép nối với màn Lumio này. | Setup for this panel is already in progress. |
| `cannot_connect` | Không thể kết nối đến màn Lumio. Kiểm tra địa chỉ và kết nối mạng. | Cannot connect to the panel. Check the address and network connection. |
| `unsupported_api` | Phiên bản Lumio Link trên màn Lumio này chưa được hỗ trợ. | This panel uses an unsupported version of Lumio Link. |
| `unknown` | Đã xảy ra lỗi khi kết nối với màn Lumio. | An unexpected error occurred while connecting to the panel. |
| `reconfigure_successful` | Đã cập nhật địa chỉ của màn Lumio. Màn sẽ tự kết nối lại. | The panel address was updated. Lumio reconnects automatically. |
| `panel_replaced` | Màn Lumio đã dùng lại cấu hình cũ. Entity ID giữ nguyên. | The panel took over its previous setup. Entity IDs are unchanged. |
| `panel_replaced_voice` | Màn Lumio đã dùng lại cấu hình cũ. Entity ID giữ nguyên. Mở cửa bằng giọng nói đã được tắt. Muốn dùng lại, mở **Lumio** ở thanh bên rồi bấm **Giọng nói**. | The panel took over its previous setup. Entity IDs are unchanged. Opening doors by voice was turned off. To use it again, open **Lumio** in the sidebar and select **Voice**. |
| `tuya_other` | Đây là tài khoản Tuya khác. Hãy quét bằng đúng tài khoản đã thêm. | This is a different Tuya account. Scan with the account you added. |
| `tuya_none` | Tài khoản này chưa có thiết bị nào Lumio chạy được trong mạng nhà. | This account has no device that Lumio can run in your home network yet. |
| `tuya_read_again` | Đã đọc lại thiết bị từ tài khoản Tuya. | The devices were read again from the Tuya account. |

## Báo lỗi trong Cấu hình của màn

| Mã | Tiếng Việt | English |
|---|---|---|
| `invalid_auth` | Token không đọc được kho riêng của Lumio. | The token cannot read the private Lumio repository. |
| `cannot_connect` | Không kết nối được với GitHub. | Cannot connect to GitHub. |
| `device_not_found` | Chọn thiết bị Lumio. | Select a Lumio device. |
| `not_loaded` | Màn đang ngoại tuyến. | The panel is offline. |
| `unsupported` | Màn chưa hỗ trợ thao tác này. | This panel does not support the action. |
| `unknown_command` | Màn không nhận diện được lệnh. | The panel does not recognize the command. |
| `invalid_args` | Kiểm tra giá trị và thử lại. | Check the values and try again. |
| `insecure_transport` | Kênh bảo mật không khả dụng. | The secure channel is unavailable. |
| `busy` | Màn đang chờ xử lý yêu cầu trước. | A panel request is already pending. |
| `not_authenticated` | Ghép nối lại với màn. | Pair with the panel again. |
| `disconnected` | Màn đã ngắt kết nối. | The panel disconnected. |
| `timeout` | Màn không phản hồi kịp thời. | The panel did not respond in time. |
| `wifi_declined` | Người dùng đã từ chối đổi Wi-Fi trên màn. | The change was declined on the panel. |
| `wifi_timeout` | Đã hết thời gian xác nhận Wi-Fi. | Wi-Fi confirmation timed out. |
| `command_failed` | Màn không thực hiện được lệnh. | The panel could not complete the command. |
| `api_key_required` | Hãy nhập khóa API Google AI Studio trước. | Enter a Google AI Studio API key first. |
| `invalid_api_key` | Google từ chối khóa API này. Chép lại khóa từ aistudio.google.com. | Google rejected this API key. Copy it again from aistudio.google.com. |
| `cannot_connect_ai` | Không kết nối được Google AI. Kiểm tra mạng của Home Assistant hoặc hạn mức của khóa rồi thử lại. | Cannot reach Google AI. Check the internet connection of Home Assistant, or the quota of the key, and try again. |
| `assistant_not_ready` | Trợ lý giọng nói chưa sẵn sàng. Chờ giây lát rồi bấm Gửi lại. | The voice assistant is not ready yet. Wait a moment and submit again. |
| `gemini_read_only` | Mục Google Gemini này là của bạn nên Lumio không sửa. Hãy đổi hướng dẫn của trợ lý ở Cài đặt › Thiết bị & dịch vụ › Google Gemini, hoặc nhập khóa chưa có mục Gemini nào. | This Google Gemini entry is yours, so Lumio does not change it. Edit the assistant's instructions in Settings › Devices & services › Google Gemini, or enter a key that has no Gemini entry yet. |
| `gemini_no_agent` | Khóa này thuộc mục Google Gemini của bạn nhưng mục đó chưa có trợ lý hội thoại (conversation agent). Hãy thêm ở Cài đặt › Thiết bị & dịch vụ › Google Gemini rồi lưu lại ở đây. | This key belongs to your own Google Gemini entry, which has no conversation agent. Add one in Settings › Devices & services › Google Gemini, then save here again. |
| `invalid_settings` | Có giá trị ngoài giới hạn. Xem giới hạn ghi dưới từng ô. | Some values are out of range. Check the limits under each field. |
| `invalid_tiers` | Bậc giá phải là các cặp giới hạn:giá, giới hạn tăng dần và bậc cuối để trống. | Tiers must be limit:price pairs with rising limits and an empty last limit. |
| `energy_power_unit` | {entity} không đo công suất. Hãy chọn cảm biến có đơn vị W, kW hoặc MW. | {entity} does not measure power. Pick a sensor in W, kW or MW. |
| `energy_energy_unit` | {entity} không đo điện năng. Hãy chọn cảm biến có đơn vị Wh, kWh hoặc MWh. | {entity} does not measure energy. Pick a sensor in Wh, kWh or MWh. |
| `energy_soc_unit` | {entity} không có đơn vị %. | {entity} is not in %. |
| `energy_voltage_unit` | {entity} không đo điện áp. Hãy chọn cảm biến có đơn vị V hoặc mV. | {entity} does not measure voltage. Pick a sensor in V or mV. |
| `energy_current_unit` | {entity} không đo dòng điện. Hãy chọn cảm biến có đơn vị A hoặc mA. | {entity} does not measure current. Pick a sensor in A or mA. |
| `energy_too_many` | Chọn nhiều nhất {max} cảm biến ở ô này. | Pick at most {max} sensors in this field. |
| `energy_nothing` | Hãy chọn ít nhất một cảm biến, hoặc quay lại dùng bảng Năng lượng. | Pick at least one sensor, or go back to the Energy dashboard. |
| `wake_short` | Câu gọi riêng cần từ hai tiếng trở lên và đủ dài, ví dụ "Xin chào Lumio". Câu ngắn dễ bị gọi nhầm. | A phrase of your own needs two words or more, such as "Xin chào Lumio". Short ones wake the assistant by mistake. |
| `wake_typed` | Bộ nghe câu gọi trong Home Assistant chỉ nhận câu có trong danh sách. Muốn gõ câu riêng, cài thêm bộ nghe Alkove trước. | The wake word engine in Home Assistant only hears the phrases of the list. To type one of your own, add the Alkove engine first. |
