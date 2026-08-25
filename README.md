# Nông Nghiệp Như Ý - Online Shop
Bản Flask + SQLite có website bán hàng, giỏ hàng, đặt hàng và Admin.

## Chạy thử
1. Python 3.10+
2. `pip install -r requirements.txt`
3. `python app.py`
4. Mở `http://localhost:5000`
5. Admin: `http://localhost:5000/admin`
   - Tài khoản: `admin`
   - Mật khẩu: `123456`

Trước khi đưa lên Internet, hãy đổi ADMIN_USER, ADMIN_PASS và SECRET_KEY bằng biến môi trường.
Có thể triển khai lên dịch vụ hosting hỗ trợ Python/Flask (ví dụ Render, Railway, VPS). SQLite phù hợp demo/nhỏ; khi lượng đơn tăng nên chuyển sang PostgreSQL.
