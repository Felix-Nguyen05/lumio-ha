# Trợ lý Lumio · Lumio helper

Một skill cho trợ lý AI chạy trên máy tính nhà bạn. Nó kiểm Home Assistant, sửa lỗi bạn đồng ý, cài Lumio Panel, nối thẻ năng lượng, xếp phòng, chỉnh màn và từng thẻ, kiểm màn qua cáp USB.
*A skill for the AI assistant on your own computer. It checks Home Assistant, fixes what you agree to, installs Lumio Panel, connects the energy cards, puts devices in rooms, sets up the panel and its tiles and checks it over a USB cable.*

**[Tải về · Download: lumio.zip](https://github.com/Felix-Nguyen05/lumio-ha/raw/main/skills/lumio.zip)** · [Hướng dẫn](../README.vi.md#trợ-lý-ai-chăm-nhà) · [Guide](../README.md#ai-home-helper)

## Cài và gọi · Install and call

1. Giải nén, chép thư mục `lumio` vào thư mục skill của trợ lý, mở lại trợ lý.
   *Unzip, copy the folder `lumio` into the skills folder of your assistant, start it again.*
2. Gõ lệnh ở cột bên phải, kèm việc cần làm: `/lumio thẻ năng lượng trống`. Để trống thì trợ lý hỏi bạn muốn làm gì, việc đầu tiên là quét toàn bộ nhà.
   *Type the command on the right with what you need: `/lumio the energy card is empty`. Alone, it asks what you would like to do, starting with a look at the whole home.*

| Trợ lý · Assistant | Thư mục · Folder | Gọi · Call |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/lumio` | `/lumio` |
| Gemini CLI, Copilot CLI, Cursor, VS Code, OpenCode | `~/.agents/skills/lumio` | `/lumio` |
| Antigravity | `~/.gemini/config/skills/lumio` | `/lumio` |
| Codex | `~/.agents/skills/lumio` | `$lumio` |
| Khác · Others | theo hãng · see its manual | `lumio` |

## Trong thư mục này · In this folder

| Tệp · File | Để làm gì · What for |
| --- | --- |
| `lumio.zip` | Bản để cài mới · For new installs |
| `lumio-ha-support.zip`, `.json` | Nơi skill đã cài tự xem bản mới · Where installed skills look for updates |
| `lumio-ha-support/` | Nội dung skill, [nhật ký thay đổi](lumio-ha-support/CHANGELOG.md) · The skill itself, [changelog](lumio-ha-support/CHANGELOG.md) |

Cần Python 3.9 trở lên và máy tính chung mạng với Home Assistant. · *Needs Python 3.9 or newer on a computer in the same network as Home Assistant.*
