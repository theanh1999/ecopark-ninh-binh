#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bộ sinh trang tĩnh cho ecoparkninhbinh.org (không cần cài thêm thư viện).

Đầu vào
  content/site.json        Thông tin chung: hotline, email, mạng xã hội, tác giả
  content/posts/*.html     Bài viết: khối <!--meta {...} --> ở đầu + nội dung HTML
  content/pages/*.html     Trang tĩnh (giới thiệu, chính sách...) — cùng định dạng

Đầu ra (ghi thẳng vào thư mục gốc của website)
  tin-tuc/index.html                Trang danh sách bài viết
  tin-tuc/<slug>/index.html         Từng bài viết
  <slug>/index.html                 Từng trang tĩnh
  sitemap.xml, feed.xml             Cho Google và trình đọc tin
  index.html                        Chỉ cập nhật khối "bài viết mới" và khối JSON-LD giữa các dòng đánh dấu

Cách dùng
  python3 tools/build.py            Sinh toàn bộ và in cảnh báo (nếu có)
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
POSTS_DIR = CONTENT / "posts"
PAGES_DIR = CONTENT / "pages"
BLOG = "tin-tuc"
BLOG_TITLE = "Tin tức & phân tích"
TZ = "+07:00"

META_RE = re.compile(r"^\s*<!--meta\s*(\{.*?\})\s*-->", re.S)
HEADING_RE = re.compile(r"<(h2|h3)(\s[^>]*)?>(.*?)</\1>", re.S | re.I)
WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


def asset_ver(rel):
    """Mã phiên bản ngắn theo nội dung tệp, gắn vào địa chỉ CSS/JS (?v=...).

    Trình duyệt được phép lưu đệm CSS/JS nhiều ngày (xem _headers); mỗi khi tệp đổi,
    mã này đổi theo nên khách luôn nhận bản mới ngay sau khi triển khai.
    """
    if rel not in _VER_CACHE:
        _VER_CACHE[rel] = hashlib.sha1((ROOT / rel).read_bytes()).hexdigest()[:8]
    return _VER_CACHE[rel]


_VER_CACHE = {}
IMG_REF_RE = re.compile(
    r"""(?<=["'(\s,])((?:\.\./|/)?images/[A-Za-z0-9_./-]+?\.(?:webp|jpe?g|png|svg))(?:\?v=[0-9a-f]+)?(?=["')\s,])""")


def version_images(text):
    """Gắn mã phiên bản (?v=...) vào địa chỉ ảnh nội bộ trong HTML/CSS.

    Ảnh được trình duyệt lưu đệm nhiều ngày; nhờ mã này, thay một ảnh rồi build lại là khách thấy ảnh mới ngay.
    Địa chỉ tuyệt đối (og:image, dữ liệu có cấu trúc) được giữ nguyên.
    """
    def repl(m):
        ref = m.group(1)
        rel = ref[3:] if ref.startswith("../") else ref.lstrip("/")
        if not (ROOT / rel).is_file():
            return m.group(0)
        return "%s?v=%s" % (ref, asset_ver(rel))
    return IMG_REF_RE.sub(repl, text)


def refresh_images():
    """Tạo các bản WebP còn thiếu hoặc cũ hơn ảnh gốc (tools/optimize_images.py, cần Pillow)."""
    try:
        import optimize_images
    except ImportError:
        warn("không chạy được bước tạo ảnh WebP (cần Pillow: pip3 install Pillow)")
        return
    made = optimize_images.run(quiet=True)
    if made:
        print("Đã tạo/cập nhật %d tệp ảnh WebP" % made)


def version_css():
    """Gắn mã phiên bản cho ảnh nền trong CSS (phải chạy trước khi tính mã phiên bản của chính tệp CSS)."""
    for rel in ("css/styles.css", "css/article.css"):
        path = ROOT / rel
        old = path.read_text(encoding="utf-8")
        new = version_images(old)
        if new != old:
            path.write_text(new, encoding="utf-8")


def webp_variant(image, suffix=""):
    """Bản WebP của một ảnh (tạo bằng tools/optimize_images.py); chưa có thì dùng ảnh gốc."""
    path = Path(image)
    cand = path.with_name(path.stem + suffix + ".webp")
    if (ROOT / cand).exists():
        return cand.as_posix()
    if path.suffix.lower() in (".jpg", ".jpeg", ".png"):
        warn("chưa có %s — chạy python3 tools/optimize_images.py" % cand.as_posix())
    return image


def e(value):
    return html.escape(str(value), quote=True)


def strip_tags(text):
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def slugify(text):
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()


def fmt_date(iso):
    d = dt.date.fromisoformat(iso)
    return "%02d/%02d/%d" % (d.day, d.month, d.year)


def iso_dt(iso):
    return iso + "T08:00:00" + TZ


def rfc822(iso):
    d = dt.date.fromisoformat(iso)
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return "%s, %02d %s %d 08:00:00 +0700" % (days[d.weekday()], d.day, months[d.month - 1], d.year)


# ---------------------------------------------------------------- icons
ICON = {
    "phone": '<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.6 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1 11.4 11.4 0 0 0 .6 3.6 1 1 0 0 1-.25 1z"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "user": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>',
    "check": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    "send": '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
}


# ---------------------------------------------------------------- loading
def load_site():
    return json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))


def load_doc(path, kind):
    raw = path.read_text(encoding="utf-8")
    m = META_RE.match(raw)
    if not m:
        sys.exit("LỖI: %s thiếu khối <!--meta {...} --> ở đầu tệp" % path.name)
    try:
        meta = json.loads(m.group(1))
    except json.JSONDecodeError as err:
        sys.exit("LỖI: khối meta của %s không phải JSON hợp lệ: %s" % (path.name, err))
    doc = dict(meta)
    doc["slug"] = meta.get("slug") or path.stem
    doc["kind"] = kind
    doc["raw_body"] = raw[m.end():].strip()
    for key in ("title", "description"):
        if not doc.get(key):
            sys.exit("LỖI: %s thiếu trường bắt buộc '%s'" % (path.name, key))
    if kind == "post":
        for key in ("date", "category"):
            if not doc.get(key):
                sys.exit("LỖI: %s thiếu trường bắt buộc '%s'" % (path.name, key))
    doc.setdefault("date", dt.date.today().isoformat())
    doc.setdefault("updated", doc["date"])
    return doc


def process_body(doc):
    """Thêm id cho tiêu đề, bọc bảng, lazy-load ảnh; trả về (html, mục lục)."""
    body = doc["raw_body"]
    toc, used = [], set()

    def repl(m):
        tag, attrs, inner = m.group(1).lower(), m.group(2) or "", m.group(3)
        text = strip_tags(inner).strip()
        idm = re.search(r'id="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            base = slugify(text)[:60].strip("-") or "muc"
            hid, n = base, 2
            while hid in used:
                hid = "%s-%d" % (base, n)
                n += 1
            attrs = ' id="%s"%s' % (hid, attrs)
        used.add(hid)
        if tag == "h2":
            toc.append((hid, text))
        return "<%s%s>%s</%s>" % (tag, attrs, inner, tag)

    body = HEADING_RE.sub(repl, body)
    body = re.sub(r"<table(\s[^>]*)?>", lambda m: '<div class="table-wrap"><table%s>' % (m.group(1) or ""), body)
    body = body.replace("</table>", "</table></div>")

    def img(m):
        tag = m.group(0)
        if "loading=" not in tag:
            tag = tag[:-1].rstrip("/").rstrip() + ' loading="lazy" decoding="async">'
        if "alt=" not in tag:
            warn("%s: có ảnh thiếu thuộc tính alt" % doc["slug"])
        return tag

    body = re.sub(r"<img\b[^>]*>", img, body)
    words = len(strip_tags(body).split())
    doc["body"], doc["toc"], doc["words"] = body, toc, words
    doc["minutes"] = max(1, round(words / 230.0))


# ---------------------------------------------------------------- shared chrome
def page_title(base, site):
    """Thẻ <title>: chỉ nối tên website khi tiêu đề chưa chứa tên đó và tổng độ dài còn gọn (≤ 65 ký tự)."""
    name = site["site_name"]
    full = "%s | %s" % (base, name)
    if name.lower() in base.lower() or len(full) > 65:
        return base
    return full


def head(site, title, description, url, image, og_type="website", extra="", robots="index, follow, max-image-preview:large"):
    base = site["base_url"]
    img_abs = base + "/" + image.lstrip("/")
    return """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <meta name="description" content="{desc}">
    <meta name="robots" content="{robots}">
    <link rel="canonical" href="{url}">
    <meta property="og:type" content="{og_type}">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{desc}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{img}">
    <meta property="og:locale" content="vi_VN">
    <meta property="og:site_name" content="{site_name}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{desc}">
    <meta name="twitter:image" content="{img}">
    <link rel="icon" type="image/svg+xml" href="/favicon.svg">
    <link rel="apple-touch-icon" href="/images/site-logo.png">
    <link rel="alternate" type="application/rss+xml" title="{site_name} — {blog_title}" href="/feed.xml">
    <link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="/css/article.css?v={css_ver}">
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
    <noscript><link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet"></noscript>
{extra}</head>
<body>
""".format(title=e(title), desc=e(description), robots=robots, url=e(url), og_type=og_type, img=e(img_abs),
           site_name=e(site["site_name"]), blog_title=e(BLOG_TITLE), extra=extra, css_ver=asset_ver("css/article.css"))


def header(site, active=""):
    items = [
        ("Tổng quan", "/#overview", ""),
        ("Pháp lý", "/#legal", ""),
        ("Vị trí", "/#location", ""),
        ("Sản phẩm", "/#products", ""),
        ("Giá bán", "/#pricing", ""),
        ("Tin tức", "/%s/" % BLOG, "blog"),
        ("Giới thiệu", "/gioi-thieu/", "about"),
    ]
    links = "".join(
        '<li><a href="%s"%s>%s</a></li>' % (href, ' aria-current="page" class="is-active"' if key and key == active else "", label)
        for label, href, key in items
    )
    return """<a class="skip-link" href="#noi-dung">Bỏ qua, tới nội dung chính</a>
<header class="site-header" id="siteHeader">
    <div class="wrap header-inner">
        <a class="brand" href="/" aria-label="{name} — trang chủ"><img src="/{logo}" alt="" width="40" height="40"><span>ECOPARK <b>NINH BÌNH</b></span></a>
        <button class="nav-toggle" id="navToggle" type="button" aria-expanded="false" aria-controls="siteNav" aria-label="Mở menu">{menu}</button>
        <nav class="site-nav" id="siteNav" aria-label="Điều hướng chính">
            <ul>{links}<li><a class="nav-cta" href="/#contact">{send} Đăng ký nhận tin</a></li></ul>
        </nav>
    </div>
</header>
""".format(name=e(site["site_name"]), menu=ICON["menu"], links=links, send=ICON["send"], logo=e(site["logo"]))


def footer(site, posts):
    latest = "".join('<li><a href="/%s/%s/">%s</a></li>' % (BLOG, p["slug"], e(p.get("short_title") or p["title"])) for p in posts[:5])
    year = dt.date.today().year
    return """<footer class="site-footer">
    <div class="wrap footer-grid">
        <div>
            <div class="footer-brand">ECOPARK <b>NINH BÌNH</b></div>
            <p>{disclosure}</p>
            <p class="footer-social"><a href="{fb}" target="_blank" rel="noopener">Facebook</a><a href="{zalo}" target="_blank" rel="noopener">Nhóm Zalo</a><a href="{tiktok}" target="_blank" rel="noopener">TikTok</a></p>
        </div>
        <div>
            <h2>Dự án</h2>
            <ul><li><a href="/#overview">Tổng quan</a></li><li><a href="/#developer">Chủ đầu tư</a></li><li><a href="/#legal">Pháp lý &amp; tiến độ</a></li><li><a href="/#location">Vị trí</a></li><li><a href="/#products">Sản phẩm</a></li><li><a href="/#pricing">Giá bán</a></li><li><a href="/#faq">Câu hỏi thường gặp</a></li></ul>
        </div>
        <div>
            <h2>Bài viết mới</h2>
            <ul>{latest}<li><a href="/{blog}/">Xem tất cả bài viết →</a></li></ul>
        </div>
        <div>
            <h2>Liên hệ tư vấn</h2>
            <ul><li>Hotline: <a href="tel:{phone}">{phone_display}</a></li><li>Email: <a href="mailto:{email}">{email}</a></li><li>{hours}</li><li><a href="/gioi-thieu/">Giới thiệu &amp; nguyên tắc biên tập</a></li><li><a href="/chinh-sach-bao-mat/">Chính sách bảo mật</a></li></ul>
        </div>
    </div>
    <div class="wrap footer-bottom">&copy; {year} {label}. Website thông tin dự án, không phải tài liệu giao dịch chính thức của chủ đầu tư. “Ecopark” là nhãn hiệu của chủ sở hữu tương ứng, được nhắc đến ở đây như tên thị trường đang gọi dự án.</div>
</footer>
<div class="float-actions" aria-label="Liên hệ nhanh">
    <a class="float-zalo" href="{zalo}" target="_blank" rel="noopener" aria-label="Tham gia nhóm Zalo">Zalo</a>
    <a class="float-call" href="tel:{phone}" aria-label="Gọi {phone_display}">{phone_icon}</a>
</div>
<nav class="mobile-cta-bar" aria-label="Liên hệ nhanh trên điện thoại">
    <a href="tel:{phone}">{phone_icon} Gọi</a>
    <a href="{zalo}" target="_blank" rel="noopener">{chat_icon} Zalo</a>
    <a class="is-primary" href="/#contact">{send_icon} Đăng ký</a>
</nav>
<script src="/js/site.js?v={js_ver}" defer></script>
</body>
</html>
""".format(disclosure=e(site["disclosure"]), fb=e(site["facebook"]), zalo=e(site["zalo_group"]), tiktok=e(site["tiktok"]),
           latest=latest, blog=BLOG, phone=e(site["phone"]), phone_display=e(site["phone_display"]), email=e(site["email"]),
           hours=e(site["hours"]), year=year, label=e(site["site_label"]), phone_icon=ICON["phone"], js_ver=asset_ver("js/site.js"),
           chat_icon=ICON["chat"], send_icon=ICON["send"])


def publisher_node(site):
    base = site["base_url"]
    return {
        "@type": "Organization",
        "@id": base + "/#organization",
        "name": site["site_label"],
        "alternateName": site["tagline"],
        "url": base + "/",
        "logo": {"@type": "ImageObject", "url": base + "/" + site["logo"], "width": 512, "height": 512},
        "telephone": site["phone_intl"],
        "email": site["email"],
        "sameAs": [site["facebook"], site["tiktok"]],
    }


def breadcrumb_node(site, trail):
    base = site["base_url"]
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": base + path}
            for i, (name, path) in enumerate(trail)
        ],
    }


def jsonld(graph):
    data = {"@context": "https://schema.org", "@graph": graph}
    text = json.dumps(data, ensure_ascii=False, indent=None, separators=(",", ":")).replace("</", "<\\/")
    return '    <script type="application/ld+json">%s</script>\n' % text


def breadcrumb_html(trail):
    parts = []
    for i, (name, path) in enumerate(trail):
        if i == len(trail) - 1:
            parts.append('<li aria-current="page">%s</li>' % e(name))
        else:
            parts.append('<li><a href="%s">%s</a></li>' % (path, e(name)))
    return '<nav class="crumbs" aria-label="Đường dẫn"><ol>%s</ol></nav>' % "".join(parts)


def post_card(p, heading="h3"):
    return """<article class="post-card">
    <a class="post-card-img" href="/{blog}/{slug}/" tabindex="-1" aria-hidden="true"><img src="/{img}" alt="" loading="lazy" decoding="async" width="640" height="336"></a>
    <div class="post-card-body">
        <span class="chip">{cat}</span>
        <{h}><a href="/{blog}/{slug}/">{title}</a></{h}>
        <p>{desc}</p>
        <div class="post-card-meta"><span>{cal} {date}</span><span>{clock} {minutes} phút đọc</span></div>
    </div>
</article>""".format(blog=BLOG, slug=p["slug"], img=e(webp_variant(p["image"], "-640")), cat=e(p["category"]), h=heading, title=e(p["title"]),
                     desc=e(p["description"]), cal=ICON["calendar"], date=fmt_date(p["updated"]), clock=ICON["clock"], minutes=p["minutes"])


def cta_box(site, title="Muốn biết sớm khi dự án công bố giá và mở bán?",
            text="Dự án chưa có bảng giá và chưa mở bán chính thức. Để lại thông tin hoặc gọi trực tiếp: chúng tôi báo ngay khi có văn bản pháp lý mới, bảng giá hoặc lịch mở bán, kèm tài liệu để bạn tự đối chiếu. Tư vấn miễn phí, không thu tiền giữ chỗ."):
    return """<aside class="cta-box" aria-label="Liên hệ tư vấn">
    <div><h2>{title}</h2><p>{text}</p></div>
    <div class="cta-actions">
        <a class="btn btn-light" href="tel:{phone}">{phone_icon} {phone_display}</a>
        <a class="btn btn-ghost" href="{zalo}" target="_blank" rel="noopener">{chat} Nhóm Zalo dự án</a>
        <a class="btn btn-ghost" href="/#contact">{send} Đăng ký tư vấn</a>
    </div>
</aside>""".format(title=e(title), text=e(text), phone=e(site["phone"]), phone_icon=ICON["phone"], phone_display=e(site["phone_display"]),
                   zalo=e(site["zalo_group"]), chat=ICON["chat"], send=ICON["send"])


# ---------------------------------------------------------------- pages
def render_post(site, post, posts):
    base = site["base_url"]
    url = "%s/%s/%s/" % (base, BLOG, post["slug"])
    trail = [("Trang chủ", "/"), (BLOG_TITLE, "/%s/" % BLOG), (post.get("short_title") or post["title"], "/%s/%s/" % (BLOG, post["slug"]))]
    author = post.get("author") or site["author_name"]

    article = {
        "@type": "BlogPosting",
        "@id": url + "#article",
        "headline": post["title"][:110],
        "description": post["description"],
        "image": [base + "/" + post["image"]],
        "datePublished": iso_dt(post["date"]),
        "dateModified": iso_dt(post["updated"]),
        "inLanguage": "vi-VN",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "articleSection": post["category"],
        "wordCount": post["words"],
        "author": {"@type": "Organization", "name": author, "url": base + "/gioi-thieu/"},
        "publisher": {"@id": base + "/#organization"},
    }
    if post.get("keywords"):
        article["keywords"] = ", ".join(post["keywords"])
    graph = [article, publisher_node(site), breadcrumb_node(site, trail)]
    faq = post.get("faq") or []
    if faq:
        graph.append({
            "@type": "FAQPage",
            "@id": url + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": item["q"], "acceptedAnswer": {"@type": "Answer", "text": strip_tags(item["a"]).strip()}}
                for item in faq
            ],
        })
    extra = (
        '    <meta property="article:published_time" content="%s">\n'
        '    <meta property="article:modified_time" content="%s">\n'
        '    <meta property="article:section" content="%s">\n' % (iso_dt(post["date"]), iso_dt(post["updated"]), e(post["category"]))
    ) + jsonld(graph)

    out = [head(site, page_title(post.get("seo_title") or post["title"], site), post["description"], url,
                post["image"], og_type="article", extra=extra), header(site, "blog")]

    updated_note = ""
    if post["updated"] != post["date"]:
        updated_note = '<span>Đăng: %s</span>' % fmt_date(post["date"])
    out.append("""<main id="noi-dung">
<div class="wrap">
    {crumbs}
    <header class="article-head">
        <a class="chip" href="/{blog}/#{cat_slug}">{cat}</a>
        <h1>{title}</h1>
        <p class="article-lead">{desc}</p>
        <div class="article-meta">
            <span>{user} {author}</span>
            <span>{cal} Cập nhật: <time datetime="{updated_iso}">{updated}</time></span>
            {updated_note}
            <span>{clock} {minutes} phút đọc</span>
        </div>
    </header>
</div>
<div class="wrap article-layout">
<article class="article-main">
""".format(crumbs=breadcrumb_html(trail), blog=BLOG, cat_slug=slugify(post["category"]), cat=e(post["category"]), title=e(post["title"]),
           desc=e(post["description"]), user=ICON["user"], author=e(author), cal=ICON["calendar"], updated_iso=post["updated"],
           updated=fmt_date(post["updated"]), updated_note=updated_note, clock=ICON["clock"], minutes=post["minutes"]))

    out.append('<figure class="article-cover"><img src="/%s" alt="%s" width="1200" height="630" fetchpriority="high" decoding="async">%s</figure>\n' % (
        e(webp_variant(post["image"])), e(post.get("image_alt") or post["title"]),
        "<figcaption>%s</figcaption>" % e(post["image_caption"]) if post.get("image_caption") else ""))

    if post.get("summary"):
        items = "".join("<li>%s</li>" % s for s in post["summary"])
        out.append('<section class="takeaways" aria-label="Tóm tắt nhanh"><h2>Tóm tắt nhanh</h2><ul>%s</ul></section>\n' % items)

    if len(post["toc"]) >= 3:
        toc_items = "".join('<li><a href="#%s">%s</a></li>' % (hid, e(text)) for hid, text in post["toc"])
        out.append('<details class="toc-inline" open><summary>Nội dung bài viết</summary><ol>%s</ol></details>\n' % toc_items)

    out.append('<div class="prose">\n%s\n</div>\n' % post["body"])

    if faq:
        items = "".join('<details class="faq-item"><summary>%s</summary><div class="faq-answer">%s</div></details>' % (e(i["q"]), i["a"]) for i in faq)
        out.append('<section class="faq-block" id="cau-hoi-thuong-gap"><h2>Câu hỏi thường gặp</h2>%s</section>\n' % items)

    if post.get("sources"):
        items = "".join(
            '<li><a href="%s" target="_blank" rel="noopener nofollow">%s</a>%s</li>' % (e(s["url"]), e(s["title"]), " — %s" % e(s["note"]) if s.get("note") else "")
            if s.get("url") else "<li>%s</li>" % e(s["title"])
            for s in post["sources"])
        out.append('<section class="sources"><h2>Nguồn tham khảo</h2><ol>%s</ol></section>\n' % items)

    out.append("""<aside class="disclaimer"><strong>Lưu ý:</strong> Thông tin trong bài được tổng hợp đến ngày {updated} từ văn bản công khai của cơ quan nhà nước và báo chí; pháp lý, giá bán và tiến độ có thể thay đổi theo từng thời điểm. Bài viết mang tính tham khảo, không phải lời khuyên đầu tư hay cam kết của chủ đầu tư. Vui lòng đối chiếu với hợp đồng và hồ sơ pháp lý chính thức trước khi giao dịch.</aside>
<aside class="author-box">
    <img src="/images/site-logo.png" alt="" width="64" height="64" loading="lazy">
    <div><p class="author-name">{author}</p><p class="author-role">{role}</p><p>{bio} <a href="/gioi-thieu/">Tìm hiểu thêm về chúng tôi</a>.</p></div>
</aside>
{cta}
</article>
""".format(updated=fmt_date(post["updated"]), author=e(author), role=e(site["author_role"]), bio=e(site["author_bio"]), cta=cta_box(site)))

    # sidebar
    toc_side = ""
    if len(post["toc"]) >= 3:
        toc_side = '<nav class="toc-side" aria-label="Mục lục"><h2>Trong bài này</h2><ol>%s</ol></nav>' % "".join(
            '<li><a href="#%s">%s</a></li>' % (hid, e(text)) for hid, text in post["toc"])
    out.append("""<aside class="article-side">
    {toc}
    <div class="side-card">
        <h2>Tư vấn trực tiếp</h2>
        <p>Dự án chưa có bảng giá và chưa mở bán. Gọi hoặc để lại thông tin để được báo khi có văn bản pháp lý mới hoặc bảng giá chính thức.</p>
        <a class="btn btn-primary" href="tel:{phone}">{phone_icon} {phone_display}</a>
        <a class="btn btn-outline" href="/#contact">Đăng ký nhận tin</a>
    </div>
</aside>
</div>
""".format(toc=toc_side, phone=e(site["phone"]), phone_icon=ICON["phone"], phone_display=e(site["phone_display"])))

    related = pick_related(post, posts)
    if related:
        out.append('<section class="related"><div class="wrap"><h2>Bài viết liên quan</h2><div class="post-grid">%s</div></div></section>\n' % "".join(post_card(p) for p in related))
    out.append("</main>\n")
    out.append(footer(site, posts))
    return "".join(out)


def pick_related(post, posts, n=3):
    by_slug = {p["slug"]: p for p in posts}
    chosen = [by_slug[s] for s in post.get("related", []) if s in by_slug and s != post["slug"]]
    for s in post.get("related", []):
        if s not in by_slug:
            warn("%s: bài liên quan '%s' không tồn tại" % (post["slug"], s))
    pool = [p for p in posts if p["slug"] != post["slug"] and p not in chosen]
    pool.sort(key=lambda p: (p["category"] != post["category"], -dt.date.fromisoformat(p["updated"]).toordinal()))
    return (chosen + pool)[:n]


def render_blog_index(site, posts):
    base = site["base_url"]
    url = "%s/%s/" % (base, BLOG)
    trail = [("Trang chủ", "/"), (BLOG_TITLE, "/%s/" % BLOG)]
    title = "Tin tức & phân tích Ecopark Ninh Bình: giá, pháp lý, tiến độ"
    desc = "Tổng hợp bài viết có nguồn về dự án Ecopark Ninh Bình: chủ đầu tư, quy hoạch, pháp lý, giá bán, tiến độ, hạ tầng, thị trường bất động sản Ninh Bình và kinh nghiệm mua nhà."
    graph = [
        {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": title, "description": desc, "inLanguage": "vi-VN",
         "isPartOf": {"@type": "WebSite", "@id": base + "/#website"}},
        publisher_node(site),
        breadcrumb_node(site, trail),
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": "%s/%s/%s/" % (base, BLOG, p["slug"]), "name": p["title"]}
            for i, p in enumerate(posts)]},
    ]
    out = [head(site, title, desc, url, site["default_image"], extra=jsonld(graph)), header(site, "blog")]
    out.append("""<main id="noi-dung">
<div class="wrap">
    {crumbs}
    <header class="page-head">
        <h1>Tin tức &amp; phân tích dự án Ecopark Ninh Bình</h1>
        <p>Bài viết do đội ngũ tư vấn biên soạn từ văn bản công khai của cơ quan nhà nước và báo chí chính thống. Mỗi bài đều ghi ngày cập nhật và nguồn để bạn tự kiểm chứng; điều chưa xác minh được thì ghi rõ là chưa xác minh.</p>
    </header>
""".format(crumbs=breadcrumb_html(trail)))

    cats = []
    for p in posts:
        if p["category"] not in cats:
            cats.append(p["category"])
    order = site.get("category_order") or []
    cats.sort(key=lambda c: order.index(c) if c in order else len(order))
    out.append('<nav class="cat-nav" aria-label="Chuyên mục">%s</nav>\n' % "".join(
        '<a class="chip" href="#%s">%s <small>%d</small></a>' % (slugify(c), e(c), sum(1 for p in posts if p["category"] == c)) for c in cats))

    featured = [p for p in posts if p.get("featured")][:1] or posts[:1]
    if featured:
        f = featured[0]
        out.append("""<article class="post-feature">
    <a class="post-feature-img" href="/{blog}/{slug}/" tabindex="-1" aria-hidden="true"><img src="/{img}" alt="" width="1200" height="630" fetchpriority="high" decoding="async"></a>
    <div><span class="chip">{cat}</span><h2><a href="/{blog}/{slug}/">{title}</a></h2><p>{desc}</p>
    <div class="post-card-meta"><span>{cal} {date}</span><span>{clock} {minutes} phút đọc</span></div>
    <a class="btn btn-primary" href="/{blog}/{slug}/">Đọc bài viết {arrow}</a></div>
</article>
""".format(blog=BLOG, slug=f["slug"], img=e(webp_variant(f["image"])), cat=e(f["category"]), title=e(f["title"]), desc=e(f["description"]),
           cal=ICON["calendar"], date=fmt_date(f["updated"]), clock=ICON["clock"], minutes=f["minutes"], arrow=ICON["arrow"]))

    for c in cats:
        group = [p for p in posts if p["category"] == c]
        out.append('<section class="cat-section" id="%s"><h2>%s</h2><div class="post-grid">%s</div></section>\n' % (
            slugify(c), e(c), "".join(post_card(p) for p in group)))
    out.append("</div>\n%s</main>\n" % ('<div class="wrap">%s</div>' % cta_box(site)))
    out.append(footer(site, posts))
    return "".join(out)


def render_page(site, page, posts):
    base = site["base_url"]
    url = "%s/%s/" % (base, page["slug"])
    trail = [("Trang chủ", "/"), (page.get("short_title") or page["title"], "/%s/" % page["slug"])]
    graph = [
        {"@type": page.get("schema_type", "WebPage"), "@id": url + "#page", "url": url, "name": page["title"], "description": page["description"],
         "inLanguage": "vi-VN", "dateModified": iso_dt(page["updated"]), "isPartOf": {"@type": "WebSite", "@id": base + "/#website"},
         "about": {"@id": base + "/#organization"}},
        publisher_node(site),
        breadcrumb_node(site, trail),
    ]
    robots = "noindex, follow" if page.get("noindex") else "index, follow, max-image-preview:large"
    out = [head(site, page_title(page.get("seo_title") or page["title"], site), page["description"], url, page.get("image") or site["default_image"],
                extra=jsonld(graph), robots=robots), header(site, page.get("nav", ""))]
    out.append("""<main id="noi-dung">
<div class="wrap">
    {crumbs}
    <header class="page-head"><h1>{title}</h1><p>{desc}</p><p class="page-updated">Cập nhật: <time datetime="{iso}">{date}</time></p></header>
    <div class="page-body prose">
{body}
    </div>
    {cta}
</div>
</main>
""".format(crumbs=breadcrumb_html(trail), title=e(page["title"]), desc=e(page["description"]), iso=page["updated"], date=fmt_date(page["updated"]),
           body=page["body"], cta="" if page.get("no_cta") else cta_box(site)))
    out.append(footer(site, posts))
    return "".join(out)


# ---------------------------------------------------------------- feeds
def render_sitemap(site, posts, pages):
    base = site["base_url"]
    latest = max([p["updated"] for p in posts] + [home_updated()])
    rows = [(base + "/", latest, None)]
    if posts:
        rows.append(("%s/%s/" % (base, BLOG), max(p["updated"] for p in posts), None))
    for p in posts:
        rows.append(("%s/%s/%s/" % (base, BLOG, p["slug"]), p["updated"], base + "/" + p["image"]))
    for p in pages:
        if not p.get("noindex"):
            rows.append(("%s/%s/" % (base, p["slug"]), p["updated"], None))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for loc, lastmod, image in rows:
        img = "<image:image><image:loc>%s</image:loc></image:image>" % e(image) if image else ""
        out.append("  <url><loc>%s</loc><lastmod>%s</lastmod>%s</url>" % (e(loc), lastmod, img))
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def render_feed(site, posts):
    base = site["base_url"]
    items = []
    for p in posts[:30]:
        link = "%s/%s/%s/" % (base, BLOG, p["slug"])
        items.append("    <item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid><pubDate>%s</pubDate><category>%s</category><description>%s</description></item>" % (
            e(p["title"]), link, link, rfc822(p["updated"]), e(p["category"]), e(p["description"])))
    return """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{name} — {blog}</title>
    <link>{base}/{slug}/</link>
    <atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>{tagline}</description>
    <language>vi</language>
{items}
  </channel>
</rss>
""".format(name=e(site["site_name"]), blog=e(BLOG_TITLE), base=base, slug=BLOG, tagline=e(site["tagline"]), items="\n".join(items))


HOME_UPDATED_RE = re.compile(r'<time id="homeUpdated" datetime="(\d{4}-\d{2}-\d{2})"')
HOME_FAQ_RE = re.compile(r'<button class="accordion-button[^"]*"[^>]*>(.*?)</button>.*?<div class="accordion-body faq-body">(.*?)</div>', re.S)


def home_updated():
    """Ngày cập nhật ghi trên trang chủ (<time id="homeUpdated" datetime="...">)."""
    m = HOME_UPDATED_RE.search((ROOT / "index.html").read_text(encoding="utf-8"))
    return m.group(1) if m else dt.date.today().isoformat()


def home_jsonld(site, text):
    """Dữ liệu có cấu trúc của trang chủ, lấy câu hỏi thường gặp từ chính nội dung đang hiển thị."""
    base = site["base_url"]
    title = strip_tags(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
    desc = re.search(r'<meta name="description" content="([^"]*)"', text)
    def clean(fragment):
        return re.sub(r"\s+([.,;:])", r"\1", " ".join(strip_tags(fragment).split()))
    faqs = [(clean(q), clean(a)) for q, a in HOME_FAQ_RE.findall(text)]
    graph = [
        {"@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": site["site_name"],
         "alternateName": site["site_label"], "description": site["tagline"], "inLanguage": "vi-VN",
         "publisher": {"@id": base + "/#organization"}},
        publisher_node(site),
        {"@type": "WebPage", "@id": base + "/#webpage", "url": base + "/", "name": html.unescape(title),
         "description": html.unescape(desc.group(1)) if desc else site["tagline"], "inLanguage": "vi-VN",
         "dateModified": iso_dt(home_updated()), "isPartOf": {"@id": base + "/#website"},
         "about": {"@id": base + "/#project"},
         "primaryImageOfPage": {"@type": "ImageObject", "url": base + "/" + site["default_image"]}},
        {"@type": "Place", "@id": base + "/#project", "name": site.get("project_legal_name", site["site_name"]),
         "alternateName": site.get("project_alt_names", [site["site_name"]]),
         "description": site.get("project_summary", site["tagline"]),
         "address": {"@type": "PostalAddress", "addressLocality": "Phường Hoa Lư", "addressRegion": "Ninh Bình", "addressCountry": "VN"}},
    ]
    if faqs:
        graph.append({"@type": "FAQPage", "@id": base + "/#faq", "isPartOf": {"@id": base + "/#webpage"},
                      "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
    return jsonld(graph)


def inject_between(text, start, end, block, what):
    if start not in text or end not in text:
        warn("index.html chưa có cặp đánh dấu %s — bỏ qua %s" % (start, what))
        return text
    return text[: text.index(start)] + start + "\n" + block + end + text[text.index(end) + len(end):]


def inject_home(site, posts):
    """Cập nhật trang chủ: khối bài viết mới và dữ liệu có cấu trúc (giữa các dòng đánh dấu)."""
    path = ROOT / "index.html"
    text = path.read_text(encoding="utf-8")
    original = text
    text = re.sub(r'(href="css/styles\.css)(?:\?v=[0-9a-f]+)?"', r'\1?v=%s"' % asset_ver("css/styles.css"), text)
    text = re.sub(r'(src="js/main\.js)(?:\?v=[0-9a-f]+)?"', r'\1?v=%s"' % asset_ver("js/main.js"), text)
    text = inject_between(text, "<!-- BUILD:HOME-JSONLD:START -->", "<!-- BUILD:HOME-JSONLD:END -->",
                          home_jsonld(site, text) + "    ", "dữ liệu có cấu trúc của trang chủ")
    start, end = "<!-- BUILD:LATEST-POSTS:START -->", "<!-- BUILD:LATEST-POSTS:END -->"
    if start not in text or end not in text:
        warn("index.html chưa có cặp đánh dấu BUILD:LATEST-POSTS — bỏ qua phần bài viết mới trên trang chủ")
        text = version_images(text)
        if text != original:
            path.write_text(text, encoding="utf-8")
        return text
    cards = []
    for p in posts[: int(site.get("posts_on_home", 6))]:
        cards.append("""                <div class="col-lg-4 col-md-6" data-aos="fade-up">
                    <article class="news-card">
                        <a class="news-img" href="/{blog}/{slug}/" tabindex="-1" aria-hidden="true"><img src="/{img}" alt="" loading="lazy" decoding="async" width="640" height="336"></a>
                        <div class="news-body">
                            <span class="news-cat">{cat}</span>
                            <h3><a href="/{blog}/{slug}/">{title}</a></h3>
                            <p>{desc}</p>
                            <div class="news-meta"><span><i class="far fa-calendar-alt"></i> {date}</span><span><i class="far fa-clock"></i> {minutes} phút đọc</span></div>
                        </div>
                    </article>
                </div>""".format(blog=BLOG, slug=p["slug"], img=e(webp_variant(p["image"], "-640")), cat=e(p["category"]), title=e(p["title"]), desc=e(p["description"]),
                                 date=fmt_date(p["updated"]), minutes=p["minutes"]))
    block = start + "\n" + "\n".join(cards) + "\n                " + end
    new = version_images(text[: text.index(start)] + block + text[text.index(end) + len(end):])
    if new != original:
        path.write_text(new, encoding="utf-8")
    return new


# ---------------------------------------------------------------- checks
def check_doc(doc):
    name = doc["slug"]
    t = len(doc.get("seo_title") or doc["title"])
    d = len(doc["description"])
    if doc["kind"] == "post":
        if t > 70:
            warn("%s: tiêu đề dài %d ký tự (nên ≤ 70; có thể thêm 'seo_title' ngắn hơn)" % (name, t))
        if not 110 <= d <= 170:
            warn("%s: mô tả dài %d ký tự (nên 110–170)" % (name, d))
        if doc["words"] < 700:
            warn("%s: bài chỉ có %d từ — nên viết kỹ hơn" % (name, doc["words"]))
        if not doc.get("sources"):
            warn("%s: chưa có mục 'sources' (nguồn tham khảo)" % name)
    img = doc.get("image")
    if img and not (ROOT / img).exists():
        warn("%s: không tìm thấy ảnh %s" % (name, img))


def check_links(outputs):
    """Kiểm tra liên kết nội bộ trong các trang vừa sinh."""
    home_ids = set(re.findall(r'\bid="([^"]+)"', (ROOT / "index.html").read_text(encoding="utf-8")))
    for rel, text in outputs.items():
        for href in set(re.findall(r'(?:href|src)="(/[^"]*)"', text)):
            path, _, frag = href.partition("#")
            path = path.split("?")[0]
            target = ROOT / path.lstrip("/")
            if path.endswith("/"):
                target = target / "index.html"
            if not target.exists() and path.rstrip("/") + "/index.html" not in outputs and path.lstrip("/") not in outputs:
                warn("%s: liên kết nội bộ hỏng → %s" % (rel, href))
            elif path == "/" and frag and frag not in home_ids:
                warn("%s: trang chủ không có mục #%s" % (rel, frag))
        if rel == "index.html":
            for src in set(re.findall(r'(?:href|src)="((?:images|css|js)/[^"?#]+)', text)):
                if not (ROOT / src).exists():
                    warn("index.html: không tìm thấy tệp %s" % src)


# ---------------------------------------------------------------- main
def main():
    refresh_images()
    version_css()
    site = load_site()
    posts = [load_doc(p, "post") for p in sorted(POSTS_DIR.glob("*.html"))]
    pages = [load_doc(p, "page") for p in sorted(PAGES_DIR.glob("*.html"))]
    slugs = [d["slug"] for d in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit("LỖI: có bài viết trùng slug")
    for doc in posts + pages:
        doc.setdefault("image", site["default_image"])
        process_body(doc)
        check_doc(doc)
    posts.sort(key=lambda p: (p.get("order", 100), -dt.date.fromisoformat(p["updated"]).toordinal(), p["slug"]))

    outputs = {}
    for p in posts:
        outputs["%s/%s/index.html" % (BLOG, p["slug"])] = render_post(site, p, posts)
    outputs["%s/index.html" % BLOG] = render_blog_index(site, posts)
    for p in pages:
        outputs["%s/index.html" % p["slug"]] = render_page(site, p, posts)
    outputs["sitemap.xml"] = render_sitemap(site, posts, pages)
    outputs["feed.xml"] = render_feed(site, posts)

    # dọn bài cũ đã xoá khỏi content/
    blog_dir = ROOT / BLOG
    if blog_dir.exists():
        for d in blog_dir.iterdir():
            if d.is_dir() and d.name not in slugs:
                for f in d.iterdir():
                    f.unlink()
                d.rmdir()
                print("  đã xoá bài cũ: %s/%s/" % (BLOG, d.name))

    for rel in outputs:
        if rel.endswith(".html"):
            outputs[rel] = version_images(outputs[rel])
    for rel, text in outputs.items():
        target = ROOT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    home = inject_home(site, posts)
    page404 = ROOT / "404.html"
    if page404.exists():
        old = page404.read_text(encoding="utf-8")
        new = re.sub(r'(href="/css/article\.css)(?:\?v=[0-9a-f]+)?"', r'\1?v=%s"' % asset_ver("css/article.css"), old)
        new = version_images(new)
        if new != old:
            page404.write_text(new, encoding="utf-8")
    checked = {k: v for k, v in outputs.items() if k.endswith(".html")}
    if home:
        checked["index.html"] = home
    check_links(checked)

    total_words = sum(p["words"] for p in posts)
    print("Đã sinh %d bài viết (%d từ), %d trang tĩnh, sitemap.xml, feed.xml" % (len(posts), total_words, len(pages)))
    for p in posts:
        print("  /%s/%s/  — %d từ, %d phút đọc" % (BLOG, p["slug"], p["words"], p["minutes"]))
    if WARNINGS:
        print("\nCẢNH BÁO (%d):" % len(WARNINGS))
        for w in WARNINGS:
            print("  - " + w)
    else:
        print("Không có cảnh báo.")


if __name__ == "__main__":
    main()
