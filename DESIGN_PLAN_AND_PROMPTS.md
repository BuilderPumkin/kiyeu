# KẾ HOẠCH STORYTELLING 4 CHƯƠNG, MỞ THẺ OPTION B & QUY TRÌNH DỰNG VẬT PHẨM 3D

> Tài liệu thiết kế chuẩn cho [thiep-tarot-jojo](file:///c:/Users/ADMIN/Downloads/code/thiep-tarot-jojo) — **4-Chapter Cosmic Storytelling × Dark Tarot × JoJo Stand Gacha**.

---

## 1. Kiến trúc Storytelling 4 Chương & Chữ nổi trên nền sao

Mọi chương sử dụng **chữ nổi trực tiếp trên nền sao vũ trụ** (giữ nguyên hoàn toàn nền sao rời rạc trong `rippleBackground.js`, không đóng hộp viền nặng nề). Vật thể 3D render tách nền (WebP alpha) **xoay và phóng to theo từng nhịp cuộn (`GSAP ScrollTrigger` `scrub`)**:

| Chương | Tiêu đề tiếng Anh | Lời dẫn tiếng Việt | Vật thể 3D đi kèm | Chuyển động cuộn |
| :--- | :--- | :--- | :--- | :--- |
| **00** | `CHAPTER 00 · PROLOGUE` | **"Ba năm một khoảnh khắc · 5 linh hồn sắp thức tỉnh."** | `stand-arrow-3d.webp` (`51.0 KB`) | Xoay `-18° → +28°`, phóng `0.84 → 1.18` |
| **I** | `CHAPTER I · THE CONVERGENCE` | Thời gian dần chậm lại trước cột mốc cuối cùng của niên khóa A3K28. | `clockwork-3d.webp` (`94.3 KB`) | Xoay `-24° → +42°`, phóng `0.82 → 1.22` |
| **II** | `CHAPTER II · STAND ARCHIVE` | Xoay vòng định mệnh, chạm lá bài giữa để khai mở 5 Stand huyền thoại. | 2× `meteor-shard-3d.webp` (`38.6 KB`) | Trôi parallax ngược chiều hai tầng |
| **III** | `CHAPTER III · TO BE CONTINUED` | Chọn Stand đồng hành cùng bạn và lưu lại tấm vé Stand Pass K28. | `memory-disc-3d.webp` (`73.1 KB`) | Xoay `-28° → +36°`, phóng `0.78 → 1.16` |

---

## 2. Cơ chế Sửa lỗi Thẻ 3D, Mở Thẻ Option B & Split-Screen

1. **Sửa dứt điểm lỗi lộ đầu nhân vật sau mặt úp:**
   - Chuyển `.tarot-card` thành `<div role="button" tabindex="0">` (HTML hợp lệ cho phép chứa nút con `<button>` bên trong).
   - **Loại bỏ hoàn toàn `filter` và `opacity < 1` khỏi `.tarot-card` & `.card-flipper`** để trình duyệt không làm phẳng không gian `preserve-3d`; làm tối thẻ phụ bằng lớp `.card-dim-overlay` nằm bên trong mỗi mặt thẻ.
   - Khóa cứng `.card-face--front` và `.card-character-wrap` ở `opacity: 0; visibility: hidden; pointer-events: none;` khi thẻ chưa lật (`:not(.is-flipped)`).
2. **Hiệu ứng trên thẻ đã lật:**
   - **Holographic Foil Sheen (`.card-foil`):** Dải ánh kim cầu vồng dịch chuyển mượt theo `--px / --py` của chuột.
   - **Giám định cấp độ hiếm ở góc trên phải (`.rarity-badge`):** Hiển thị viết tắt **`OH` / `REQ` / `CAL` / `HV`**; rê chuột hoặc focus vào sẽ mở HUD Tooltip phân tích đầy đủ (`OVER HEAVEN`, `REQUIEM`, `CALAMITY`, `HEAVEN`) kèm âm thanh `playRarityPing()`.
   - **Nút mũi tên vòng tròn xem lại (`.card-replay-btn`):** Chỉ gồm biểu tượng SVG `↻` (không có chữ kèm theo), bấm vào để úp thẻ lại và chạy lại trọn vẹn màn nổ triệu hồi!
3. **Kịch bản Mở Thẻ Bùng Nổ Option B (`animeFx.js`, không chớp đảo màu gắt):**
   - **Âm thanh mặc định bật sẵn** (không có nút loa trên thanh công cụ), tự mở khóa `AudioContext` ở cú chạm/nhấn phím đầu tiên.
   - `0 → 260ms`: Tụ lực bằng **Sub-bass Charge Riser** + **vòng tròn ma trận Tarot SVG** xoay tăng tốc.
   - `260ms`: Bùng **Luminous Radial Shockwave Bloom** + **110 tia SVG speedlines** + **64 hạt năng lượng theo màu Stand** + rung nhẹ `3px` + **Za Warudo Bass Drop & SSR Gacha Chord** + xoay lật thẻ `rotateY(180deg)`.
   - `980ms`: Mở **Sân khấu Cuộn để Stand bước ra → Split-Screen** (`#spread-scroll-stage`): cuộn xuống để Stand phóng to bước ra khỏi khung thẻ rồi đỗ sang cột trái (`42%`), bảng thông tin trượt vào cột phải (`58%`).
4. **Thẻ VIP Stand Pass K28 (Lá thứ 6):**
   - Cho phép khách **chọn 1 trong 5 Stand** (*TWOH*, *Star Platinum Requiem*, *Silver Chariot Requiem*, *Wonder of U*, *Made in Heaven*) và in trực tiếp nhân vật cùng tên khách lên ảnh PNG tải về.

---

## 3. Gợi ý & Quy trình tự dựng Vật phẩm 3D nâng cao (Nano Banana 3 → Blender MCP)

Hiện tại website đã sử dụng **4 ảnh 3D Studio Render tách nền WebP** (tổng chỉ `257.0 KB`, tải cực nhanh & 60fps trên mọi điện thoại Zalo). Nếu sau này bạn muốn **nâng cấp thành mô hình 3D xoay 360° thật (`.glb`)**, đây là danh sách vật phẩm nên dựng và quy trình chuẩn tốt nhất:

### A. Danh sách 4 vật phẩm 3D nên có (và 1 tùy chọn thêm)
1. **Requiem Beetle Stand Arrow** (Chương 0) — kim loại vàng cổ + thép obsidian, khảm bọ hung và ngọc tím.
2. **Fractured Time-Stop Clockwork** (Chương I) — đồng hồ bỏ túi chiêm tinh tách 2 vòng số La Mã, lộ bánh răng vàng bên trong.
3. **Stand Meteorite Crystal Shard** (Chương II) — đá thiên thạch đa diện obsidian có mạch năng lượng tím/vàng phát sáng.
4. **Whitesnake Memory DISC** (Chương III) — đĩa quang học bạc phay xước khắc vòng cổ ngữ đồng tâm.
5. *(Tùy chọn)* **3D Metallic Joestar Star Emblem** — huy hiệu ngôi sao 5–8 cánh vàng đồng nổi khối đặt cạnh `TO BE CONTINUED`.

### B. Phương án tạo 3D tối ưu nhất (kết hợp AI + Blender MCP)
1. **Bước 1 — Bản thảo 3D góc chuẩn bằng Nano Banana 3:**
   - Xuất ảnh *front / 3/4 view* trên nền xám trung tính hoặc xanh `#00FF00` (không đổ bóng sàn, ánh sáng studio đều).
2. **Bước 2 — Image-to-3D tạo Mesh nền:**
   - Dùng một trong các công cụ/repo mã nguồn mở hoặc SaaS mạnh nhất hiện nay:
     - **Hunyuan3D-2** hoặc **TripoSR / InstantMesh** (repo open-source chạy local nếu có GPU NVIDIA).
     - **Meshy.ai / Rodin (Hyper3D) / Tripo3D** (web tool xuất thẳng `.glb` sạch topology nhất trong 1–2 phút từ ảnh Nano Banana).
3. **Bước 3 — Tinh chỉnh & Gán vật liệu PBR trong Blender qua `blender-mcp`:**
   - Kết nối `blender-mcp` (chạy server MCP điều khiển Blender bằng Python script):
     - Giảm lưới (`Decimate` xuống `15k–30k tris` để chạy mượt trên web).
     - Gán lại vật liệu `Principled BSDF` chuẩn kim loại (`Metallic = 1.0`, `Roughness = 0.22–0.35`, `Emission` nhẹ cho khe năng lượng vàng/tím).
     - Xuất **glTF/GLB** có nén **Draco** (`< 300–500 KB` mỗi vật phẩm) — hoặc **render chuỗi ảnh PNG/WebP nền trong suốt** theo đúng góc studio (`Cycles / Eevee`) để giữ hiệu năng tối đa như hiện tại!
