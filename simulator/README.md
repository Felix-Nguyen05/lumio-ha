# Lumio Panel Simulator

## Tiếng Việt

Chạy từ thư mục `ha/` trong terminal tương tác, dùng môi trường Python 3.14 đã chuẩn bị ở P0. Nhấn Ctrl+C để dừng.

```powershell
.\.venv\Scripts\python.exe simulator/lumio_sim.py
```

Simulator quảng bá `_lumio-panel._tcp.local.` với `tls=1` và lắng nghe tại `wss://<IP>:8766/link`. Dùng `--print-qr-link` để hiện liên kết ghép trên terminal tương tác. Nếu Home Assistant yêu cầu mã, chọn panel đã phát hiện rồi nhập mã 6 số trên terminal. Cả mã và bí mật QR đổi sau 10 phút hoặc sau 5 lần sai. Dùng `--reset-pairing` khi khởi động để thu hồi ghép nối cũ.

- **Chạy riêng trên PC** — Thêm `--host 127.0.0.1 --no-mdns`. Dùng `--port` và `--name` để chọn cổng và tên. Mỗi panel chạy đồng thời cần cổng và `--state-dir` riêng.
- **Danh tính** — Mặc định `simulator/.sim-state.json` lưu ID và giá trị băm token. `.sim-cert.pem` và `.sim-key.pem` giữ danh tính TLS qua các lần chạy. Giữ thư mục này riêng tư.
- **OTA** — Mặc định `update_check` mô phỏng khoảng 20 giây, theo dõi tiến độ và đổi phiên bản app hoặc core. Thêm `--fail-update rolled_back` hoặc `--fail-update BAD_SHA256` để thử lỗi. Muốn kiểm tra đường tải, cung cấp URL gốc HA qua `LUMIO_SIM_HA_URL` và token HA qua `LUMIO_SIM_HA_TOKEN` trong môi trường tiến trình. Simulator lấy manifest và tệp theo kênh `beta` mặc định, kiểm SHA-256 trong khi đọc và mô phỏng kết quả cài. Có thể chọn `--channel stable`. Token HA chỉ tồn tại trong bộ nhớ.
- **WS dự phòng (`tls=0`)** — Chọn địa chỉ IPv4 của PC trên LAN bằng `--host`. Simulator quảng bá địa chỉ và cổng đó cùng TXT `tls=0`. Client dùng `ws://<địa-chỉ>:<cổng>/link` và định dạng khung ký bên dưới. Mỗi panel cần khóa ngẫu nhiên 32 byte cấp ngoài băng cho cả hai phía, cùng thư mục danh tính riêng. HMAC xác thực nội dung, nhưng người quan sát trên LAN vẫn đọc được thông báo. [Giao thức Lumio Link](../docs/protocol.md)

Ví dụ PowerShell từ thư mục `ha/`. Lệnh đầu sinh khóa cho phiên thử và giữ giá trị trong môi trường. Client thử cần nhận cùng biến này qua môi trường tiến trình.

```powershell
$env:LUMIO_SIM_WS_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
.\.venv\Scripts\python.exe simulator/lumio_sim.py --tls 0 --no-mdns --state-dir simulator/.sim-ws
```

Ví dụ trên chạy ở loopback. Để client trên LAN tìm thấy simulator, đặt `$panelIp` bằng IPv4 của card mạng trên PC rồi chạy với mDNS:

```powershell
.\.venv\Scripts\python.exe simulator/lumio_sim.py --tls 0 --host $panelIp --state-dir simulator/.sim-ws
```

Sau `unpair`, khởi động lại với khóa mới. Muốn chủ động thay khóa đang dùng, cung cấp khóa mới cùng `--reset-pairing`. Giữ nguyên khóa khi thử nối lại.

### Thử điều khiển panel

Sau `auth_ok`, client nhận danh sách theme, bố cục, kiểu màn chờ và các cài đặt hiện tại trong khung state đầy đủ. Dùng `hello.caps` để nhận biết các lệnh được hỗ trợ. Lệnh `ha_credentials` nhận quyền API vào RAM rồi phát sự kiện `paired_with`. Trên WS có chữ ký, trường token dùng AES-256-GCM. Thêm `--no-control` để mô phỏng panel v1 cũ. Với `config`, tất cả giá trị phải hợp lệ thì simulator mới áp dụng và đẩy phần state đã đổi. Simulator trả `unsupported` cho `speak` vì không có bộ đọc giọng offline.

- Dùng `--wifi-answer accept|decline|timeout` để mô phỏng người dùng. Mặc định là `accept`. Lệnh `set_wifi` trả kết quả trước, rồi gửi event `wifi_change`. Từ chối hoặc hết 30 giây thì giữ mạng cũ. Yêu cầu WiFi thứ hai đang chờ nhận lỗi `busy`.
- Khi đồng ý, simulator ngắt các socket cũ. Với `--wifi-reconnect ok` (mặc định), client phải nối và xác thực lại trong 90 giây để nhận `wifi_applied`. Với `--wifi-reconnect fail`, mạng mới không truy cập được. Hết hạn, simulator khôi phục SSID cũ và gửi `wifi_reverted` sau lần xác thực kế tiếp. Dùng `--speed 10` để rút ngắn thời gian mô phỏng mười lần.
- `settings_visible` đổi trạng thái hiển thị Cài đặt. `reset_pin` chỉ đánh dấu yêu cầu đặt PIN mới. `set_pin` thay giá trị băm SHA-256 trong RAM và xóa cờ này. `kiosk` với `enabled=false` mở khóa trong 1–60 phút, mặc định 10 phút, sau đó tự khóa.
- Qua WSS, PIN và mật khẩu được bảo vệ bởi TLS. Qua WS có chữ ký, hai trường này dùng định dạng AES-256-GCM mô tả bên dưới. Simulator từ chối trường gửi rõ với `insecure_transport`. WiFi mở dùng `security=open` và bỏ trường mật khẩu.

### In payload MQTT ngoại tuyến

Từ thư mục `ha/`, chạy lệnh sau để in hai bản tin mẫu rồi thoát.

```powershell
.\.venv\Scripts\python.exe -I simulator/lumio_sim.py --mqtt-dump
```

Kết quả là một mảng JSON. Mỗi phần tử có `topic`, `qos`, `retain` và object `payload`. Bản tin đầu là discovery cấp thiết bị, bản tin sau là trạng thái đầy đủ lúc khởi tạo. Dùng `--name` để đổi tên hiển thị. Chế độ này dùng ID thử `demo1234`, prefix `homeassistant` và không mở socket hay tạo tệp ghép nối. [Hợp đồng MQTT và cách thử với broker](../docs/mqtt.md)

## English

From the `ha/` directory, use the prepared Python 3.14 environment and an interactive terminal. Press Ctrl+C to stop.

```sh
python simulator/lumio_sim.py --name "Lumio Sim" --port 8766
```

Home Assistant discovers the panel via `_lumio-panel._tcp.local.` with `tls=1` and connects to `wss://<IP>:8766/link`. Add `--print-qr-link` to show the pairing link on the interactive terminal. If Home Assistant asks for a code, select the discovered panel and enter the six digits on the terminal. Both secrets rotate after ten minutes or five incorrect proofs. Start with `--reset-pairing` to revoke an existing pairing.

For loopback testing, add `--host 127.0.0.1 --no-mdns`. Give concurrent instances different ports and separate `--state-dir` directories. The default directory is the one containing the script. Keep it private. The device ID, token digest, certificate and TLS private key persist there.

By default, `update_check` simulates a roughly 20-second update of the requested app or core version. Use `--fail-update rolled_back` or `--fail-update BAD_SHA256` to exercise recovery. For a download test, supply the HA base URL and HA credential through the process environment variables `LUMIO_SIM_HA_URL` and `LUMIO_SIM_HA_TOKEN`. The simulator requests the channel manifest, streams the selected package from the same HA origin, checks its SHA-256 and simulates installation. The default channel is `beta`. Use `--channel stable` for stable releases. The HA credential stays in memory.

### Dump MQTT payloads offline

From `ha/`, run the following command to print two sample messages and exit.

```sh
python -I simulator/lumio_sim.py --mqtt-dump
```

The output is a JSON array. Each entry has `topic`, `qos`, `retain` and a `payload` object. The first message is device discovery, and the second is the full initial state. Use `--name` to change the display name. This mode uses the demo ID `demo1234` and the `homeassistant` discovery prefix. It opens no sockets and creates no pairing files. [MQTT contract and broker examples](../docs/mqtt.en.md)

### Panel controls

The simulator advertises supported commands in `hello.caps`. After authentication, `ha_credentials` accepts the panel's HA API credentials in memory and emits `paired_with`. Signed WS requires an AES-256-GCM envelope for the token field. Use `--no-control` to emulate an older panel. After authentication, the full state lists supported choices. A successful `config` sends one delta with the changed values. An invalid field rejects the entire command. Speech returns `unsupported` because the simulator has no offline voice. A PIN reset marks local setup as pending. Setting a PIN clears that flag and keeps only its SHA-256 digest in memory. A temporary kiosk exit lasts 1–60 minutes and defaults to 10.

Use `--wifi-answer accept|decline|timeout` (default `accept`) to simulate the confirmation dialog. The command result precedes the `wifi_change` event. Decline and the 30-second timeout retain the original SSID. Confirmation closes existing sockets. With `--wifi-reconnect ok` (default), authenticate on a fresh socket within 90 seconds to receive `wifi_applied`. Use `--wifi-reconnect fail` to make the new network unreachable. If no new session authenticates by the deadline, the simulator restores the previous SSID and reports `wifi_reverted` on the next authenticated connection. The `--speed` multiplier accelerates these timers and the temporary kiosk exit.

### Signed WS reference for client implementers

Provision the same random 32-byte panel secret out of band to both processes as unpadded base64url (`LUMIO_SIM_WS_TOKEN`). Use a separate state directory for each transport. To serve LAN clients, run `python simulator/lumio_sim.py --tls 0 --host <local-LAN-IPv4> --state-dir simulator/.sim-ws`. The simulator advertises the selected interface address and port with TXT `tls=0` unless `--no-mdns` is set. Omitting `--host` in WS mode selects loopback. The default CLI transport is WSS. The simulator stores a digest of the WS secret. After `unpair`, restart with a fresh secret. To rotate an active pairing, supply the new secret at startup with `--reset-pairing`.

The following wire format describes the simulator. HA client interoperability still needs verification. WS payloads are readable to observers. [Lumio Link protocol](../docs/protocol.md)

1. For a discovered WS panel (`tls=0`), open `ws://<advertised-address>:<port>/link` with a fresh random 16-byte challenge in the `X-Lumio-Nonce` HTTP header. A previously pinned WSS identity must continue to use WSS. Encode the challenge as unpadded base64url. The panel generates its own 16-byte nonce for each connection.
2. Each text frame, including the initial `hello`, is a flattened JWS JSON object with `protected`, `payload` and `signature`. All three values use unpadded base64url. The protected header bytes are exactly `{"alg":"HS256"}` (ASCII). The payload is UTF-8 JSON. Compute HMAC-SHA256 over ASCII `protected.payload` using the decoded 32-byte secret. Verify the received encoded bytes directly.
3. Each payload object contains `from` (`panel` or `client`), `client_nonce` (the HTTP challenge), `nonce` (the panel nonce), `seq`, `iat`, and `message` (the usual Link application object). The first signed `hello` echoes the client challenge and establishes the panel nonce. Verify the signature, sender, both challenges, sequence, and timestamp before accepting subsequent messages. Each direction counts from 1 by ones per connection. The clock window is ±30 seconds around integer Unix time in seconds. Invalid signed frames close the connection with code 1008.
4. Send the signed message `{"type":"auth"}` to receive signed `auth_ok` and full state. State changes, events, command results and application ping/pong use the same envelope. A fresh handshake and counters are required on reconnect. The panel secret is never transmitted.

For signed WS controls, encode `set_pin.pin`, `set_wifi.password` and `ha_credentials.token` as an object containing `nonce` and `ciphertext`, both unpadded base64url. Derive a 32-byte AES key with HKDF-SHA256 from the raw panel secret. The salt is the decoded client challenge followed by the decoded panel nonce. The info bytes are ASCII `Lumio Link v1 control`. Encode the signed client frame sequence as a 12-byte big-endian nonce. Each of these commands has one encrypted field. AES-256-GCM encrypts the UTF-8 value with the ASCII `command.field` name as associated data. Append the 16-byte authentication tag to the ciphertext before encoding. The simulator rejects a cleartext field, mismatched sequence or invalid tag with `insecure_transport`. An open network omits the password. A fixed interoperability vector is in [test_control.py](tests/test_control.py).

### Python

```python
from simulator.lumio_sim import SimPanel

async def simulate_motion():
    panel = SimPanel(host="127.0.0.1", port=0, advertise=False)
    await panel.start()
    try:
        await panel.set_state(motion=True)
        await panel.emit_event("pin_failed", {})
    finally:
        await panel.stop()
```

License: [Apache-2.0](../LICENSE).
