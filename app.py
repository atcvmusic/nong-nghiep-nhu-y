
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3, os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB = os.path.join(os.path.dirname(__file__), "shop.db")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "123456")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = db()
    c.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT,
        price INTEGER NOT NULL, unit TEXT, icon TEXT, description TEXT,
        stock INTEGER DEFAULT 0, active INTEGER DEFAULT 1)""")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, phone TEXT,
        address TEXT, note TEXT, items TEXT, total INTEGER,
        status TEXT DEFAULT 'Đơn mới', created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    if c.execute("SELECT COUNT(*) n FROM products").fetchone()["n"] == 0:
        seed = [
            ("NPK 10-60-10+TE","Phân bón",220000,"kg","🌾","Kích thích ra hoa, đậu trái.",100),
            ("Hữu Cơ Như Ý","Phân bón",180000,"kg","🌱","Cải tạo đất, giàu hữu cơ.",100),
            ("Siêu Canxi Bo","Sinh học",150000,"chai","🧪","Hỗ trợ hoa, trái non.",80),
            ("Trừ Nấm Khuẩn","BVTV",120000,"chai","🛡️","Giải pháp quản lý nấm bệnh.",80),
            ("Diệt Sâu Sinh Học","Sinh học",110000,"chai","🐛","Hỗ trợ quản lý sâu hại.",80),
            ("Kali Humate","Phân bón",160000,"kg","🍃","Hỗ trợ đất và chất lượng nông sản.",100),
        ]
        c.executemany("INSERT INTO products(name,category,price,unit,icon,description,stock) VALUES(?,?,?,?,?,?,?)", seed)
    c.commit(); c.close()

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"): return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    c=db(); products=c.execute("SELECT * FROM products WHERE active=1 ORDER BY id DESC").fetchall(); c.close()
    return render_template("home.html", products=products)

@app.post("/api/order")
def order():
    data=request.get_json()
    items=data.get("items", [])
    if not data.get("customer") or not data.get("phone") or not items:
        return jsonify(ok=False, error="Thiếu thông tin đơn hàng"),400
    total=0; normalized=[]
    c=db()
    for it in items:
        p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(it["id"],)).fetchone()
        if not p: continue
        qty=max(1,int(it.get("qty",1)))
        if qty > p["stock"]: return jsonify(ok=False,error=f"Sản phẩm {p['name']} không đủ tồn kho"),400
        total += p["price"]*qty
        normalized.append({"id":p["id"],"name":p["name"],"qty":qty,"price":p["price"]})
    if not normalized: return jsonify(ok=False,error="Giỏ hàng không hợp lệ"),400
    import json
    cur=c.execute("INSERT INTO orders(customer,phone,address,note,items,total) VALUES(?,?,?,?,?,?)",
                  (data["customer"],data["phone"],data.get("address",""),data.get("note",""),json.dumps(normalized,ensure_ascii=False),total))
    for it in normalized: c.execute("UPDATE products SET stock=stock-? WHERE id=?",(it["qty"],it["id"]))
    c.commit(); oid=cur.lastrowid; c.close()
    return jsonify(ok=True,order_id=oid,total=total)

@app.route("/admin/login", methods=["GET","POST"])
def login():
    error=None
    if request.method=="POST":
        if request.form.get("username")==ADMIN_USER and request.form.get("password")==ADMIN_PASS:
            session["admin"]=True; return redirect(url_for("admin"))
        error="Sai tài khoản hoặc mật khẩu"
    return render_template("login.html",error=error)

@app.get("/admin/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.get("/admin")
@admin_required
def admin():
    c=db()
    products=c.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    orders=c.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    stats={
        "products":c.execute("SELECT COUNT(*) n FROM products").fetchone()["n"],
        "orders":c.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"],
        "new":c.execute("SELECT COUNT(*) n FROM orders WHERE status='Đơn mới'").fetchone()["n"],
        "revenue":c.execute("SELECT COALESCE(SUM(total),0) n FROM orders WHERE status!='Đã hủy'").fetchone()["n"]
    }
    c.close()
    return render_template("admin.html",products=products,orders=orders,stats=stats)

@app.post("/admin/product")
@admin_required
def add_product():
    f=request.form
    c=db(); c.execute("""INSERT INTO products(name,category,price,unit,icon,description,stock)
        VALUES(?,?,?,?,?,?,?)""",(f["name"],f["category"],int(f["price"]),f["unit"],f.get("icon","🌱"),f.get("description",""),int(f.get("stock",0))))
    c.commit(); c.close(); return redirect(url_for("admin"))

@app.post("/admin/product/<int:pid>/delete")
@admin_required
def delete_product(pid):
    c=db(); c.execute("UPDATE products SET active=0 WHERE id=?",(pid,)); c.commit(); c.close(); return redirect(url_for("admin"))

@app.post("/admin/order/<int:oid>/status")
@admin_required
def status(oid):
    s=request.form["status"]; c=db(); c.execute("UPDATE orders SET status=? WHERE id=?",(s,oid)); c.commit(); c.close(); return redirect(url_for("admin"))

init_db()
if __name__=="__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)), debug=False)
