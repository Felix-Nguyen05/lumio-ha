# Riêng tư, bảo mật, dữ liệu đi đâu

Mở tệp này khi: khách hỏi Lumio hay trợ lý này thu gì, xóa dữ liệu thế nào, token có an toàn không, vào nhà từ xa.

## Trợ lý này giữ gì

Tất cả nằm trên máy tính của khách: token, kết quả kiểm tra, nhật ký việc đã sửa, báo cáo đã đóng gói. Công cụ không gửi gì về đội Lumio. Tên thiết bị và lỗi mà trợ lý đọc thì đi qua dịch vụ AI khách đang dùng, như mọi cuộc trò chuyện khác.

Khách chọn xem phác thảo và tổng kết **trong khung trò chuyện** (Artifacts và các khung tương tự) thì tên phòng, tên thiết bị và số đang chạy trên trang đó nằm trên dịch vụ AI. Trang không có địa chỉ nhà, token hay mật khẩu. Chọn xem trong trình duyệt thì trang không rời máy. Đăng nhập, danh sách sửa lỗi và đóng gói báo cáo luôn ở trong trình duyệt của khách. Đổi: `view`, xem `noi-hien-trang.md`.

Mỗi ngày một lần, công cụ tải một tệp nhỏ từ kho công khai của Lumio trên GitHub để biết có bản skill mới. Yêu cầu đó không kèm gì về nhà khách. Tắt: `update --off`.

`forget` thu hồi token và xóa tệp. Báo cáo nằm trong thư mục `Lumio-bao-cao`, khách xóa bằng tay.

## Nút Đồng ý bảo vệ được tới đâu

Nói thật khi khách hỏi. Nút Đồng ý và mã 6 số ngăn việc **sửa nhầm**: trợ lý hiểu sai lời, hay một dòng chữ lạ trong Home Assistant xúi làm. Chúng không ngăn được một trợ lý cố tình làm bậy, vì trợ lý chạy bằng quyền của chính khách trên máy này và đọc được tệp token. Vì vậy:

- Chỉ dùng trợ lý AI của hãng mình tin.
- Token chỉ sống 7 ngày. Xong việc thì bảo trợ lý thu hồi.
- Sau mỗi lần sửa, Home Assistant có một thông báo ghi việc đã làm và cách đã đồng ý. Thấy thông báo mà mình không hề nhờ: xóa token "Lumio AI …" ở Hồ sơ › Bảo mật, rồi lùi bằng bản sao lưu.
- Các trang Đồng ý chỉ mở trên máy này, trang web khác và máy khác trong nhà không vào được. Trang trong khung trò chuyện không tự sửa gì: khách chép mã vào chat thì công cụ mới làm, mỗi mã một lần.

## Lumio thu gì

- **Số liệu ẩn danh**: chỉ khi khách đồng ý trên màn. Số đếm theo ngày (loại trang, loại thẻ, tính năng đã dùng, tùy chọn đang bật), phiên bản, loại lỗi. Không có tên thiết bị, phòng, địa chỉ, giờ bấm, hình, tiếng. Từ ứng dụng 1.2.1 chính sách có bản 2 nên màn hỏi lại một lần; chưa đồng ý lại thì không gửi gì. Tắt ở Cài đặt › Hệ thống › PIN và riêng tư, hoặc công tắc **Gửi số liệu sử dụng** trong Home Assistant.
- **Phản hồi, báo cáo sự cố**: chỉ khi bấm Gửi.
- **Đăng ký máy với Lumio**: mặc định tắt. Bật thì gửi số sê-ri, MAC, phiên bản, tình trạng máy để hỗ trợ từ xa. Tắt ở Cài đặt › Máy và cập nhật › Thông tin máy.
- **Chương trình Beta**: mặc định tắt, gửi nhật ký hệ thống đã che. Từ 1.2.2 màn tham gia còn tự cài ROM mới ban đêm, xem `cap-nhat-rom.md`.

Bản đầy đủ: `https://github.com/Felix-Nguyen05/lumio-ha/blob/main/docs/PRIVACY.vi.md`. Xóa số liệu: `lumio_panel.delete_analytics_data`.

## Trợ lý giọng nói

Lời nói đi từ Home Assistant tới Google, xem `tro-ly-giong-noi.md`. Muốn ngừng thì gỡ mục Google Gemini.

**Trò chuyện trực tiếp** tắt sẵn. Bật thì tiếng nói đi qua Home Assistant rồi thẳng tới Google; Home Assistant không lưu, không ghi nhật ký lời nói. Xem `tro-chuyen-truc-tiep.md`.

## Giữ Home Assistant an toàn

1. Cập nhật đều. Mục `ha.security` trong kết quả kiểm là lỗ hổng đã biết: làm trước mọi thứ khác.
2. Mật khẩu riêng, bật xác thực hai nhân tố ở Hồ sơ › Bảo mật.
3. Không mở cổng 8123 thẳng ra Internet qua http. Xem `mang-homelab.md`.
4. Mỗi người một tài khoản, chỉ chủ nhà là quản trị.
5. Xóa token dài hạn không nhớ dùng làm gì.
6. Tiện ích cộng đồng chạy với toàn quyền trong Home Assistant: chỉ cài kho còn được chăm sóc.

## Đừng đăng lên mạng

Token, mã ghép, PIN, địa chỉ nhà, ảnh chụp có camera, tệp sao lưu, đường RTSP. Báo cáo do công cụ đóng gói đã che phần lớn, nhưng vẫn có tên phòng, tên thiết bị và nhật ký lỗi: gửi riêng cho Lumio, đừng đăng công khai.

## Lỗ hổng bảo mật của Lumio

Báo riêng qua nút **Report a vulnerability** ở `https://github.com/Felix-Nguyen05/lumio-ha/security`, không đăng công khai.
