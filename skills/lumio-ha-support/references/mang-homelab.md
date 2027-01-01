# Mạng, máy chủ, Docker, Zigbee, vào từ xa

Mở tệp này khi: nhiều thiết bị rớt cùng lúc, Home Assistant chạy trong Docker hay máy ảo, thiết bị không tự tìm thấy, muốn vào nhà từ ngoài, đổi router.

`check --devices` gõ thử từng thiết bị Home Assistant biết địa chỉ. `check --this-machine` xem máy tính đang chạy trợ lý: Docker, dịch vụ, ổ đĩa. Chỉ dùng khi khách đồng ý.

## Cả nhóm thiết bị rớt cùng lúc

Tìm điểm chung, đừng sửa từng cái:
| Cùng rớt | Xem |
|---|---|
| Mọi thiết bị Wi-Fi | Router, đổi tên/mật khẩu Wi-Fi, hết chỗ cấp địa chỉ |
| Mọi thiết bị một hãng | Cầu của hãng, tài khoản đám mây, mục cần đăng nhập lại |
| Mọi thiết bị Zigbee | Bộ thu USB, ứng dụng Zigbee2MQTT hoặc ZHA |
| Thiết bị ở một góc nhà | Sóng yếu, thiếu trạm lặp |
| Mọi thứ | Máy Home Assistant, DNS, Internet |

## Địa chỉ thay đổi

Đặt địa chỉ cố định (DHCP reservation) trong router cho: máy Home Assistant, các màn Lumio, cầu Hue, camera, máy chủ MQTT. Làm trong router, đừng đặt tay trên từng thiết bị để khỏi trùng.

Đổi router: giữ nguyên tên và mật khẩu Wi-Fi cũ thì đa số thiết bị tự vào lại.

## Wi-Fi cho thiết bị thông minh

- Phần lớn chỉ nhận **2,4 GHz**. Router gộp hai băng tần mà thiết bị không vào thì tạm tách hoặc bật mạng riêng 2,4 GHz.
- WPA3 thuần làm nhiều thiết bị cũ không vào: chọn WPA2/WPA3.
- Tắt cách ly thiết bị (AP/client isolation) ở mạng mà Home Assistant dùng.

## Khách muốn tách mạng cho thiết bị thông minh

Home Assistant, màn Lumio và thiết bị Home Assistant điều khiển thẳng phải ở **chung một mạng**. Khuyên theo thứ tự:

1. Hầu hết nhà: bật **mạng khách**, không cho vào mạng nội bộ. Đưa khách và thiết bị chỉ dùng app của hãng sang đó, còn lại giữ nguyên.
2. Router có mạng IoT hoặc VLAN **và** cho mạng chính vào mạng đó: dời Home Assistant trước, rồi màn, rồi thiết bị. Router cấm cả hai chiều thì điện thoại ở nhà mất Home Assistant, quay về cách 1.
3. Màn khác mạng với Home Assistant: mở màn → Home Assistant TCP 8123 (hoặc cổng đã đổi), Home Assistant → màn TCP 8766. Muốn tự tìm thấy thì chuyển tiếp mDNS UDP 5353.

Màn chạy Android 6: mạng chỉ WPA3 thì không vào được. V1s chỉ thấy băng 2,4 GHz. Thiết bị Tuya trong nhà (TCP 6668, UDP 6666, 6667, 7000) phải cùng mạng với Home Assistant. Biến tần Luxpower đọc thẳng: màn → TCP 8000. Các màn không nối thẳng với nhau.

Trợ lý không tự đổi cấu hình router. Đưa từng bước, khách làm.

## Tự tìm thiết bị (mDNS) không chạy

Cần cùng lớp mạng. Hay bị chặn bởi VLAN, mạng khách, Docker chế độ bridge, máy ảo nối kiểu macvtap. Thêm thiết bị bằng địa chỉ là cách đi vòng chắc chắn. Có VLAN thì bật mDNS reflector trên router.

## Home Assistant trong Docker

- `network_mode: host`, gắn thư mục `/config`, `restart: unless-stopped`, đặt `TZ`.
- Không có ứng dụng (add-on) và nút sao lưu hệ điều hành: Mosquitto, Zigbee2MQTT, Piper chạy thành container riêng.
- Cập nhật: sao lưu, `docker compose pull`, `docker compose up -d`.
- Thiết bị USB: khai `devices:` với đường `/dev/serial/by-id/…`.

Trợ lý không tự chạy `docker compose down`, `prune`, hay xóa volume. Đưa lệnh, nói hậu quả, khách đồng ý rồi mới làm.

## Home Assistant OS trong máy ảo

Mạng kiểu **bridge**, 2 CPU, RAM từ 2 GB (4 GB nếu chạy nhiều ứng dụng), ổ từ 32 GB. macvtap trên libvirt cần `trustGuestRxFilters='yes'`. Chuyển USB Zigbee vào máy ảo theo mã thiết bị.

## Zigbee và Matter

- Bộ thu cắm qua dây nối dài USB, xa ổ cứng và cổng USB 3.0.
- Kênh Zigbee tránh trùng Wi-Fi: Wi-Fi kênh 1 thì Zigbee 20 hoặc 25. Đổi kênh có thể phải ghép lại thiết bị.
- Chỉ **một** phần mềm giữ bộ thu: ZHA hoặc Zigbee2MQTT, không cả hai.
- Matter cần IPv6 trong mạng nội bộ và điện thoại cùng mạng lúc ghép.

## Vào nhà từ ngoài

| Cách | Hợp với |
|---|---|
| Home Assistant Cloud | Ít kỹ thuật nhất, có phí, hỗ trợ dự án |
| Tailscale, WireGuard | Miễn phí, an toàn, phải cài trên từng điện thoại |
| Cloudflare Tunnel, reverse proxy | Cần tên miền. Phải khai `http: use_x_forwarded_for` và `trusted_proxies`, không thì báo 400 |
| Mở cổng 8123 qua http | **Không làm** |

Màn Lumio luôn dùng địa chỉ nội bộ, không cần vào từ ngoài.

## Ổ đĩa và nguồn của máy chủ

Thẻ SD hỏng là lý do mất nhà hay gặp nhất: dùng SSD và sao lưu ra nơi khác. Raspberry Pi báo thiếu điện thì đổi nguồn đúng chuẩn. UPS nhỏ cho router và máy chủ giúp nhà chạy qua lúc chớp điện.
