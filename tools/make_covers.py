#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tạo ảnh bìa 1200x630 cho bài viết (dùng làm ảnh đầu bài và ảnh chia sẻ Zalo/Facebook).

Cách dùng
  python3 tools/make_covers.py           Chỉ tạo ảnh cho bài chưa có ảnh bìa
  python3 tools/make_covers.py --force   Tạo lại toàn bộ

Yêu cầu: thư viện Pillow (pip3 install Pillow). Bộ dựng trang tools/build.py không cần thư viện này.
Ảnh nền lấy luân phiên từ các ảnh minh họa sạch trong images/, phủ lớp màu xanh và in tiêu đề bài.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "content" / "posts"
W, H = 1200, 630
META_RE = re.compile(r"^\s*<!--meta\s*(\{.*?\})\s*-->", re.S)

# Ảnh nền theo chuyên mục (chỉ dùng ảnh không dính watermark của trang khác)
BACKGROUNDS = {
    "Tổng quan dự án": ["hero-banner.jpg", "gallery-1.jpg"],
    "Giá & chính sách": ["gallery-2.jpg", "shophouse.jpg"],
    "Pháp lý": ["gallery-3.jpg", "gallery-1.jpg"],
    "Vị trí & hạ tầng": ["gallery-1.jpg", "hero-banner.jpg", "gallery-3.jpg"],
    "Thị trường": ["shophouse.jpg", "gallery-2.jpg"],
    "Kinh nghiệm mua nhà": ["gallery-5.jpg", "gallery-3.jpg", "gallery-2.jpg"],
}
FALLBACK = ["hero-banner.jpg", "gallery-2.jpg", "shophouse.jpg", "gallery-3.jpg", "gallery-5.jpg"]

FONT_CANDIDATES = {
    "serif": ["/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf", "/Library/Fonts/Times New Roman Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "C:/Windows/Fonts/timesbd.ttf"],
    "sans": ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"],
    "sans_regular": ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"],
}


def font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    sys.exit("Không tìm thấy phông chữ hỗ trợ tiếng Việt (%s)" % kind)


def cover_crop(img, w, h):
    ratio = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * ratio) + 1, round(img.height * ratio) + 1), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def wrap(draw, text, fnt, max_width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def make(meta, index, out):
    names = BACKGROUNDS.get(meta.get("category", ""), FALLBACK)
    bg_path = ROOT / "images" / names[index % len(names)]
    bg = cover_crop(Image.open(bg_path).convert("RGB"), W, H).filter(ImageFilter.GaussianBlur(1.2))

    # lớp phủ: xanh đậm bên trái, nhạt dần sang phải để vẫn thấy ảnh nền
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = overlay.load()
    for x in range(W):
        t = x / (W - 1)
        alpha = int(238 - 118 * (t ** 1.6))
        for y in range(H):
            shade = 1 - 0.25 * (y / (H - 1))
            px[x, y] = (int(20 * shade), int(72 * shade), int(28 * shade), alpha)
    img = Image.alpha_composite(bg.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(img)

    pad = 72
    # nhãn chuyên mục
    chip_font = font("sans", 22)
    chip = (meta.get("category") or "Tin tức").upper()
    cw = draw.textlength(chip, font=chip_font)
    draw.rounded_rectangle((pad, 64, pad + cw + 44, 64 + 46), radius=23, fill=(255, 255, 255, 235))
    draw.text((pad + 22, 64 + 11), chip, font=chip_font, fill=(27, 94, 32))

    # tiêu đề: tự co chữ để vừa tối đa 4 dòng
    title = meta.get("cover_title") or meta.get("short_title") or meta["title"]
    max_w = W - pad * 2 - 120
    for size in (66, 60, 54, 48, 44, 40):
        title_font = font("serif", size)
        lines = wrap(draw, title, title_font, max_w)
        if len(lines) <= 4:
            break
    line_h = int(size * 1.2)
    y = 150 + max(0, (4 - len(lines))) * line_h // 3
    for line in lines:
        draw.text((pad, y), line, font=title_font, fill=(255, 255, 255))
        y += line_h

    # vạch nhấn + chân ảnh
    draw.rounded_rectangle((pad, y + 16, pad + 90, y + 22), radius=3, fill=(129, 199, 132))
    foot_font = font("sans", 24)
    small_font = font("sans_regular", 21)
    draw.text((pad, H - 96), "ecoparkninhbinh.org", font=foot_font, fill=(255, 255, 255))
    draw.text((pad, H - 62), "Thông tin có nguồn, cập nhật theo văn bản · Tư vấn: 0966 271 887", font=small_font, fill=(220, 236, 221))

    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "JPEG", quality=84, optimize=True, progressive=True)


def main():
    force = "--force" in sys.argv
    made = 0
    counters = {}
    for path in sorted(POSTS.glob("*.html")):
        m = META_RE.match(path.read_text(encoding="utf-8"))
        if not m:
            continue
        meta = json.loads(m.group(1))
        image = meta.get("image", "")
        if not image.startswith("images/covers/"):
            continue
        cat = meta.get("category", "")
        index = counters.get(cat, 0)
        counters[cat] = index + 1
        out = ROOT / image
        if out.exists() and not force:
            continue
        make(meta, index, out)
        made += 1
        print("  đã tạo %s" % image)
    print("Đã tạo %d ảnh bìa." % made)


if __name__ == "__main__":
    main()
