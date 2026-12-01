# Xử lý sự cố Lumio Panel trong Home Assistant

## HA không tự phát hiện panel (không có thẻ "Đã phát hiện: Lumio Panel")

Panel quảng bá dịch vụ `_lumio-panel._tcp` qua mDNS, cổng 8766. Bản ghi TXT gồm `id`, `name`, `model`, `ver`, `api=1`, `tls=1` và `paired=0|1`. Integration đăng ký đúng loại này trong `manifest.json` (`zeroconf: ["_lumio-panel._tcp.local."]`).

### Cách kiểm

1. Từ một máy cùng mạng LAN, duyệt mDNS. Python có `zeroconf`:

   ```python
   from zeroconf import ServiceBrowser, Zeroconf
   ServiceBrowser(Zeroconf(), "_lumio-panel._tcp.local.", ...)
   ```

   Ứng dụng khác dùng được: Discovery (macOS) hoặc `avahi-browse -r _lumio-panel._tcp` (Linux).

   - Thấy `Lumio Panel xxxxxxxx` ở `<IP panel>:8766`: panel quảng bá đúng, lỗi nằm ở phía mạng hoặc máy chạy HA.
   - Không thấy: kiểm panel đã có Wi-Fi chưa và đang mở app Lumio chưa. Router có thể chặn multicast giữa các máy Wi-Fi (bật "IGMP snooping"/"multicast to unicast", tắt "AP isolation").

2. Duyệt tiếp `_home-assistant._tcp` từ cùng máy đó. Nếu không thấy HA thì máy HA không trao đổi mDNS với LAN, và HA cũng sẽ không thấy panel.

### HA OS chạy trong máy ảo libvirt/KVM nối mạng bằng macvtap

Đây là nguyên nhân đã xác định trên hệ thống thử nghiệm ngày 24/11/2026:

- PC thấy panel ở 192.0.2.27:8766.
- PC không thấy HA (`_home-assistant._tcp`).
- VM `haos` dùng `<interface type='direct'>` với `<source dev='enp3s0' mode='bridge'/>`, không có `trustGuestRxFilters`.

Với macvtap, mặc định host không chuyển gói multicast tới VM, trừ khi tin bộ lọc của VM. Vì vậy HA không nhận được truy vấn và quảng bá mDNS từ LAN.

Cách sửa, thực hiện trên máy chủ, tắt VM trước:

```bash
virsh -c qemu:///system shutdown haos
virsh -c qemu:///system edit haos
# thêm thuộc tính vào thẻ interface:
#   <interface type='direct' trustGuestRxFilters='yes'>
virsh -c qemu:///system start haos
```

Cách khác: đổi VM sang bridge Linux (`br0`) thay cho macvtap. Cách này còn cho máy chủ nói chuyện trực tiếp được với VM.

Sau khi sửa, kiểm lại bước 1–2. HA sẽ hiện "Đã phát hiện: Lumio Panel" trong Cài đặt → Thiết bị & dịch vụ.

### Không chờ được phát hiện tự động

Panel vẫn ghép được thủ công. Trong wizard (bước Home Assistant) hoặc Cài đặt → Hệ thống → Ghép nối với Home Assistant, panel hiện:

- QR "Thêm vào Home Assistant": điện thoại có app HA quét QR, mở thẳng màn thêm tích hợp `lumio_panel`.
- Mã 6 số và địa chỉ `IP:8766` của panel: trong HA chọn Thêm tích hợp → Lumio Panel, rồi nhập địa chỉ và mã.
