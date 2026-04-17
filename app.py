from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'food-order-secret-key'

DB_PATH = 'database.db'


def init_db():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        ''')
        conn.commit()
        conn.close()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


MENU = [
    {
        "category": "Бургеры",
        "dishes": [
            {"id": 1, "name": "Классический бургер", "price": 390, "desc": "Говядина, салат, томат", "emoji": "🍔"},
            {"id": 2, "name": "Чизбургер Двойной", "price": 490, "desc": "Двойная котлета, чеддер", "emoji": "🍔"},
        ]
    },
    {
        "category": "Пицца",
        "dishes": [
            {"id": 3, "name": "Маргарита", "price": 520, "desc": "Томатный соус, моцарелла", "emoji": "🍕"},
            {"id": 4, "name": "Пепперони", "price": 620, "desc": "Пепперони, моцарелла", "emoji": "🍕"},
        ]
    }
]


def get_menu_item(item_id):
    for cat in MENU:
        for dish in cat["dishes"]:
            if dish["id"] == item_id:
                return dish
    return None


def get_cart_details():
    cart_ids = session.get("cart", {})
    details = []
    for item_id, qty in cart_ids.items():
        item = get_menu_item(int(item_id))
        if item:
            details.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "emoji": item["emoji"],
                "qty": qty,
                "total": item["price"] * qty
            })
    return details


def get_cart_count():
    return sum(session.get("cart", {}).values())


@app.context_processor
def inject_cart_count():
    return dict(cart_count=get_cart_count())


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        hashed_pw = generate_password_hash(password)

        db = get_db()
        try:
            db.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_pw))
            db.commit()
            flash('Регистрация успешна! Теперь войдите.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Пользователь с таким именем уже существует.', 'error')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('Неверный логин или пароль', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('index'))



@app.route('/')
def index():
    cart_ids = session.get("cart", {})
    return render_template('index.html', menu=MENU, cart_items=cart_ids)


@app.route('/cart')
def cart():
    items = get_cart_details()
    subtotal = sum(i['total'] for i in items)
    delivery = 290 if 0 < subtotal < 1500 else 0
    total = subtotal + delivery

    return render_template('cart.html', cart=items, subtotal=subtotal, delivery=delivery, total=total)


@app.route('/add/<int:item_id>', methods=['POST'])
def add_to_cart(item_id):
    cart = session.get("cart", {})
    cart[str(item_id)] = cart.get(str(item_id), 0) + 1
    session["cart"] = cart
    return redirect(request.referrer or url_for('index'))


@app.route('/update_cart', methods=['POST'])
def update_cart():
    item_id = request.form.get('item_id')
    action = request.form.get('action')
    cart = session.get("cart", {})

    if action == 'add':
        cart[item_id] = cart.get(item_id, 0) + 1
    elif action == 'remove':
        cart[item_id] = cart.get(item_id, 1) - 1
        if cart[item_id] <= 0:
            del cart[item_id]

    session["cart"] = cart
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['POST'])
def checkout():
    if 'user_id' not in session:
        flash('Чтобы оформить заказ, нужно войти в аккаунт.', 'error')
        return redirect(url_for('login'))

    session.pop("cart", None)
    order_num = f"BW-{datetime.now().strftime('%Y%m%d')}-{hash('user') % 1000}"
    return render_template('success.html', order_num=order_num)


init_db()

if __name__ == '__main__':
    print("🚀 Запуск сайта на http://127.0.0.1:5000")
    app.run(debug=True)