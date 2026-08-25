from flask import Flask,render_template,request,redirect,url_for,session,jsonify,flash,Response
import sqlite3,os,json,csv,io
from functools import wraps
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','change-this-secret-key')
DB=os.path.join(os.path.dirname(__file__),'shop.db'); ADMIN_USER=os.environ.get('ADMIN_USER','admin'); ADMIN_PASS=os.environ.get('ADMIN_PASS','123456')
STATUS=['Đơn mới','Đã xác nhận','Đang giao','Đã giao','Đã hủy']
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
 c=db(); c.execute('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT,price INTEGER NOT NULL,unit TEXT,icon TEXT,description TEXT,stock INTEGER DEFAULT 0,active INTEGER DEFAULT 1)'''); c.execute('''CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,customer TEXT,phone TEXT,address TEXT,note TEXT,items TEXT,total INTEGER,status TEXT DEFAULT 'Đơn mới',created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
 cols={r['name'] for r in c.execute('PRAGMA table_info(products)').fetchall()}
 if 'image_url' not in cols: c.execute("ALTER TABLE products ADD COLUMN image_url TEXT DEFAULT ''")
 if c.execute('SELECT COUNT(*) n FROM products').fetchone()['n']==0:
  seed=[('NPK 10-60-10+TE','Phân bón',220000,'kg','🌾','Kích thích ra hoa, đậu trái.',100,''),('Hữu Cơ Như Ý','Phân bón',180000,'kg','🌱','Cải tạo đất, bổ sung hữu cơ.',100,''),('Siêu Canxi Bo','Sinh học',150000,'chai','🧪','Hỗ trợ hoa, trái non.',80,''),('Trừ Nấm Khuẩn','BVTV',120000,'chai','🛡️','Hỗ trợ quản lý nấm bệnh.',80,''),('Diệt Sâu Sinh Học','Sinh học',110000,'chai','🐛','Hỗ trợ quản lý sâu hại.',80,''),('Kali Humate','Phân bón',160000,'kg','🍃','Hỗ trợ đất và chất lượng nông sản.',100,'')]
  c.executemany('INSERT INTO products(name,category,price,unit,icon,description,stock,image_url) VALUES(?,?,?,?,?,?,?,?)',seed)
 c.commit(); c.close()
def admin_required(f):
 @wraps(f)
 def w(*a,**k): return f(*a,**k) if session.get('admin') else redirect(url_for('login',next=request.path))
 return w
@app.template_filter('money')
def money(v):
 try:return f'{int(v):,}'.replace(',','.')+'đ'
 except:return '0đ'
@app.context_processor
def common(): return {'shop_phone':os.environ.get('SHOP_PHONE','0900000000'),'shop_zalo':os.environ.get('SHOP_ZALO','0900000000')}
@app.get('/')
def home():
 c=db(); products=c.execute('SELECT * FROM products WHERE active=1 ORDER BY id DESC').fetchall(); cats=[r['category'] for r in c.execute("SELECT DISTINCT category FROM products WHERE active=1 AND category!='' ORDER BY category").fetchall()]; c.close(); return render_template('home.html',products=products,categories=cats)
@app.get('/products')
def products_page():
 q=request.args.get('q','').strip(); cat=request.args.get('category','').strip(); c=db(); sql='SELECT * FROM products WHERE active=1'; args=[]
 if q: sql+=' AND (name LIKE ? OR description LIKE ?)'; args += [f'%{q}%',f'%{q}%']
 if cat: sql+=' AND category=?'; args.append(cat)
 products=c.execute(sql+' ORDER BY id DESC',args).fetchall(); cats=[r['category'] for r in c.execute("SELECT DISTINCT category FROM products WHERE active=1 AND category!='' ORDER BY category").fetchall()]; c.close(); return render_template('products.html',products=products,categories=cats,q=q,cat=cat)
@app.get('/contact')
def contact(): return render_template('contact.html')
@app.post('/api/order')
def order():
 data=request.get_json(silent=True) or request.form; items=data.get('items',[])
 if isinstance(items,str):
  try:items=json.loads(items)
  except:items=[]
 customer=str(data.get('customer','')).strip(); phone=str(data.get('phone','')).strip()
 if not customer or not phone or not items:return jsonify(ok=False,error='Vui lòng nhập họ tên, số điện thoại và chọn sản phẩm.'),400
 c=db(); total=0; norm=[]
 try:
  for it in items:
   p=c.execute('SELECT * FROM products WHERE id=? AND active=1',(int(it.get('id',0)),)).fetchone(); qty=max(1,int(it.get('qty',1))) if p else 0
   if not p:continue
   if qty>p['stock']:return jsonify(ok=False,error=f"{p['name']} chỉ còn {p['stock']} {p['unit'] or ''}."),400
   total+=p['price']*qty; norm.append({'id':p['id'],'name':p['name'],'qty':qty,'price':p['price']})
  if not norm:return jsonify(ok=False,error='Giỏ hàng không hợp lệ.'),400
  cur=c.execute('INSERT INTO orders(customer,phone,address,note,items,total,status) VALUES(?,?,?,?,?,?,?)',(customer,phone,data.get('address',''),data.get('note',''),json.dumps(norm,ensure_ascii=False),total,'Đơn mới'))
  for x in norm:c.execute('UPDATE products SET stock=stock-? WHERE id=?',(x['qty'],x['id']))
  c.commit(); return jsonify(ok=True,order_id=cur.lastrowid,total=total)
 finally:c.close()
@app.get('/order-success/<int:oid>')
def success(oid):
 c=db(); o=c.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone(); c.close(); return (render_template('success.html',order=o),200) if o else ('Không tìm thấy đơn hàng',404)
@app.route('/admin/login',methods=['GET','POST'])
def login():
 if session.get('admin'):return redirect(url_for('admin'))
 err=None
 if request.method=='POST':
  if request.form.get('username')==ADMIN_USER and request.form.get('password')==ADMIN_PASS:session['admin']=True;return redirect(request.args.get('next') or url_for('admin'))
  err='Sai tài khoản hoặc mật khẩu.'
 return render_template('login.html',error=err)
@app.get('/admin/logout')
def logout():session.clear();return redirect(url_for('login'))
@app.get('/admin')
@admin_required
def admin():
 c=db(); products=c.execute('SELECT * FROM products ORDER BY active DESC,id DESC').fetchall(); orders=c.execute('SELECT * FROM orders ORDER BY id DESC').fetchall(); stats={'products':c.execute('SELECT COUNT(*) n FROM products WHERE active=1').fetchone()['n'],'orders':c.execute('SELECT COUNT(*) n FROM orders').fetchone()['n'],'new':c.execute("SELECT COUNT(*) n FROM orders WHERE status='Đơn mới'").fetchone()['n'],'revenue':c.execute("SELECT COALESCE(SUM(total),0) n FROM orders WHERE status!='Đã hủy'").fetchone()['n']}; low=c.execute('SELECT * FROM products WHERE active=1 AND stock<=10 ORDER BY stock').fetchall(); c.close(); return render_template('admin.html',products=products,orders=orders,stats=stats,low_stock=low,statuses=STATUS)
@app.post('/admin/product')
@admin_required
def add_product():
 f=request.form;c=db();c.execute('INSERT INTO products(name,category,price,unit,icon,description,stock,image_url,active) VALUES(?,?,?,?,?,?,?,?,1)',(f.get('name',''),f.get('category',''),int(f.get('price',0)),f.get('unit',''),f.get('icon','🌱'),f.get('description',''),int(f.get('stock',0)),f.get('image_url','')));c.commit();c.close();flash('Đã thêm sản phẩm.');return redirect(url_for('admin')+'#products')
@app.post('/admin/product/<int:pid>/edit')
@admin_required
def edit_product(pid):
 f=request.form;c=db();c.execute('UPDATE products SET name=?,category=?,price=?,unit=?,icon=?,description=?,stock=?,image_url=?,active=? WHERE id=?',(f.get('name',''),f.get('category',''),int(f.get('price',0)),f.get('unit',''),f.get('icon','🌱'),f.get('description',''),int(f.get('stock',0)),f.get('image_url',''),1 if f.get('active')=='1' else 0,pid));c.commit();c.close();flash('Đã cập nhật sản phẩm.');return redirect(url_for('admin')+'#products')
@app.post('/admin/order/<int:oid>/status')
@admin_required
def status(oid):
 s=request.form.get('status','Đơn mới');s=s if s in STATUS else 'Đơn mới';c=db();c.execute('UPDATE orders SET status=? WHERE id=?',(s,oid));c.commit();c.close();return redirect(url_for('admin')+'#orders')
@app.get('/admin/order/<int:oid>')
@admin_required
def order_detail(oid):
 c=db();o=c.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone();c.close();return (render_template('order_detail.html',order=o,items=json.loads(o['items'] or '[]'),statuses=STATUS),200) if o else ('Không tìm thấy đơn',404)
@app.get('/admin/export')
@admin_required
def export_orders():
 c=db();rows=c.execute('SELECT * FROM orders ORDER BY id DESC').fetchall();c.close();out=io.StringIO();w=csv.writer(out);w.writerow(['Ma don','Khach hang','So dien thoai','Dia chi','Tong tien','Trang thai','Thoi gian']);[w.writerow([o['id'],o['customer'],o['phone'],o['address'],o['total'],o['status'],o['created_at']]) for o in rows];return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=don-hang.csv'})
init_db()
if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))
