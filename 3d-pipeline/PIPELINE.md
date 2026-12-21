# 3D Modeling & Storytelling Pipeline (`thiep-tarot-jojo`)

## 1. Cấu trúc Thư mục Đã Sắp xếp

- `3d-pipeline/blender/scripts/` — Script Python dựng hình tự động trên **Blender 5.3.0** theo từng bước (Graybox → Sculpt → Refine → Materials → Polish → Export `.glb`).
- `3d-pipeline/blender/scenes/` — File `.blend` lưu riêng cho từng model qua các giai đoạn.
- `3d-pipeline/renders/step1-graybox/` — Ảnh render tự quét 4 góc (Front, Side, 3/4, Top) cho Bước 1.
- `3d-pipeline/renders/step2-sculpt/` — Ảnh render MatCap xám cho Bước 2.
- `3d-pipeline/renders/step3-refine/` — Ảnh render cận cảnh bevel/chi tiết cho Bước 3.
- `3d-pipeline/renders/step4-materials/` — Ảnh render PBR + bản kiểm tra Grayscale cho Bước 4.
- `3d-pipeline/renders/step5-polish/` — Ảnh render Turntable & ghép cảnh kiểm duyệt cuối cho Bước 5.
- `public/models/` — Thành phẩm `.glb` đã nén bằng `@gltf-transform/cli` để nạp trực tiếp vào Three.js.
- `src/js/meshes/` — Các module nạp và điều khiển 3D mesh trong website.

## 2. Công cụ & Repo Đã Cài đặt

- **Blender 5.3.0** (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`)
- **Blender MCP** (`c:\Users\ADMIN\Downloads\code\blender-mcp`, môi trường `.venv` Python 3.11 qua `uv`)
- **Three.js** (`^0.187.0`) + **postprocessing** (`^6.39.6`) + **three-bvh-csg** (`^0.0.19`)
- **Lenis** (`^1.3.32`) + **GSAP** (`^3.12.5`)
- **glTF-Transform** (`@gltf-transform/cli` & `@gltf-transform/core` `^4.5.1`)
