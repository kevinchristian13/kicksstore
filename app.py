import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from config import Config
from forms import LoginForm, ProdukForm, CheckoutForm

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

jwt = JWTManager(app)

# Data User (Pertemuan 13: Password Hashing & Role)
USERS = {
    "admin": {
        "password": generate_password_hash("admin123"),
        "role": "admin",
        "nama": "Administrator KicksStore"
    },
    "kevin": {
        "password": generate_password_hash("kevin123"),
        "role": "pelanggan",
        "nama": "Kevin Christian"
    },
    "andi": {
        "password": generate_password_hash("andi1234"),
        "role": "pelanggan",
        "nama": "Andi Pratama"
    }
}

MEMBER_TERDAFTAR = ["admin", "kevin", "andi", "budi", "citra"]

data_sepatu = [
    {
        "id": 1,
        "nama": "Nike P-6000 Triple Black",
        "kategori": "Lifestyle",
        "harga": 1649000,
        "stok": 12,
        "deskripsi": "Sneakers bergaya lari tahun 2000-an dengan lapisan mesh bernapas dan detail aksen serba hitam.",
        "gambar": "img/uploads/NIKE+P-6000.avif"
    },
    {
        "id": 2,
        "nama": "Adidas Bali Blue",
        "kategori": "Casual",
        "harga": 1499000,
        "stok": 8,
        "deskripsi": "Siluet klasik berbahan suede biru cerah dengan tiga garis kontras dan sol karet serasi.",
        "gambar": "img/uploads/adidas bali.jpg"
    },
    {
        "id": 3,
        "nama": "New Balance 2002R Navy",
        "kategori": "Retro",
        "harga": 1999000,
        "stok": 4,
        "deskripsi": "Sneakers retro bernuansa navy dengan kombinasi suede, mesh, dan bantalan midsole yang empuk.",
        "gambar": "img/uploads/nb 2022r.jpg"
    },
    {
        "id": 4,
        "nama": "Adidas Adizero Adios Pro 4 Pink",
        "kategori": "Running",
        "harga": 2499000,
        "stok": 6,
        "deskripsi": "Sepatu lari performa tinggi berwarna pink mencolok dengan bantalan responsif untuk kecepatan maksimal.",
        "gambar": "img/uploads/adizero adios pro 4.jpg"
    }
]

# Filter Jinja2 kustom untuk format Rupiah
@app.template_filter("rupiah")
def format_rupiah(nilai):
    try:
        return f"{int(nilai):,}".replace(",", ".")
    except (ValueError, TypeError):
        return "0"

# Decorator Autentikasi & Otorisasi (Pertemuan 13)
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            flash("Silakan login terlebih dahulu untuk mengakses halaman ini.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if session.get("role") not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator

# --- ROUTE PUBLIK (Pertemuan 9 & 10) ---
@app.route("/")
def home():
    unggulan = data_sepatu[:3]
    return render_template("index.html", produk_unggulan=unggulan)

@app.route("/produk")
def produk():
    kata = request.args.get("q", "").strip()
    kategori_filter = request.args.get("kategori", "").strip()
    hasil = data_sepatu

    if kata:
        hasil = [s for s in hasil if kata.lower() in s["nama"].lower() or kata.lower() in s["kategori"].lower()]
    if kategori_filter:
        hasil = [s for s in hasil if s["kategori"].lower() == kategori_filter.lower()]

    return render_template("produk.html", sepatu_list=hasil, kata_cari=kata, kategori_aktif=kategori_filter)

@app.route("/produk/<int:sepatu_id>")
def detail_produk(sepatu_id):
    sepatu = next((item for item in data_sepatu if item["id"] == sepatu_id), None)
    if sepatu is None:
        abort(404)
    return render_template("detail_produk.html", sepatu=sepatu)

# Dynamic Route Cek Member (Pertemuan 9 & 10)
@app.route("/cek-member")
@app.route("/cek-member/<username>")
def cek_member(username=None):
    u = (username or request.args.get("u", "")).strip().lower()
    if not u:
        return render_template("cek_member.html", username=None)
    valid = len(u) >= 4
    tersedia = valid and (u not in MEMBER_TERDAFTAR)
    return render_template("cek_member.html", username=u, valid=valid, tersedia=tersedia)

# --- AUTENTIKASI (Pertemuan 12 & 13) ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("home"))
    form = LoginForm()
    if form.validate_on_submit():
        u = form.username.data.strip().lower()
        p = form.password.data
        user = USERS.get(u)
        if user and check_password_hash(user["password"], p):
            session["username"] = u
            session["role"] = user["role"]
            session["nama_lengkap"] = user["nama"]
            flash(f"Selamat datang kembali, {user['nama']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("home"))
        flash("Username atau password salah.", "danger")
    return render_template("login.html", form=form)

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah berhasil logout.", "info")
    return redirect(url_for("login"))

@app.route("/profil")
@login_required
def profil():
    user_info = USERS.get(session.get("username"), {})
    return render_template("profil.html", user=user_info)

# --- AREA ADMIN / RBAC (Pertemuan 12 & 13) ---
@app.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    total_produk = len(data_sepatu)
    stok_habis = sum(1 for s in data_sepatu if s["stok"] == 0)
    total_stok = sum(s["stok"] for s in data_sepatu)
    return render_template(
        "admin/dashboard.html",
        sepatu_list=data_sepatu,
        total_produk=total_produk,
        stok_habis=stok_habis,
        total_stok=total_stok
    )

@app.route("/admin/tambah-produk", methods=["GET", "POST"])
@login_required
@role_required("admin")
def tambah_produk():
    form = ProdukForm()
    if form.validate_on_submit():
        gambar_path = "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500"
        file = form.gambar.data
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            gambar_path = url_for("static", filename=f"img/uploads/{filename}")

        new_id = max([item["id"] for item in data_sepatu], default=0) + 1
        data_sepatu.append({
            "id": new_id,
            "nama": form.nama.data.strip(),
            "kategori": form.kategori.data,
            "harga": form.harga.data,
            "stok": form.stok.data,
            "deskripsi": form.deskripsi.data.strip() or "Koleksi sepatu terbaru KicksStore.",
            "gambar": gambar_path
        })
        flash("Produk sepatu baru berhasil ditambahkan!", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/tambah_produk.html", form=form)

@app.route("/admin/hapus-produk/<int:sepatu_id>", methods=["POST"])
@login_required
@role_required("admin")
def hapus_produk(sepatu_id):
    global data_sepatu
    data_sepatu = [item for item in data_sepatu if item["id"] != sepatu_id]
    flash("Produk sepatu berhasil dihapus.", "warning")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/hapus-stok-habis", methods=["POST"])
@login_required
@role_required("admin")
def hapus_stok_habis():
    global data_sepatu
    data_sepatu = [item for item in data_sepatu if item.get("stok", 0) > 0]
    flash("Semua sepatu dengan stok habis (0) telah dibersihkan!", "warning")
    return redirect(url_for("admin_dashboard"))

# --- KERANJANG & CHECKOUT ---
@app.route("/tambah-keranjang/<int:sepatu_id>")
def tambah_keranjang(sepatu_id):
    sepatu = next((item for item in data_sepatu if item["id"] == sepatu_id), None)
    if not sepatu or sepatu.get("stok", 0) <= 0:
        flash("Maaf, stok sepatu ini sedang habis!", "danger")
        return redirect(url_for("produk"))

    cart = session.get("cart", {})
    str_id = str(sepatu_id)
    cart[str_id] = cart.get(str_id, 0) + 1
    session["cart"] = cart
    session.modified = True
    flash(f"{sepatu['nama']} ditambahkan ke keranjang!", "info")
    return redirect(url_for("keranjang"))

@app.route("/keranjang")
def keranjang():
    cart = session.get("cart", {})
    items = []
    total_harga = 0
    total_items = 0

    for str_id, qty in cart.items():
        sepatu = next((item for item in data_sepatu if item["id"] == int(str_id)), None)
        if sepatu:
            subtotal = sepatu["harga"] * qty
            total_harga += subtotal
            total_items += qty
            items.append({"sepatu": sepatu, "qty": qty, "subtotal": subtotal})

    return render_template("keranjang.html", items=items, total_harga=total_harga, total_items=total_items)

@app.route("/hapus-keranjang/<int:sepatu_id>")
def hapus_keranjang(sepatu_id):
    cart = session.get("cart", {})
    str_id = str(sepatu_id)
    if str_id in cart:
        del cart[str_id]
        session["cart"] = cart
        session.modified = True
        flash("Item dihapus dari keranjang.", "warning")
    return redirect(url_for("keranjang"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = session.get("cart", {})
    if not cart:
        flash("Keranjang belanja Anda masih kosong!", "warning")
        return redirect(url_for("produk"))

    items = []
    total_harga = 0
    for str_id, qty in cart.items():
        sepatu = next((item for item in data_sepatu if item["id"] == int(str_id)), None)
        if sepatu:
            subtotal = sepatu["harga"] * qty
            total_harga += subtotal
            items.append({"sepatu": sepatu, "qty": qty, "subtotal": subtotal})

    form = CheckoutForm()
    if form.validate_on_submit():
        session.pop("cart", None)
        return render_template("sukses_checkout.html", nama=form.nama_pembeli.data, total=total_harga)

    return render_template("checkout.html", form=form, items=items, total_harga=total_harga)

# --- ENDPOINT REST API DENGAN JWT (Pertemuan 13) ---
@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    u = data.get("username", "").lower()
    p = data.get("password", "")
    user = USERS.get(u)
    if not user or not check_password_hash(user["password"], p):
        return {"msg": "Username atau password tidak valid"}, 401
    token = create_access_token(identity=u, additional_claims={"role": user["role"]})
    return {"access_token": token, "role": user["role"]}, 200

@app.get("/api/produk")
@jwt_required()
def api_produk():
    return {
        "user": get_jwt_identity(),
        "total": len(data_sepatu),
        "data": data_sepatu
    }, 200

# --- ERROR HANDLERS (Pertemuan 9 & 13) ---
@app.errorhandler(403)
def akses_ditolak(e):
    return render_template("404.html", kode=403, pesan="Akses Ditolak (403 Forbidden) - Halaman ini khusus Admin."), 403

@app.errorhandler(404)
def halaman_tidak_ditemukan(e):
    return render_template("404.html", kode=404, pesan="Halaman atau Produk Tidak Ditemukan (404 Not Found)."), 404

if __name__ == "__main__":
    app.run(debug=True)
