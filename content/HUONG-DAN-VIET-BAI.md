# Hướng dẫn viết và đăng bài trên ecoparkninhbinh.org

Mỗi bài viết là một tệp trong `content/posts/<slug>.html`. Sau khi thêm hoặc sửa bài, chạy:

```bash
python3 tools/make_covers.py   # tạo ảnh bìa images/covers/<slug>.jpg cho bài chưa có (cần Pillow)
python3 tools/build.py         # sinh lại trang, sitemap, feed và in cảnh báo
```

Lệnh này sinh lại `tin-tuc/`, `sitemap.xml`, `feed.xml` và khối "bài viết mới" trên trang chủ, đồng thời in cảnh báo nếu bài thiếu thông tin hoặc có liên kết hỏng. Không sửa tay các tệp trong `tin-tuc/` vì sẽ bị ghi đè.

## 1. Cấu trúc tệp bài viết

Tên tệp là slug (đường dẫn) của bài: chữ thường, không dấu, nối bằng gạch ngang, ví dụ `phap-ly-ecopark-ninh-binh.html` → `https://ecoparkninhbinh.org/tin-tuc/phap-ly-ecopark-ninh-binh/`.

Tệp mở đầu bằng khối meta dạng JSON, sau đó là nội dung HTML (không có `<html>`, `<head>`, `<h1>`):

```html
<!--meta
{
  "title": "Tiêu đề hiển thị (H1), nên dưới 70 ký tự",
  "seo_title": "Tuỳ chọn: tiêu đề ngắn hơn cho thẻ <title> nếu title dài",
  "short_title": "Tuỳ chọn: tên ngắn dùng ở đường dẫn (breadcrumb) và chân trang",
  "description": "Mô tả 110–170 ký tự, trả lời thẳng câu hỏi chính của bài.",
  "date": "2026-12-26",
  "updated": "2026-12-26",
  "category": "Thị trường",
  "image": "images/covers/<slug>.jpg",
  "image_alt": "Mô tả ảnh bìa",
  "image_caption": "Chú thích ảnh (ảnh phối cảnh phải ghi là hình minh họa)",
  "keywords": ["từ khoá 1", "từ khoá 2"],
  "order": 10,
  "featured": false,
  "summary": ["Ý chính 1 (được dùng HTML như <strong>)", "Ý chính 2", "Ý chính 3"],
  "faq": [{"q": "Câu hỏi?", "a": "<p>Câu trả lời.</p>"}],
  "sources": [{"title": "Tên nguồn — tên bài (ngày đăng)", "url": "https://..."}],
  "related": ["slug-bai-khac"]
}
-->
<p>Đoạn mở bài...</p>
<h2>Mục lớn</h2>
```

- Bắt buộc: `title`, `description`, `date`, `category`. Nên có: `summary` (3–5 ý), `faq` (3–6 câu), `sources`.
- `order`: số nhỏ đứng trước trong danh sách; mặc định 100 (xếp theo ngày cập nhật).
- Chuyên mục đang dùng: `Tổng quan dự án`, `Giá & chính sách`, `Pháp lý`, `Vị trí & hạ tầng`, `Thị trường`, `Kinh nghiệm mua nhà`.
- Chỉ dùng `<h2>` và `<h3>` cho tiêu đề mục; mục lục tự sinh từ các `<h2>`.
- Liên kết nội bộ viết dạng tuyệt đối từ gốc: `/tin-tuc/<slug>/`, `/#contact`, `/#pricing`. Ảnh: `/images/ten-anh.jpg` và luôn có `alt`.

## 2. Các khối trình bày có sẵn

```html
<!-- Số liệu nổi bật -->
<ul class="keyfacts">
  <li><span class="kf-value">163 ha</span><span class="kf-label">Quy mô theo quyết định chủ trương</span></li>
</ul>

<!-- Hộp ghi chú: tip (xanh), info (lam), warn (cam) -->
<div class="callout warn"><p class="callout-title">Cần lưu ý</p><p>Nội dung.</p></div>

<!-- Các bước -->
<ol class="steps"><li><strong>Tên bước</strong>Mô tả bước.</li></ol>

<!-- Danh sách kiểm tra -->
<ul class="checklist"><li>Việc cần kiểm tra</li></ul>

<!-- Hai cột ưu / nhược -->
<div class="compare">
  <div class="pro"><h4>Điểm mạnh</h4><ul><li>...</li></ul></div>
  <div class="con"><h4>Điểm cần cân nhắc</h4><ul><li>...</li></ul></div>
</div>

<!-- Biểu đồ thanh ngang: width là % so với giá trị lớn nhất; thêm class "alt" để đổi màu -->
<div class="bars">
  <p class="bars-title">Tiêu đề biểu đồ</p>
  <div class="bar-row"><span>Nhãn</span><div class="bar-track"><div class="bar-fill" style="width:80%">80</div></div></div>
  <p class="bars-note">Nguồn: ...</p>
</div>

<!-- Bảng: cột số thêm class="num"; có thể thêm <caption> ghi nguồn -->
<table><thead><tr><th>Cột</th><th class="num">Số</th></tr></thead><tbody><tr><td>...</td><td class="num">...</td></tr></tbody></table>

<blockquote><p>Trích dẫn.</p></blockquote>
```

## 3. Quy tắc nội dung (bắt buộc)

1. **Đúng sự thật, có nguồn.** Mọi con số về quy mô, pháp lý, giá, tiến độ, hạ tầng phải có nguồn trong `sources` (văn bản cơ quan nhà nước, chủ đầu tư, báo chí chính thống). Không bịa số liệu, không bịa đánh giá hay lời khách hàng.
2. **Phân biệt rõ ba loại thông tin:** đã công bố chính thức / mới là kế hoạch, dự kiến / thông tin thị trường chưa kiểm chứng. Số liệu chỉ thấy trên trang môi giới phải ghi rõ là "thông tin tham khảo trên thị trường, chưa được chủ đầu tư công bố".
3. **Giá bán:** khi chủ đầu tư chưa công bố bảng giá chính thức thì nói thẳng là chưa có; không ghi giá ước đoán như giá thật.
4. **Không cam kết lợi nhuận, không hối thúc.** Không dùng "chắc chắn tăng giá", "cơ hội cuối cùng", "cam kết sinh lời". Bài phân tích nêu cả ưu điểm lẫn rủi ro.
5. **Không kêu gọi đặt cọc, giữ chỗ có thu tiền** khi dự án chưa có văn bản đủ điều kiện bán của cơ quan quản lý nhà ở cấp tỉnh. Lời kêu gọi hành động chỉ là: đăng ký nhận thông tin, nhận bảng giá khi có, hẹn lịch xem thực tế, hỏi tư vấn.
6. **Ngày tháng cụ thể.** Viết "tháng 12/2026", không viết "gần đây", "mới đây". Cập nhật trường `updated` mỗi lần sửa nội dung.
7. **Tên địa danh sau sáp nhập:** dùng tên đơn vị hành chính hiện hành, lần đầu nhắc có thể chú thích tên cũ trong ngoặc.
8. **Văn phong:** tiếng Việt tự nhiên, câu ngắn, xưng "chúng tôi" – "bạn"; trả lời thẳng câu hỏi ở đoạn đầu mỗi mục; hạn chế tính từ quảng cáo ("đẳng cấp", "siêu phẩm", "vàng"). Dùng "liền kề" (không viết "liên kề").
9. **Độ dài:** bài chuyên sâu 1.200–2.500 từ; đủ ý quan trọng hơn dài.
10. **Liên kết nội bộ:** mỗi bài dẫn tới 2–4 bài liên quan và tới `/#contact` hoặc `/#pricing` ở chỗ phù hợp.
