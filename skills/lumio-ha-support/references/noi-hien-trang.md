# Xem phác thảo và báo cáo ở đâu: trong khung chat, trong trình duyệt của AI, hay trên web

Mở tệp này khi: chưa biết AI này hiện trang được ở đâu, khách muốn đổi chỗ xem, trang không mở, hoặc khách hỏi "có hiện ngay ở đây được không". Áp cho Claude, Codex, Antigravity, Cursor, VS Code và các AI khác.

## Ba cách, khách chọn một lần

| Cách | Khách thấy gì | Khi nào dùng |
|---|---|---|
| `chat` | Trang hiện cạnh cuộc trò chuyện. Chọn xong bấm Đồng ý, trang đưa một dòng mã để chép vào chat | AI có Artifacts, Canvas hoặc khung hiện tệp HTML |
| `pane` | Trang mở trong khung trình duyệt của chính AI đó, bấm nút là xong | AI có trình duyệt riêng mở được địa chỉ trên máy này |
| `browser` | Trang mở trong trình duyệt khách hay dùng, bấm nút là xong | Mọi AI. Chưa chọn thì dùng cách này |

1. `view` cho biết AI đang chạy là gì, làm được những cách nào (`how` ghi cách làm), và câu để hỏi khách.
2. Bỏ những cách bạn không có công cụ để làm, rồi hỏi khách **một lần**. Chỉ còn một cách thì khỏi hỏi.
3. `view --set chat`, `pane` hoặc `browser`. Chỉ đổi cho một trang: thêm `--where browser` vào lệnh mở trang đó.

Trang đăng nhập, danh sách sửa lỗi và trang đóng gói báo cáo **luôn mở trong trình duyệt của khách**, dù đã chọn cách nào.

## Làm từng cách

**chat.** Lệnh trả `file`. Hiện đúng tệp đó, không sửa, không viết lại. Nhắc khách: chọn xong bấm **Đồng ý**, bấm **Chép**, dán dòng bắt đầu bằng `LUMIO` vào chat. Nhận được thì `pick <dòng đó>`. Mã chỉ dùng được một lần, cho đúng trang đang chờ. Nói trước với khách: tên phòng và tên thiết bị sẽ nằm trên dịch vụ của AI này.

**pane.** Lệnh trả `url`, chỉ chạy trên máy này. Mở nó trong khung trình duyệt của bạn rồi dừng. **Không bấm, không điền thay khách**, kể cả khi bạn điều khiển được trang.

**browser.** Công cụ tự mở. `"opened": false` thì đưa khách `url` để tự mở trên chính máy này.

Cả ba cách đều không đưa trang lên mạng. Chỉ cách `chat` gửi nội dung trang cho dịch vụ AI khách đang dùng.

## AI nào có gì

Theo tài liệu của từng hãng, xem ngày 01/01/2027.

| AI | Trong khung chat | Trình duyệt của AI | Thư mục cài skill |
|---|---|---|---|
| Claude Code, Claude trên máy tính | Artifacts, cần đăng nhập gói có Artifacts | Khung Browser của bản trên máy tính | `~/.claude/skills/` |
| Codex | không có | Trình duyệt trong ứng dụng Codex (`@Browser`, Ctrl hoặc Cmd + Shift + B). Bản dòng lệnh và bản trong trình soạn mã không có | `~/.agents/skills/` |
| Antigravity | `/generative_ui`: tệp HTML hiện ở khung bên | Có ở bản ứng dụng. Bản IDE mở Chrome | `~/.gemini/config/skills/` hoặc `~/.agents/skills/` |
| Cursor | Canvas viết bằng React, không hiện nguyên tệp này | Khung Browser | `~/.cursor/skills/` hoặc `~/.agents/skills/` |
| VS Code, GitHub Copilot | không có | Trình duyệt trong VS Code (`openBrowserPage`) | `~/.agents/skills/` |
| Gemini CLI | không có | không có | `~/.gemini/skills/` hoặc `~/.agents/skills/` |
| OpenCode và AI dòng lệnh khác | không có | không có | `~/.agents/skills/` |

Thư mục của skill đặt bên trong các chỗ đó, tên là `lumio`. Cách gọi ở từng AI: `goi-lumio.md`.

**Đã thử tới đâu.** Claude: đã thử chạy cả quy trình. Codex: mới thử công cụ trong hộp cát của bản dòng lệnh, chưa thử ứng dụng. Antigravity, Cursor, VS Code, Gemini CLI, OpenCode: **chưa thử**, chỉ theo tài liệu. Cách nào không chạy thì chuyển sang `browser`.

## Trục trặc

| Thấy gì | Làm gì |
|---|---|
| `error: sandbox` | Hộp cát của AI chặn mạng hoặc chặn ghi tệp. Chạy lại đúng lệnh đó ngoài hộp cát, xin khách duyệt. Codex: chọn cho phép khi được hỏi |
| `error: bad_code` | Dòng mã bị cắt. Nhờ khách bấm **Chép** rồi dán lại cả dòng |
| `error: not_waiting` | Trang đã đóng hoặc quá 45 phút. Mở lại trang |
| `error: refused` | Mã của trang cũ, hoặc nhà vừa đổi. Đọc `say`, mở lại trang |
| Trang trong khung chat trắng, nút Chép không ăn | Khung chặn chép: khách bôi đen dòng mã rồi chép tay. Vẫn không được thì `--where browser` |
| Khách muốn đổi chỗ xem | `view`, hỏi lại, rồi `view --set` |
