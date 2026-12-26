// Script dùng chung cho trang bài viết, trang tin tức và trang tĩnh
(function () {
    // Không cho Google lập chỉ mục khi chạy trên tên miền phụ (workers.dev, pages.dev)
    var host = window.location.hostname;
    if (host !== 'ecoparkninhbinh.org' && host !== 'www.ecoparkninhbinh.org') {
        var robots = document.querySelector('meta[name="robots"]');
        if (robots) robots.setAttribute('content', 'noindex, nofollow');
    }

    // Menu trên điện thoại
    var toggle = document.getElementById('navToggle');
    var nav = document.getElementById('siteNav');
    if (toggle && nav) {
        toggle.addEventListener('click', function () {
            var open = nav.classList.toggle('is-open');
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            toggle.setAttribute('aria-label', open ? 'Đóng menu' : 'Mở menu');
        });
        document.addEventListener('keydown', function (ev) {
            if (ev.key === 'Escape' && nav.classList.contains('is-open')) {
                nav.classList.remove('is-open');
                toggle.setAttribute('aria-expanded', 'false');
                toggle.focus();
            }
        });
    }

    // Tô sáng mục đang đọc trong mục lục bên phải
    var links = document.querySelectorAll('.toc-side a');
    if (links.length && 'IntersectionObserver' in window) {
        var byId = {};
        links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
        var current = null;
        var obs = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                if (current) current.classList.remove('is-current');
                current = byId[entry.target.id];
                if (current) current.classList.add('is-current');
            });
        }, { rootMargin: '-90px 0px -65% 0px' });
        Object.keys(byId).forEach(function (id) {
            var el = document.getElementById(id);
            if (el) obs.observe(el);
        });
    }
})();
