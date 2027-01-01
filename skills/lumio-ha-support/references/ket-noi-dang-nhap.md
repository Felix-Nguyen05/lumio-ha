# Kết nối với Home Assistant, đăng nhập, token

Mở tệp này khi: chưa tìm thấy Home Assistant, khách không đăng nhập được, token hỏng, khách hỏi token nằm đâu, cách thu hồi.

## Chưa biết địa chỉ Home Assistant

1. Hỏi khách có đang mở Home Assistant trên trình duyệt hay điện thoại không. Địa chỉ nằm ở thanh địa chỉ, thường là `http://homeassistant.local:8123` hoặc `http://<số>:8123`.
2. Khách không biết thì chạy `find`. Lệnh này chỉ thử tên `homeassistant.local`, địa chỉ quen và lời tự giới thiệu của Home Assistant trong mạng.
3. Vẫn không thấy: xin phép rồi mới chạy `find --scan`. Lệnh này gõ cửa từng địa chỉ trong mạng nhà ở cổng 8123. Không chạy khi khách đang ở mạng công ty, quán cà phê hay mạng không phải của họ.
4. Vẫn không thấy: máy chạy Home Assistant có đang bật không, máy tính này có cùng mạng không (đừng ở Wi-Fi khách, tắt VPN), cổng có bị đổi khác 8123 không.

## Mở trang đăng nhập và lấy token

`connect --url <địa chỉ>` mở trang đăng nhập của chính Home Assistant. Khách gõ tên và mật khẩu ở đó, kể cả mã hai lớp. Trợ lý không thấy và không hỏi mật khẩu. Đăng nhập xong, công cụ tự xin một token dài hạn tên "Lumio AI …" rồi lưu vào tệp trên máy khách.

- Cần tài khoản **quản trị**. Tài khoản thường thì công cụ báo và không đi tiếp. Nhờ chủ nhà đăng nhập, hoặc nâng quyền ở Cài đặt › Người.
- Trình duyệt không tự mở (`opened: false`): đưa khách liên kết trong `url` của kết quả.
- Khách đăng nhập từ điện thoại hoặc máy khác: dùng `connect --url … --elsewhere`, đưa khách liên kết trong `url`. Đăng nhập xong, trình duyệt báo không mở được trang `127.0.0.1`: khách chép nguyên địa chỉ đó gửi lại, bạn chạy `connect --finish "<địa chỉ>"`. Địa chỉ này dùng một lần và chỉ công cụ trên máy này dùng được, nên gửi qua khung chat không sao. Home Assistant cũ chưa có cách khóa đó thì công cụ từ chối (`too_old_for_this`): cập nhật Home Assistant, hoặc chạy trợ lý trên máy có trình duyệt.
- Token có hạn 7 ngày theo mặc định. Khách muốn được kiểm định kỳ thì thêm `--days 90`, xong thì `forget`.
- Địa chỉ `http://` chỉ dùng được trong mạng nhà (và mạng riêng như Tailscale). Ở ngoài Internet phải là `https://`.

## Khách đòi dán token hay mật khẩu vào chat

Từ chối nhẹ nhàng và chạy `connect`. Token cho toàn quyền với ngôi nhà, còn khung chat thì có thể được lưu ở nơi khác. Lỡ dán rồi thì nhắc khách thu hồi token đó ngay: bấm tên mình ở góc dưới trái › Bảo mật › Token truy cập dài hạn › thùng rác (mở thẳng: địa chỉ nhà + `/profile/security`). Lỡ dán mật khẩu thì đổi mật khẩu ở cùng trang đó. Nhà đã nối sẵn thì không cần `connect` lại. `connect` lại thì công cụ tự thu hồi token cũ của nó.

## Token nằm ở đâu, ai đọc được

Trong thư mục riêng của công cụ ở máy khách, chỉ tài khoản máy tính của khách đọc được. `status` cho biết còn nối được không và ngày hết hạn, không in token. Không mở, không in, không chép tệp đó.

## Thu hồi quyền khi đã xong

- `forget` thu hồi token ở Home Assistant rồi xóa tệp.
- Làm bằng tay: bấm tên mình ở góc dưới trái › Bảo mật › Token truy cập dài hạn › thùng rác cạnh mục "Lumio AI …".
- Khách còn muốn được hỗ trợ lâu dài thì có thể giữ, và biết chỗ thu hồi.

## Địa chỉ https báo chứng chỉ không tin được

Chứng chỉ tự tạo thì trình duyệt và công cụ đều cảnh báo. Cách gọn nhất là dùng địa chỉ `http://` trong mạng nhà. Khách vẫn muốn https thì hỏi: đây có đúng là máy của bạn không, và bạn có đang ở mạng nhà không? Cả hai đều đúng thì `connect --url … --trust-cert <fingerprint>`, với `fingerprint` lấy từ kết quả báo lỗi. Công cụ chỉ nhận đúng chứng chỉ đó, và không nhận cho địa chỉ ngoài Internet.

Màn Lumio khó hơn trình duyệt: với https, màn cần chứng chỉ hợp lệ, không nhận chứng chỉ tự tạo, hết hạn, hay địa chỉ đuôi `.local`. Trong nhà thì để Home Assistant dùng địa chỉ `http://` nội bộ là đủ.

## Báo "mất kết nối" hay 401 sau khi đã nối

- Token bị xóa hoặc hết hạn: chạy lại `connect`.
- Home Assistant đang khởi động lại: chờ 1 tới 3 phút rồi thử `status`.
- Địa chỉ máy đổi vì router cấp số mới: tìm lại bằng `find`, rồi khuyên khách đặt địa chỉ cố định cho máy Home Assistant trong router (DHCP reservation).
- Bị chặn vì sai mật khẩu nhiều lần (`ip_bans`): Home Assistant ghi địa chỉ bị chặn vào `ip_bans.yaml` trong thư mục cấu hình. Xóa dòng đó rồi khởi động lại.

## Khách quên mật khẩu Home Assistant

Không có đường tắt từ xa. Home Assistant OS: cắm màn hình và bàn phím vào máy, hoặc mở ứng dụng Terminal, gõ `auth reset --username <tên> --password <mật khẩu mới>` ở dấu nhắc `ha >`. Bản Container: `hass --script auth --config /config change_password <tên> <mật khẩu mới>` trong container, rồi khởi động lại. Khách tự gõ mật khẩu.
