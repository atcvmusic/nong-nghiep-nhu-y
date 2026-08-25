# Nông Nghiệp Như Ý – Online Shop V2

Bản cập nhật: responsive, tìm kiếm/lọc sản phẩm, giỏ hàng, đặt hàng, Admin dashboard, CRUD sản phẩm, tồn kho, trạng thái đơn, chi tiết đơn, CSV, doanh thu.

Render Build: `pip install -r requirements.txt`
Render Start: `gunicorn app:app`

Environment variables nên đặt: SECRET_KEY, ADMIN_USER, ADMIN_PASS, SHOP_PHONE, SHOP_ZALO.

SQLite phù hợp demo/nhỏ; bán hàng thật nên dùng PostgreSQL hoặc persistent disk.
