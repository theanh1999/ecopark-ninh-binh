#!/usr/bin/env python3
"""Tạo bản WebP nhẹ cho ảnh trang chủ và ảnh bìa bài viết (cần Pillow).

Chạy:  python3 tools/optimize_images.py           # chỉ tạo tệp còn thiếu hoặc cũ hơn ảnh gốc
       python3 tools/optimize_images.py --force   # tạo lại toàn bộ

Đầu ra:
  images/opt/<tên>.webp        bản đủ cỡ (dùng khi bấm phóng to, ảnh nền máy tính)
  images/opt/<tên>-800.webp    bản rộng 800 px (thẻ sản phẩm, thư viện ảnh)
  images/opt/hero-banner-bg.webp  ảnh nền đầu trang cho máy tính
  images/opt/hero-banner-m.webp   ảnh nền đầu trang cho điện thoại (cắt phần giữa, 800 x 768)
  images/opt/lien-ke-800.webp  phần dãy nhà phố cắt từ gallery-2.jpg (thẻ Nhà liền kề)
  images/covers/<slug>.webp và <slug>-640.webp  ảnh bìa bài viết

Ảnh JPG gốc vẫn giữ nguyên: mạng xã hội (og:image) và dữ liệu có cấu trúc dùng bản JPG.
tools/build.py tự gọi bước này mỗi lần build, nên thay một ảnh gốc trong images/ xong chỉ cần chạy build.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
OPT = IMAGES / "opt"
COVERS = IMAGES / "covers"

# Ảnh trang chủ: tên tệp gốc (không đuôi)
HOME_IMAGES = ["hero-banner", "gallery-1", "gallery-2", "gallery-3", "gallery-5", "gallery-6", "shophouse"]

# Ảnh cắt riêng: (tệp gốc, tên đầu ra, khung cắt theo tỉ lệ (trái, trên, phải, dưới), chiều rộng, chất lượng)
CROPS = [
    ("hero-banner", "hero-banner-bg", (0.0, 0.0, 1.0, 1.0), 1344, 64),   # ảnh nền máy tính (nằm dưới lớp phủ tối)
    ("hero-banner", "hero-banner-m", (0.2024, 0.0, 0.7976, 1.0), 800, 58),  # ảnh nền điện thoại
    ("gallery-2", "lien-ke-800", (0.40, 0.34, 1.0, 1.0), 800, 76),
]


def stale(src, out, force):
    return force or not out.exists() or out.stat().st_mtime < src.stat().st_mtime


def save(img, out, width, quality):
    if width and img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "WEBP", quality=quality, method=6)
    return out.stat().st_size


def run(force=False, quiet=False):
    """Tạo các tệp WebP còn thiếu hoặc cũ hơn ảnh gốc; trả về số tệp đã tạo."""
    say = (lambda *a: None) if quiet else print
    made, total_src, total_out = 0, 0, 0

    for name in HOME_IMAGES:
        src = IMAGES / (name + ".jpg")
        if not src.exists():
            say("  THIẾU ảnh gốc: %s" % src.relative_to(ROOT))
            continue
        img = None
        for out, width, quality in ((OPT / (name + ".webp"), None, 78), (OPT / (name + "-800.webp"), 800, 76)):
            if stale(src, out, force):
                img = img or Image.open(src).convert("RGB")
                size = save(img, out, width, quality)
                made += 1
                say("  %-34s %4d KB  (gốc %d KB)" % (out.relative_to(ROOT), size // 1024, src.stat().st_size // 1024))

    for src_name, out_name, box, width, quality in CROPS:
        src = IMAGES / (src_name + ".jpg")
        out = OPT / (out_name + ".webp")
        if src.exists() and stale(src, out, force):
            img = Image.open(src).convert("RGB")
            w, h = img.size
            img = img.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
            size = save(img, out, width, quality)
            made += 1
            say("  %-34s %4d KB  (cắt từ %s.jpg)" % (out.relative_to(ROOT), size // 1024, src_name))

    for src in sorted(COVERS.glob("*.jpg")):
        img = None
        for out, width, quality in ((src.with_suffix(".webp"), None, 80), (src.with_name(src.stem + "-640.webp"), 640, 78)):
            if stale(src, out, force):
                img = img or Image.open(src).convert("RGB")
                size = save(img, out, width, quality)
                made += 1
                total_src += src.stat().st_size if width is None else 0
                total_out += size if width is None else 0
    if total_src:
        say("  ảnh bìa: %d KB JPG -> %d KB WebP (bản đủ cỡ)" % (total_src // 1024, total_out // 1024))
    return made


def main():
    made = run(force="--force" in sys.argv)
    print("Đã tạo %d tệp WebP." % made)


if __name__ == "__main__":
    main()
