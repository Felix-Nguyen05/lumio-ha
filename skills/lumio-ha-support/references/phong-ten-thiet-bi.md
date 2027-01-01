# Xếp thiết bị vào phòng, đặt tên dễ gọi

Mở tệp này khi: thiết bị chưa có phòng, tên kiểu `TS0001` hay `switch_2` khó hiểu, trợ lý giọng nói không hiểu tên đèn, trang phòng thiếu đồ, khách muốn đổi tên hoặc thêm phòng.

Phòng và tên là nền của mọi thứ khác: giọng nói ("tắt đèn phòng ngủ"), trang phòng trên màn Lumio, phác thảo giao diện. Nhà lộn xộn thì làm bước này **trước** `design`.

## Làm giúp khách bằng công cụ

1. `rooms --status`: nhà có phòng nào, trong phòng có gì, thiết bị nào chưa có phòng (`without_room`, kèm phòng công cụ đoán ở `suggested`), tên nào khó hiểu (`unclear_names`).
2. Tên khó hiểu thì hỏi khách đó là món gì, đặt ở đâu. Không biết thì nhờ khách bật tắt thử trong Home Assistant và nhìn xem món nào đổi. Đừng đoán.
3. Có ý tưởng thì viết tệp JSON rồi `rooms --plan <tệp>`; không có thì chạy `rooms`. Trang hiện sơ đồ các phòng, đổi theo ngay khi khách chọn phòng hay sửa tên.
4. `wait rooms`. Không vừa ý: `undo`.

```json
{"rooms": {"Công tắc 3": "Bếp", "light.den_ngu": "Phòng bé Na"}, "names": {"Công tắc 3": "Đèn bếp"}}
```

Bên trái là `key`, mã thực thể hoặc đúng tên đang có. Phòng chưa có thì công cụ tạo khi khách bấm Đồng ý.

- Mã thực thể (`light.…`) **không đổi**, nên tự động hóa và dashboard cũ vẫn chạy.
- Chỉ đổi những dòng khách thấy trên trang. `undo` trả lại phòng, tên cũ và bỏ phòng vừa tạo nếu còn trống.
- Điện thoại và dịch vụ không hiện ở đây.

## Đặt tên sao cho dễ gọi

- Loại thiết bị rồi tới chỗ: "Đèn trần", "Quạt cây", "Rèm cửa sổ". Đã xếp phòng thì không cần nhắc tên phòng.
- Trong một phòng không để hai tên giống nhau.
- Dùng đúng chữ người nhà hay nói. Nhà nói "máy lạnh" thì đặt "Máy lạnh".
- Tránh mã máy, số thứ tự, viết tắt.

## Khách tự làm

- Phòng: Cài đặt › **Khu vực, nhãn & vùng** › Tạo khu vực.
- Một thiết bị: Cài đặt › Thiết bị & dịch vụ › **Thiết bị** › chọn thiết bị › bút chì › đổi tên, chọn khu vực. Được hỏi có đổi cả mã thực thể không thì chọn **Không**, để tự động hóa cũ vẫn chạy.

## Trục trặc

| Thấy gì | Làm gì |
|---|---|
| `error: unknown_thing` | Tên trùng hoặc gõ khác. Dùng `key` trong `rooms --status` |
| Nói "bật quạt" mà trợ lý không hiểu | Xem trong `rooms --status` thiết bị đó đang tên gì, ở phòng nào. Tên khác chữ khách nói thì đổi tên. Tên đúng rồi thì do trùng tên ở hai phòng, hoặc thực thể chưa cho trợ lý dùng, xem `tro-ly-giong-noi.md` |
| Nhiều thiết bị cùng một ổ nhiều nút | Công cụ đổi tên cả thiết bị. Từng nút thì khách đổi ở trang của thiết bị |
