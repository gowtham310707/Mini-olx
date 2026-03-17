import sqlite3, os, hashlib, functools
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, jsonify, session, g)
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'mini-olx-secret-key-2024'
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mini_olx.db')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db: db.close()

def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rv = cur.fetchall()
    return (rv[0] if rv else None) if one else rv

def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid

def hash_password(pw): return hashlib.sha256(pw.encode()).hexdigest()
def check_password(pw, h): return hash_password(pw) == h

def current_user():
    uid = session.get('user_id')
    if uid: return query("SELECT * FROM users WHERE id=?", [uid], one=True)
    return None

def login_required(f):
    @functools.wraps(f)
    def deco(*a, **kw):
        if not session.get('user_id'):
            flash('Please login first.', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*a, **kw)
    return deco

def admin_required(f):
    @functools.wraps(f)
    def deco(*a, **kw):
        u = current_user()
        if not u or not u['is_admin']:
            flash('Admin access required.', 'error')
            return redirect(url_for('home'))
        return f(*a, **kw)
    return deco

@app.context_processor
def inject_user():
    return dict(current_user=current_user())

def allowed_file(fn):
    return '.' in fn and fn.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, phone TEXT,
        password TEXT NOT NULL, is_admin INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1, created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL, icon TEXT DEFAULT '?'
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, description TEXT NOT NULL, price REAL NOT NULL,
        location TEXT, condition TEXT DEFAULT 'used', image TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1, created_at TEXT DEFAULT (datetime('now')),
        user_id INTEGER NOT NULL, category_id INTEGER,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(category_id) REFERENCES categories(id)
    );
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL, created_at TEXT DEFAULT (datetime('now')),
        sender_id INTEGER NOT NULL, receiver_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL, is_read INTEGER DEFAULT 0,
        FOREIGN KEY(sender_id) REFERENCES users(id),
        FOREIGN KEY(receiver_id) REFERENCES users(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    ''')
    if not db.execute("SELECT id FROM users WHERE email='admin@miniolx.com'").fetchone():
        db.execute("INSERT INTO users(name,email,password,is_admin) VALUES(?,?,?,1)",
                   ('Admin', 'admin@miniolx.com', hash_password('admin123')))
    cats = [('Electronics','📱'),('Vehicles','🚗'),('Furniture','🛋'),
            ('Clothing','👕'),('Books','📚'),('Sports','⚽'),
            ('Home & Garden','🏡'),('Jobs','💼'),('Other','📦')]
    for name, icon in cats:
        if not db.execute("SELECT id FROM categories WHERE name=?", (name,)).fetchone():
            db.execute("INSERT INTO categories(name,icon) VALUES(?,?)", (name, icon))
    db.commit(); db.close()

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name  = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        phone = request.form.get('phone','').strip()
        pw    = request.form['password']
        if query("SELECT id FROM users WHERE email=?", [email], one=True):
            flash('Email already registered!', 'error')
            return redirect(url_for('register'))
        uid = execute("INSERT INTO users(name,email,phone,password) VALUES(?,?,?,?)",
                      (name, email, phone, hash_password(pw)))
        session['user_id'] = uid
        flash(f'Welcome, {name}!', 'success')
        return redirect(url_for('home'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        pw    = request.form['password']
        u = query("SELECT * FROM users WHERE email=?", [email], one=True)
        if u and check_password(pw, u['password']):
            session['user_id'] = u['id']
            flash(f"Welcome back, {u['name']}!", 'success')
            return redirect(request.args.get('next') or url_for('home'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'success')
    return redirect(url_for('home'))

@app.route('/')
def home():
    q = request.args.get('q','').strip()
    cat = request.args.get('cat','')
    location = request.args.get('location','').strip()
    min_p = request.args.get('min_price','')
    max_p = request.args.get('max_price','')
    cond = request.args.get('condition','')
    sql = "SELECT p.*, u.name as seller_name, c.name as cat_name, c.icon as cat_icon FROM products p LEFT JOIN users u ON p.user_id=u.id LEFT JOIN categories c ON p.category_id=c.id WHERE p.is_active=1"
    args = []
    if q:        sql += " AND (p.title LIKE ? OR p.description LIKE ?)"; args += [f'%{q}%', f'%{q}%']
    if cat:      sql += " AND p.category_id=?"; args.append(cat)
    if location: sql += " AND p.location LIKE ?"; args.append(f'%{location}%')
    if min_p:    sql += " AND p.price >= ?"; args.append(float(min_p))
    if max_p:    sql += " AND p.price <= ?"; args.append(float(max_p))
    if cond:     sql += " AND p.condition=?"; args.append(cond)
    sql += " ORDER BY p.created_at DESC"
    products = query(sql, args)
    categories = query("SELECT * FROM categories")
    return render_template('home.html', products=products, categories=categories,
                           q=q, cat=cat, location=location, min_price=min_p, max_price=max_p, condition=cond)

@app.route('/product/<int:pid>')
def product_detail(pid):
    p = query("SELECT p.*, u.name as seller_name, u.phone as seller_phone, u.id as seller_id, c.name as cat_name, c.icon as cat_icon FROM products p LEFT JOIN users u ON p.user_id=u.id LEFT JOIN categories c ON p.category_id=c.id WHERE p.id=?", [pid], one=True)
    if not p: flash('Product not found.', 'error'); return redirect(url_for('home'))
    related = query("SELECT p.*, c.name as cat_name FROM products p LEFT JOIN categories c ON p.category_id=c.id WHERE p.category_id=? AND p.id!=? AND p.is_active=1 LIMIT 4", [p['category_id'], pid])
    return render_template('product_detail.html', product=p, related=related)

@app.route('/post', methods=['GET','POST'])
@login_required
def post_product():
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        price = float(request.form.get('price', 0))
        location = request.form.get('location','').strip()
        condition = request.form.get('condition','used')
        category_id = request.form.get('category_id') or None
        image_fn = ''
        f = request.files.get('image')
        if f and f.filename and allowed_file(f.filename):
            fn = secure_filename(f.filename)
            fn = f"{int(datetime.utcnow().timestamp())}_{fn}"
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], fn))
            image_fn = fn
        pid = execute("INSERT INTO products(title,description,price,location,condition,image,user_id,category_id) VALUES(?,?,?,?,?,?,?,?)",
                      (title, description, price, location, condition, image_fn, session['user_id'], category_id))
        flash('Ad posted successfully!', 'success')
        return redirect(url_for('product_detail', pid=pid))
    categories = query("SELECT * FROM categories")
    return render_template('post_product.html', categories=categories)

@app.route('/my-ads')
@login_required
def my_ads():
    products = query("SELECT p.*, c.name as cat_name FROM products p LEFT JOIN categories c ON p.category_id=c.id WHERE p.user_id=? ORDER BY p.created_at DESC", [session['user_id']])
    return render_template('my_ads.html', products=products)

@app.route('/product/<int:pid>/delete', methods=['POST'])
@login_required
def delete_product(pid):
    p = query("SELECT * FROM products WHERE id=?", [pid], one=True)
    u = current_user()
    if not p or (p['user_id'] != session['user_id'] and not u['is_admin']):
        flash('Unauthorized.', 'error'); return redirect(url_for('home'))
    execute("UPDATE products SET is_active=0 WHERE id=?", [pid])
    flash('Ad removed.', 'success')
    return redirect(url_for('my_ads'))

@app.route('/chat/<int:product_id>/<int:seller_id>')
@login_required
def chat(product_id, seller_id):
    uid = session['user_id']
    if uid == seller_id:
        flash("You can't chat with yourself.", 'error')
        return redirect(url_for('product_detail', pid=product_id))
    product = query("SELECT * FROM products WHERE id=?", [product_id], one=True)
    seller  = query("SELECT * FROM users WHERE id=?", [seller_id], one=True)
    if not product or not seller:
        flash('Not found.', 'error'); return redirect(url_for('home'))
    messages = query("SELECT m.*, u.name as sender_name FROM messages m JOIN users u ON m.sender_id=u.id WHERE m.product_id=? AND ((m.sender_id=? AND m.receiver_id=?) OR (m.sender_id=? AND m.receiver_id=?)) ORDER BY m.created_at",
                     [product_id, uid, seller_id, seller_id, uid])
    execute("UPDATE messages SET is_read=1 WHERE receiver_id=? AND product_id=? AND is_read=0", [uid, product_id])
    return render_template('chat.html', product=product, seller=seller, messages=messages)

@app.route('/chat/send', methods=['POST'])
@login_required
def send_message():
    data = request.get_json()
    uid  = session['user_id']
    mid  = execute("INSERT INTO messages(content,sender_id,receiver_id,product_id) VALUES(?,?,?,?)",
                   (data['content'], uid, data['receiver_id'], data['product_id']))
    msg  = query("SELECT m.*, u.name as sender_name FROM messages m JOIN users u ON m.sender_id=u.id WHERE m.id=?", [mid], one=True)
    return jsonify({'status':'ok','id':msg['id'],'content':msg['content'],
                    'sender':msg['sender_name'],'time':msg['created_at'][11:16]})

@app.route('/chat/messages/<int:product_id>/<int:other_id>')
@login_required
def get_messages(product_id, other_id):
    uid = session['user_id']
    after_id = int(request.args.get('after', 0))
    msgs = query("SELECT m.*, u.name as sender_name FROM messages m JOIN users u ON m.sender_id=u.id WHERE m.product_id=? AND m.id>? AND ((m.sender_id=? AND m.receiver_id=?) OR (m.sender_id=? AND m.receiver_id=?)) ORDER BY m.created_at",
                 [product_id, after_id, uid, other_id, other_id, uid])
    execute("UPDATE messages SET is_read=1 WHERE receiver_id=? AND product_id=? AND is_read=0", [uid, product_id])
    return jsonify([{'id':m['id'],'content':m['content'],'sender_id':m['sender_id'],
                     'sender':m['sender_name'],'time':m['created_at'][11:16]} for m in msgs])

@app.route('/inbox')
@login_required
def inbox():
    uid = session['user_id']
    pairs = query("SELECT DISTINCT product_id, CASE WHEN sender_id=? THEN receiver_id ELSE sender_id END as other_id FROM messages WHERE sender_id=? OR receiver_id=?", [uid, uid, uid])
    chats = []
    seen = set()
    for row in pairs:
        key = (row['product_id'], row['other_id'])
        if key in seen: continue
        seen.add(key)
        product = query("SELECT * FROM products WHERE id=?", [row['product_id']], one=True)
        other   = query("SELECT * FROM users WHERE id=?", [row['other_id']], one=True)
        last    = query("SELECT m.*, u.name as sender_name FROM messages m JOIN users u ON m.sender_id=u.id WHERE m.product_id=? AND ((m.sender_id=? AND m.receiver_id=?) OR (m.sender_id=? AND m.receiver_id=?)) ORDER BY m.created_at DESC LIMIT 1",
                        [row['product_id'], uid, row['other_id'], row['other_id'], uid], one=True)
        unread  = query("SELECT COUNT(*) as n FROM messages WHERE receiver_id=? AND product_id=? AND is_read=0", [uid, row['product_id']], one=True)['n']
        if product and other and last:
            chats.append({'product':product,'other':other,'last':last,'unread':unread})
    chats.sort(key=lambda x: x['last']['created_at'], reverse=True)
    return render_template('inbox.html', chats=chats)

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    stats = {
        'total_users':     query("SELECT COUNT(*) as n FROM users", one=True)['n'],
        'total_products':  query("SELECT COUNT(*) as n FROM products", one=True)['n'],
        'active_products': query("SELECT COUNT(*) as n FROM products WHERE is_active=1", one=True)['n'],
        'total_messages':  query("SELECT COUNT(*) as n FROM messages", one=True)['n'],
    }
    recent_products = query("SELECT p.*, u.name as seller_name FROM products p JOIN users u ON p.user_id=u.id ORDER BY p.created_at DESC LIMIT 10")
    recent_users    = query("SELECT * FROM users ORDER BY created_at DESC LIMIT 10")
    return render_template('admin/dashboard.html', **stats, recent_products=recent_products, recent_users=recent_users)

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    users = query("SELECT * FROM users ORDER BY created_at DESC")
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/<int:uid>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_toggle_user(uid):
    u = query("SELECT * FROM users WHERE id=?", [uid], one=True)
    new_val = 0 if u['is_active'] else 1
    execute("UPDATE users SET is_active=? WHERE id=?", [new_val, uid])
    return jsonify({'status':'ok','active': bool(new_val)})

@app.route('/admin/products')
@login_required
@admin_required
def admin_products():
    products = query("SELECT p.*, u.name as seller_name, c.name as cat_name FROM products p JOIN users u ON p.user_id=u.id LEFT JOIN categories c ON p.category_id=c.id ORDER BY p.created_at DESC")
    return render_template('admin/products.html', products=products)

@app.route('/admin/products/<int:pid>/toggle', methods=['POST'])
@login_required
@admin_required
def admin_toggle_product(pid):
    p = query("SELECT * FROM products WHERE id=?", [pid], one=True)
    new_val = 0 if p['is_active'] else 1
    execute("UPDATE products SET is_active=? WHERE id=?", [new_val, pid])
    return jsonify({'status':'ok','active': bool(new_val)})

@app.route('/admin/categories', methods=['GET','POST'])
@login_required
@admin_required
def admin_categories():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        icon = request.form.get('icon','📦').strip()
        if name and not query("SELECT id FROM categories WHERE name=?", [name], one=True):
            execute("INSERT INTO categories(name,icon) VALUES(?,?)", (name, icon))
            flash('Category added!', 'success')
        return redirect(url_for('admin_categories'))
    categories = query("SELECT c.*, (SELECT COUNT(*) FROM products WHERE category_id=c.id) as product_count FROM categories c")
    return render_template('admin/categories.html', categories=categories)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
