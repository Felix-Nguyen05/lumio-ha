# Nạp Lumio bằng cáp, máy nào dùng được, LumioFlasher

Mở tệp này khi: khách hỏi máy nào chạy được Lumio, cách nạp, LumioFlasher báo lỗi, màn treo ở logo sau khi nạp.

Nạp ROM **xóa dữ liệu** trên máy và có thể làm hỏng máy nếu làm sai. Màn đang chạy Lumio thì cập nhật qua mạng trước đã, trừ V1s Ver 1 muốn lên 1.2.2: `cap-nhat-rom.md`. Trợ lý chỉ hướng dẫn, **không tự chạy** việc nạp. Việc lạ hoặc lỗi lần hai thì dừng và làm báo cáo.

## Máy dùng được

Sunmi **V1s Ver 1**, **V1s Ver 2**, **P1 (4G) Ver 1**, **P1 (4G) Ver 2**. Máy khác, kể cả cùng hãng, không được hỗ trợ: đừng nạp.

Mỗi đời một ROM, không dùng chung. Không phân biệt chắc được bằng vẻ ngoài: để LumioFlasher nhận. Tên tệp có đuôi `-j2` (V1s Ver 1), `-j3` (V1s Ver 2), `-e1` (P1 Ver 1), `-h1` (P1 Ver 2).

Sau khi nạp: chỉ chạy màn ngang, chỉ Wi-Fi (4G/SIM tắt), không còn máy in, quét mã, NFC, thanh toán.

## Tải ở đâu

- LumioFlasher (Windows): `https://github.com/Felix-Nguyen05/lumio-flasher/releases`, lấy bản mới nhất.
- ROM: `https://github.com/Felix-Nguyen05/lumio-releases/releases`. Flasher tự tải và kiểm chữ ký.

Kiểm SHA-256 của tệp với trang Releases trước khi chạy. Diệt virus chặn thì chỉ thêm ngoại lệ cho tệp đã khớp, không tắt hẳn phần mềm diệt virus.

## Các bước

1. Máy tính Windows, cáp USB ngắn, tốt, cắm thẳng vào máy. Máy Sunmi còn trên 30 % pin hoặc đang sạc.
2. Tắt hẳn máy, rút cáp. **Giữ cùng lúc Vol+ và Vol−**, vẫn giữ rồi cắm cáp, tới khi Flasher báo thấy máy.
3. **Sao lưu mới**. Đừng bỏ qua bước này.
4. Chọn bản Lumio: Tự động (GitHub). Flasher chỉ hiện gói hợp với máy.
5. Nạp ngay. Không rút cáp, không tắt máy tính tới khi báo xong.
6. Lần khởi động đầu khoảng 2 phút, P1 lâu hơn. Nối Wi-Fi rồi ghép: `ghep-man.md`.

## Riêng P1 (4G)

Flasher phải mở khóa khởi động của máy. Hỏng đúng lúc đó thì máy có thể không lên được nữa.
- Dùng Flasher **0.22.1 trở lên**.
- Giữ nguyên thư mục sao lưu, kể cả khi đã nạp xong.
- P1 (4G) Ver 2 treo ở logo quá 5 phút: **đừng nạp lại, đừng khôi phục**. Chụp ảnh màn hình và gửi đội Lumio.
- Từng đứt cáp ở bước mở khóa với bản cũ hơn 0.22.1: dừng, giữ thư mục sao lưu, gửi đội Lumio.

## Flasher báo lỗi

| Hiện tượng | Làm gì |
|---|---|
| Không nhận máy | Rút cáp, tắt hẳn máy, giữ Vol+ và Vol− trước rồi mới cắm. Đổi cáp, đổi cổng, không qua hub. Menu › Kiểm tra máy tính xem driver. |
| "Đang khởi động bình thường" | Chưa vào chế độ nạp, làm lại bước giữ phím. |
| Không xác định được bo mạch, hộp Chọn đời máy | Chỉ chọn khi biết chắc. Không chắc thì đóng hộp, gửi nhật ký. |
| EMI / DRAM_UNSUPPORTED | Làm theo gợi ý trên màn để Flasher học bảng bộ nhớ. Vẫn lỗi thì gửi nhật ký. |
| BOARD_MISMATCH | Chọn nhầm gói của đời khác. Không ép nạp. |
| Lỗi GitHub | Bấm Thử lại, hoặc chuyển Trên máy tính và chọn gói đã tải. |
| Không đủ dung lượng | Dọn ổ hoặc đổi thư mục sao lưu. |
| Cần quyền quản trị | Mở lại bằng Run as administrator. |
| V1s treo ở logo | Chờ 5 phút, rồi nạp lại hoặc Menu › Khôi phục bằng bản sao lưu của **chính máy đó**. |

Không chép phân vùng hay bản sao lưu từ máy này sang máy khác.
