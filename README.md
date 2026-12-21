# Thiệp Tarot Kỷ Yếu K28 — Ngô Quang Thành Hưng (A3K28)

Website thiệp mời Lễ Kỷ Yếu phong cách **Dark Tarot × 3D WebGL Storytelling (`Three.js + Lenis + GSAP`)** với 5 mô hình 3D tối ưu (`.glb`) và sân khấu ngôi sao 5 cánh tương tác.

- **Sự kiện:** Lễ Kỷ Yếu Niên Khóa K28 — Chủ Nhật, `27/12/2026` (`08:30 — 11:30`)
- **Địa điểm:** Trường THPT Phan Huy Chú — Đống Đa (`34 Ngõ 49 Huỳnh Thúc Kháng, Láng Hạ, Đống Đa, Hà Nội`)

## 5 mô hình 3D (`public/models/*.glb`)
1. `stand-arrow.glb` — Chương 00 (Prologue)
2. `clockwork.glb` — Chương I (Convergence)
3. `arcane-ring.glb` — Chương II (Ngôi sao 5 cánh gắn 5 lá Tarot)
4. `meteorite.glb` — Chương II (Thiên thạch trang trí hậu cảnh)
5. `memory-disc.glb` — Chương III (Đĩa CD 90s Stand Disc)

## Chạy thử trên máy
```bash
npm install
npm run dev
```
Hoặc nhấn đúp `CHAY_THIEP_TAROT.bat` trên Windows.

## Kích hoạt RSVP Google Sheets thật
Xem hướng dẫn chi tiết 2 phút tại [RSVP_SETUP.md](RSVP_SETUP.md).
- Backend script tạo sẵn: [scripts/google-apps-script-rsvp.gs](scripts/google-apps-script-rsvp.gs)
- File mẫu tiêu đề cột CSV: [scripts/rsvp-template.csv](scripts/rsvp-template.csv)
- Dán Web app URL vào trường `"rsvp.webhookUrl"` trong [public/data/invitation.json](public/data/invitation.json) rồi push lên `main` — GitHub Actions sẽ tự build & deploy lên GitHub Pages.
