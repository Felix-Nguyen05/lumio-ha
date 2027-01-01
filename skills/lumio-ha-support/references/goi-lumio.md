# Gọi trợ lý bằng /lumio

Mở tệp này khi: khách gõ `/lumio` mà không thấy gì, hỏi cách gọi cho nhanh, hỏi gõ gì được sau `/lumio`, hoặc máy có hai bản trợ lý.

## Gõ gì

| Khách gõ | Chuyện gì xảy ra |
|---|---|
| `/lumio` | Trợ lý hỏi bạn muốn làm gì. Chưa quét nhà lần nào thì mời quét toàn bộ trước. Quét rồi thì vẫn có dòng quét lại, bên dưới là gợi ý theo lần quét gần nhất |
| `/lumio quét toàn bộ nhà` | Quét luôn. Chỉ xem, không đổi gì |
| `/lumio màn bếp ban đêm sáng quá` | Làm đúng việc đó, không hỏi lại từ đầu |
| `/lumio thẻ năng lượng trống` | Tìm nguyên nhân trên nhà của bạn rồi đề nghị sửa |
| `lumio` rồi yêu cầu, không có gạch chéo | Như trên, dùng được ở AI không có lệnh gạch chéo |

## AI nào gọi bằng gì

Theo tài liệu của từng hãng và bản dòng lệnh, xem ngày 01/01/2027.

| AI | Gõ | Đã thử tới đâu |
|---|---|---|
| Claude Code | `/lumio` | Bản 2.1.358 có lệnh này trong danh sách. Cách trả lời đã thử với Claude, có và không có yêu cầu phía sau |
| OpenCode | `/lumio` | Bản 1.19.6 có lệnh này trong danh sách; chưa trò chuyện thử |
| Gemini CLI | `/lumio` | Bản 0.74.1 nhận skill và tạo lệnh; chưa trò chuyện thử |
| Copilot CLI | `/lumio` trong câu | Bản 1.0.129 nhận skill; chưa trò chuyện thử |
| Antigravity, Cursor, VS Code | `/lumio` | Chưa thử, theo tài liệu |
| Codex | `$lumio`, hoặc gõ `lumio` | Chưa thử. Codex không cho skill vào danh sách gạch chéo, chỉ có dấu `$` và mục `/skills` |
| AI khác | `lumio` | Chưa thử |

## Không thấy /lumio

1. Mở cuộc trò chuyện mới, hoặc đóng hẳn AI rồi mở lại. Claude Code có `/reload-skills`.
2. Xem thư mục skill: phải là `…/skills/lumio/SKILL.md`. Giải nén lồng hai lần thành `lumio/lumio/SKILL.md` thì AI không thấy: đưa thư mục trong ra ngoài. Thư mục nào của AI nào: bảng trong `noi-hien-trang.md`.
3. Cài từ bản 1.0.0 thì thư mục tên `lumio-ha-support` và lệnh gọi cũng mang tên đó. Khách đồng ý thì chạy `slash --on`: công cụ đặt thêm một thư mục nhỏ tên `lumio` bên cạnh, chỉ để gọi cho gọn. Muốn bỏ thì xóa thư mục `lumio` đó; khách không muốn được hỏi nữa thì `slash --off`.
4. Vẫn không được: gõ `lumio` rồi yêu cầu, như nói chuyện bình thường.

## Máy có hai bản

Thấy cả `/lumio` và `/lumio-ha-support` là do cài bản mới mà còn thư mục cũ, hoặc do `slash --on` (bình thường, hai lệnh cùng một trợ lý). Thư mục `lumio` có đủ `scripts` và `references` thì khách xóa được thư mục `lumio-ha-support`. Quyền truy cập và nhật ký nằm chỗ khác nên không mất.
