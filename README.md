# 🛒 Mini OLX — Buy & Sell Platform

A full-stack web application inspired by OLX, built with **Python Flask + SQLite + HTML/CSS/JS**.

---

## 📁 Project Structure

```
mini-olx/
├── app.py                  # Main Flask application
├── static/
│   ├── css/style.css       # All styles
│   ├── js/main.js          # Frontend JavaScript
│   └── uploads/            # Product images (auto-created)
├── templates/
│   ├── base.html           # Base layout with navbar
│   ├── home.html           # Homepage with search & filters
│   ├── login.html          # Login page
│   ├── register.html       # Registration page
│   ├── product_detail.html # Product detail view
│   ├── post_product.html   # Post new ad form
│   ├── my_ads.html         # Seller's ads list
│   ├── chat.html           # Real-time chat page
│   ├── inbox.html          # Message inbox
│   └── admin/
│       ├── dashboard.html  # Admin dashboard
│       ├── users.html      # Manage users
│       ├── products.html   # Manage products
│       └── categories.html # Manage categories
└── README.md
```

---

## ⚙️ Setup & Run

### 1. Install Python dependencies

```bash
pip install flask flask-sqlalchemy flask-login werkzeug
```

### 2. Run the app

```bash
cd mini-olx
python app.py
```

### 3. Open in browser

```
http://localhost:5000
```

---

## 🔑 Default Admin Credentials

| Email | Password |
|-------|----------|
| admin@miniolx.com | admin123 |

---

## ✅ Features

| Module | Features |
|--------|----------|
| **User Module** | Register, Login, Logout, Profile |
| **Seller Module** | Post ads with images, manage listings, remove ads |
| **Buyer Module** | Browse, search by keyword, filter by category / location / price / condition |
| **Chat Module** | Real-time messaging between buyer & seller per listing, inbox view, unread count |
| **Admin Module** | Dashboard stats, manage users (ban/unban), manage products (show/hide), manage categories |

---

## 🛠 Tech Stack

- **Backend**: Python 3, Flask, Flask-SQLAlchemy, Flask-Login
- **Database**: SQLite (file-based, no setup needed)
- **Frontend**: HTML5, CSS3 (custom), Vanilla JavaScript
- **Authentication**: Password hashing via Werkzeug

---

## 📸 How to Use

1. **Register** a new account or use the admin credentials
2. **Browse** listings on the homepage
3. **Search** using the search bar or apply filters
4. **Post an Ad** by clicking "+ Sell" in the navbar
5. **Chat** with a seller by opening a product and clicking "Chat with Seller"
6. **Admin Panel** is accessible at `/admin` for the admin user

---

## 👨‍💻 Project Team

- ARULMURUGAN V (2403811710521006)
- KARTHIKEYAN R (2403811710521030)
- PRAVIN KUMAR G (2403811710521046)
- RAJESH K (2403811710521050)

**Guide**: Mr. A. VIVEK IGNATIUS AP/CSE
