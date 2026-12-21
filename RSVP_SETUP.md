# Hướng dẫn kết nối RSVP Google Sheets (Miễn phí · 2 phút)

Repository đã tạo sẵn toàn bộ file backend & cấu trúc bảng:

- **Code Google Apps Script:** [scripts/google-apps-script-rsvp.gs](scripts/google-apps-script-rsvp.gs)
- **File mẫu tiêu đề cột CSV:** [scripts/rsvp-template.csv](scripts/rsvp-template.csv)
- **Nơi gắn Webhook URL trên web:** [public/data/invitation.json](public/data/invitation.json) (trường `"rsvp.webhookUrl"`)

> Lưu ý: Trước khi dán `webhookUrl`, form **ĐĂNG KÍ ĐI ANH EM** vẫn hoạt động bình thường ở chế độ lưu nội bộ trên trình duyệt (`localStorage`).

## Các bước kích hoạt thật trên Google Sheets

1. Mở [https://sheets.new](https://sheets.new) để tạo Google Sheet mới.
   - Đổi tên tab đầu tiên thành **`RSVP`**.
   - *(Tuỳ chọn)* Vào **File → Import → Upload** file `scripts/rsvp-template.csv` để tạo sẵn 6 cột chuẩn: `timestamp`, `name`, `attending`, `guests`, `wish`, `cardRank`. (Hoặc bỏ qua — script sẽ tự tạo header ở lần gửi đầu tiên.)
2. Trên thanh menu Google Sheet, chọn **Extensions → Apps Script**.
3. Xóa code mặc định trong `Code.gs`, dán toàn bộ nội dung file `scripts/google-apps-script-rsvp.gs` vào → nhấn **Ctrl + S** lưu lại.
4. Nhấn **Deploy → New deployment** → bấm biểu tượng bánh răng chọn **Web app**:
   - **Description:** `Thiep Tarot K28 RSVP`
   - **Execute as:** `Me`
   - **Who has access:** `Anyone`
5. Nhấn **Deploy → Authorize access** (cấp quyền tài khoản Google của bạn), sau đó copy **Web app URL** dạng:
   ```
   https://script.google.com/macros/s/XXXXXXXXXXXX/exec
   ```
6. Mở [public/data/invitation.json](public/data/invitation.json), dán URL vào:
   ```json
   "rsvp": {
     "deadline": "22/12/2026",
     "webhookUrl": "https://script.google.com/macros/s/XXXXXXXXXXXX/exec"
   }
   ```
7. Lưu file và push lên nhánh `main` của GitHub (GitHub Actions sẽ tự build & deploy lại trang GitHub Pages trong ~1 phút).

## Kiểm tra nhanh
- Mở trực tiếp **Web app URL** trên trình duyệt: nếu thấy `{"ok":true,"count":0,"entries":[]}` là kết nối thành công!
- Gửi thử 1 lời xác nhận trên website → quay lại Google Sheet sẽ thấy dòng dữ liệu mới xuất hiện tức thì.
