# Chỉnh màn: độ sáng, màn chờ, âm lượng, màu, chế độ đơn giản

Mở tệp này khi: màn quá sáng hoặc quá tối, tiếng to hay nhỏ, muốn đổi màn chờ, màu, chủ đề, bật chế độ cho người lớn tuổi, chỉnh nhiều màn giống nhau.

## Làm giúp khách bằng công cụ

1. `panel --status`: mỗi màn đang đặt gì, mỗi mục nhận giá trị nào.
2. Khách nói chung chung thì mở mẫu hợp phòng, nói cụ thể thì đặt sẵn mục đó:
   - `panel --panel "Phòng ngủ" --recipe bedroom`
   - `panel --panel "Bếp" --set volume=60 backlight=80`
3. Trang có ba hình: màn chính, màn chờ ban ngày, màn chờ ban đêm. Hình đổi theo ngay, **màn thật chỉ đổi khi khách bấm Đồng ý**.
4. `wait panel`, nhờ khách nhìn lên màn. Không vừa ý: `undo` trả lại đủ các mục.

Nhà nhiều màn: khách tích màn khác ở cuối trang để làm giống vậy. Bố cục, các thẻ và hướng xoay màn không chép.

| Mẫu | `--recipe` | Đổi gì |
|---|---|---|
| Ông bà dùng | `elder` | Chế độ đơn giản 4 tới 6 ô lớn, tiếng lớn, đồng hồ số to. Chỉ hiện khi màn có chế độ đơn giản |
| Phòng ngủ | `bedroom` | Dịu mắt, ban đêm chỉ còn đồng hồ mờ, không tiếng chạm |
| Phòng khách | `living` | Màn chờ cảnh động, đủ sáng để nhìn từ ghế |
| Bếp, lối vào | `kitchen` | Màn chờ bảng tin, sáng và to tiếng |

## Các mục chỉnh được

| Khách nói | Mục | `--set` |
|---|---|---|
| "Chói mắt", "tối quá" | Độ sáng khi dùng, % | `backlight=40` |
| "Ban đêm vẫn sáng" | Độ sáng màn chờ ban đêm, 1 tới 10 %; Ban đêm hiện | `saver_night=1 night_mode=clock` |
| "Ban ngày màn chờ mờ quá" | Độ sáng màn chờ ban ngày, 5 tới 40 % | `saver_day=25` |
| "Nhanh tắt quá" | Hiện màn chờ sau bao nhiêu giây | `screensaver_delay=300` |
| "Đổi màn chờ", "đồng hồ to" | Mẫu màn chờ, Kiểu đồng hồ | `screensaver_preset=minimal screensaver_clock=bold` |
| "Nói nhỏ quá", "bỏ tiếng tách tách" | Âm lượng; Tiếng khi chạm | `volume=70 sfx=off` |
| "Đổi màu" | Màu nhấn, 16 màu; Chủ đề | `accent=teal` |
| "Ba mẹ bấm khó" | Chế độ đơn giản | `simple_mode=on` |
| "Cột trái rối" | Nút micro, biểu tượng chuyển động | `rail_mic=off rail_motion=off` |
| "Màn bị ngược" | Xoay màn 180° | `flip_180=on` |

Từ dùng được cho mẫu, đồng hồ, chủ đề nằm ở `choices` trong `panel --status`. Mẫu màn chờ **Ảnh** chỉ hiện khi màn đã có ảnh, xem `man-cho.md`.

## Mục công cụ cố ý không đụng

Camera, micro của trợ lý, gửi số liệu, mã PIN, khóa kiosk, Wi-Fi: chủ nhà tự quyết trên màn. Chỉ đường cho khách: bánh răng cuối cột trái › Cài đặt. PIN xem `khoa-pin-bao-tri.md`, camera xem `camera.md`.

## Trục trặc

| Thấy gì | Làm gì |
|---|---|
| `error: no_panel` | Không màn nào đang nối, xem `ghep-man.md` |
| `error: not_on_panel` | Ứng dụng trên màn cũ chưa có mục đó, hoặc màn đang tắt. Cập nhật màn, xem `cap-nhat-rom.md` |
| Kết quả ghi "màn không đổi theo" | Màn vừa mất mạng hoặc đang cập nhật. Đợi một phút, chạy lại |
| Mẫu ghi "Giữ kiểu riêng đang có" | Khách đã tự sắp màn chờ. Chọn mẫu khác sẽ thay cách sắp đó, `undo` lấy lại |
| Độ sáng tự đổi lại | Có tự động hóa hoặc bản mẫu giờ đêm đang chạy, xem `tu-dong-hoa.md` |
