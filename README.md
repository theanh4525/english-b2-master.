# English B2 Master 3.0 — Supabase

Bản chuyển đổi từ 3.0 Firebase. Đã điền Project URL và publishable key của bạn vào `docs/index.html` và script tạo bài. Không dùng secret/service-role key. Bài học, đề mô phỏng, bài đọc song ngữ và chức năng tự học cũ được giữ lại. Chưa chạy thử trên dự án Supabase thật.

## 1. Thiết lập Supabase

1. Mở dự án Tiếng Anh B2 Master tại https://supabase.com/dashboard . Đóng cửa sổ Connect, chọn SQL Editor (biểu tượng >_ bên trái), New query.
2. Mở `setup.sql` bằng Notepad, sao chép toàn bộ vào SQL Editor, bấm Run. Chỉ chạy một lần; không xóa bảng nếu gặp lỗi. File tạo các bảng `eb_*`, RLS và hàm phòng học; không thay đổi bảng khác.
3. Authentication → Sign In / Providers → Anonymous Sign-ins: bật Allow anonymous sign-ins. Giữ Email provider bật. Nên cấu hình CAPTCHA và giới hạn tốc độ trước khi mở cho công chúng; bản web này chưa tích hợp CAPTCHA, chỉ nên thử trong nhóm nhỏ. Nếu bật yêu cầu CAPTCHA thì cần bổ sung widget và token vào luồng đăng nhập.
4. Authentication → Users → Add user: tạo hai tài khoản email/password khác nhau, xác nhận email nếu có tùy chọn. Một cho admin, một cho bot. Dùng mật khẩu mạnh. Sao chép User UID (không phải email). SQL Editor → New query → chạy đoạn sau sau khi thay hai UUID thật:

```sql
insert into public.eb_roles(uid,role) values
 ('ADMIN-UUID','admin'),
 ('BOT-UUID','bot');
```

Không chia sẻ mật khẩu, không để trong mã nguồn. Không cấp quyền admin cho bot.

## 2. Đưa website lên Internet bằng GitHub Pages

1. Tạo repo public tại https://github.com/new (ví dụ english-b2-master). Không tải nguyên ZIP lên; giải nén rồi giữ đúng cấu trúc. Có thể dùng GitHub Desktop để commit/push toàn bộ nội dung thư mục `english-b2-supabase` (bao gồm `.github`, `docs`, `scripts`, README và SQL). Không bỏ dấu chấm đầu `.github`.
2. Repo → Settings → Pages → Build and deployment → Deploy from a branch → main → `/docs` → Save. Website sẽ có URL dạng `https://TEN-GITHUB.github.io/english-b2-master/` sau khi deploy thành công. Mở link HTTPS để trình duyệt có thể cấp quyền micro. Supabase URL không phải link giao diện website.
3. Kiểm thử: dùng hai cửa sổ trình duyệt riêng, tạo phòng và tham gia bằng mã; bình luận ở cùng bài. Bình luận tải lại mỗi 5 giây, thành viên mỗi 10 giây, người đóng tab có thể còn hiển thị tối đa khoảng 90 giây. Nội dung xuất bản tải lại mỗi phút hoặc khi mở lại trang. Không phải WebSocket realtime. Tiến độ tự học vẫn lưu tại trình duyệt, không đồng bộ giữa thiết bị. Phòng học dùng biệt danh và mã phòng; không chia sẻ mã với người lạ. Không có kiểm duyệt tự động.
4. Trang Quản trị: đăng nhập tài khoản admin đã cấp UID. Nhập `example-draft.json` vào ô JSON (hoặc tạo bản nháp bằng AI), xem trước, lưu và duyệt. Thử bằng tài khoản bot/học viên để xác minh họ không thể xuất bản.

## 3. Tự cập nhật 06:00 giờ Việt Nam

1. Tạo API key ở https://aistudio.google.com/apikey . Chọn một model hỗ trợ JSON và có hạn mức miễn phí trên tài khoản của bạn; kiểm tra https://ai.google.dev/gemini-api/docs/pricing . Không bật thanh toán nếu chỉ muốn dùng miễn phí.
2. GitHub → Settings → Secrets and variables → Actions → New repository secret: thêm `GEMINI_API_KEY`, `SUPABASE_BOT_EMAIL`, `SUPABASE_BOT_PASSWORD`. Trong Variables thêm `GEMINI_MODEL` là mã model bạn đã xác minh (không tự động dùng model khác).
3. Actions → Generate daily English drafts → Run workflow. Kiểm tra log và trang Quản trị. Workflow chạy 23:00 UTC = 06:00 hôm sau ở Việt Nam, có thể trễ hoặc tạm ngừng theo quy định GitHub. Nó tạo tối đa 5 bài mỗi ngày, mỗi cấp một bài 300–500 từ, từ vựng, ngữ pháp, nghe/nói/đọc/viết/dịch, trắc nghiệm, và hai đề rút gọn ở B2. Tất cả là bản nháp; admin phải kiểm tra độ chính xác, bản dịch, đáp án và xuất bản. Chạy lại sẽ bỏ qua ID đã tồn tại, kể cả bài bị từ chối. Ôn lỗi sai lấy từ kết quả học của từng trình duyệt. Hạn mức miễn phí có thể làm workflow thất bại; không có fallback trả phí.

## Lưu ý kiểm thử

Mã JS/Python được kiểm tra cú pháp; SQL cần chạy trên Supabase thật. Chấm nói dùng nhận diện giọng nói, chấm viết theo quy tắc, không phải chấm thi chuyên nghiệp. Đề mẫu bên ngoài là liên kết; đề làm trực tiếp là mô phỏng rút gọn. Gói miễn phí có hạn mức và dự án có thể bị tạm dừng khi không hoạt động. Không công khai khóa Gemini hoặc mật khẩu tài khoản. Publishable key được thiết kế cho trình duyệt nhưng bắt buộc có RLS.
