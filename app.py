import io
import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_file
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from config import Config
from forms import LoginForm, ProdukForm, CheckoutForm, RegisterForm
from db import get_db_connection, sinkronkan_password_awal

app = Flask(__name__)
app.config.from_object(Config)
try:
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
except OSError:
    pass


jwt = JWTManager(app)

# Otomatis isi hash password valid (admin123, kevin123, andi1234) jika masih 'placeholder'
sinkronkan_password_awal()


def waktu_sekarang():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def format_waktu_db(dt):
    if isinstance(dt, datetime):
        return dt.strftime("%d/%m/%Y %H:%M")
    return str(dt or "")


def ambil_semua_produk():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM produk_sepatu ORDER BY id ASC")
            return cur.fetchall()
    finally:
        conn.close()


def ambil_produk_by_id(sepatu_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM produk_sepatu WHERE id = %s", (sepatu_id,))
            return cur.fetchone()
    finally:
        conn.close()


def lengkapi_detail_pesanan(conn, pesanan_list):
    """Menambahkan key 'items', 'riwayat', 'username', dan 'alamat' agar cocok dengan template."""
    if not pesanan_list:
        return []

    with conn.cursor() as cur:
        for p in pesanan_list:
            p["alamat"] = p.get("alamat_pengiriman", "")
            p["pembayaran"] = p.get("metode_pembayaran", "")
            p["total"] = p.get("total_harga", 0)
            p["kode"] = p.get("kode_order", "")
            p["diterima_customer"] = bool(p.get("diterima_customer", False))

            cur.execute(
                """
                SELECT nama_produk AS nama, ukuran, qty, harga_satuan AS harga, subtotal
                FROM detail_pesanan
                WHERE pesanan_id = %s
                ORDER BY id ASC
                """,
                (p["id"],)
            )
            p["items"] = cur.fetchall()

            cur.execute(
                """
                SELECT waktu, catatan
                FROM riwayat_pesanan
                WHERE pesanan_id = %s
                ORDER BY id ASC
                """,
                (p["id"],)
            )
            riwayat_rows = cur.fetchall()
            for r in riwayat_rows:
                r["waktu"] = format_waktu_db(r["waktu"])
            p["riwayat"] = riwayat_rows

    return pesanan_list


def ambil_semua_pesanan(username=None):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            if username:
                cur.execute(
                    """
                    SELECT p.*, u.username
                    FROM pesanan p
                    JOIN users u ON p.user_id = u.id
                    WHERE u.username = %s
                    ORDER BY p.id DESC
                    """,
                    (username,)
                )
            else:
                cur.execute(
                    """
                    SELECT p.*, u.username
                    FROM pesanan p
                    JOIN users u ON p.user_id = u.id
                    ORDER BY p.id DESC
                    """
                )
            rows = cur.fetchall()
        return lengkapi_detail_pesanan(conn, rows)
    finally:
        conn.close()


def cari_pesanan(kode):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.*, u.username
                FROM pesanan p
                JOIN users u ON p.user_id = u.id
                WHERE p.kode_order = %s
                """,
                (kode,)
            )
            row = cur.fetchone()
        if not row:
            return None
        return lengkapi_detail_pesanan(conn, [row])[0]
    finally:
        conn.close()


@app.template_filter("rupiah")
def format_rupiah(nilai):
    try:
        return f"{int(nilai):,}".replace(",", ".")
    except (ValueError, TypeError):
        return "0"


@app.template_filter("img_url")
def resolve_img_url(path):
    if not path:
        return url_for("static", filename="img/placeholder.svg")
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return url_for("static", filename=path)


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


def customer_only(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") == "admin":
            flash("Akun Admin khusus mengelola katalog & pesanan, tidak melakukan pembelian pelanggan.", "info")
            return redirect(url_for("admin_dashboard"))
        return f(*args, **kwargs)
    return wrapper


# --- ROUTE PUBLIK ---
@app.route("/")
def home():
    semua = ambil_semua_produk()
    unggulan = semua[:4]
    kategori_list = sorted({s["kategori"] for s in semua})
    return render_template(
        "index.html",
        produk_unggulan=unggulan,
        total_katalog=len(semua),
        kategori_list=kategori_list
    )


@app.route("/produk")
def produk():
    kata = request.args.get("q", "").strip()
    kategori_filter = request.args.get("kategori", "").strip()
    sort = request.args.get("sort", "").strip()

    semua = ambil_semua_produk()
    hasil = list(semua)

    if kata:
        hasil = [
            s for s in hasil
            if kata.lower() in s["nama"].lower()
            or kata.lower() in s["kategori"].lower()
            or kata.lower() in (s.get("deskripsi") or "").lower()
        ]
    if kategori_filter:
        hasil = [s for s in hasil if s["kategori"].lower() == kategori_filter.lower()]

    if sort == "termurah":
        hasil.sort(key=lambda s: s["harga"])
    elif sort == "termahal":
        hasil.sort(key=lambda s: s["harga"], reverse=True)
    elif sort == "stok":
        hasil.sort(key=lambda s: s["stok"], reverse=True)
    elif sort == "terbaru":
        hasil.sort(key=lambda s: s["id"], reverse=True)

    kategori_list = sorted({s["kategori"] for s in semua})
    return render_template(
        "produk.html",
        sepatu_list=hasil,
        kata_cari=kata,
        kategori_aktif=kategori_filter,
        kategori_list=kategori_list,
        sort_aktif=sort
    )


@app.route("/produk/<int:sepatu_id>")
def detail_produk(sepatu_id):
    sepatu = ambil_produk_by_id(sepatu_id)
    if sepatu is None:
        abort(404)
    semua = ambil_semua_produk()
    produk_terkait = [item for item in semua if item["id"] != sepatu_id][:3]
    return render_template(
        "detail_produk.html",
        sepatu=sepatu,
        produk_terkait=produk_terkait,
        ukuran_tersedia=[39, 40, 41, 42, 43, 44]
    )


@app.route("/cek-member")
@app.route("/cek-member/<username>")
def cek_member(username=None):
    u = (username or request.args.get("u", "")).strip().lower()
    if not u:
        return render_template("cek_member.html", username=None)

    valid = len(u) >= 4
    tersedia = False
    if valid:
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s", (u,))
                tersedia = cur.fetchone() is None
        finally:
            conn.close()

    return render_template("cek_member.html", username=u, valid=valid, tersedia=tersedia)


# --- AUTENTIKASI ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("home"))

    form = LoginForm()
    if form.validate_on_submit():
        u = form.username.data.strip().lower()
        p = form.password.data

        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE username = %s", (u,))
                user = cur.fetchone()
        finally:
            conn.close()

        if user and check_password_hash(user["password_hash"], p):
            session.pop("cart", None)
            session.pop("cart_sizes", None)
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["nama_lengkap"] = user["nama_lengkap"]
            flash(f"Selamat datang kembali, {user['nama_lengkap']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("home"))

        flash("Username atau password salah.", "danger")
    return render_template("login.html", form=form)

@app.route("/register", methods=["GET", "POST"])
def register():
    if "username" in session:
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("home"))

    form = RegisterForm()
    if form.validate_on_submit():
        nama_lengkap = form.nama_lengkap.data.strip()
        u = form.username.data.strip().lower()
        no_hp = (form.no_hp.data or "").strip() or None
        alamat = (form.alamat.data or "").strip() or None
        pw_hash = generate_password_hash(form.password.data)

        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s", (u,))
                if cur.fetchone():
                    flash("Username sudah terdaftar, silakan gunakan username lain.", "danger")
                    return render_template("register.html", form=form)

                cur.execute(
                    """
                    INSERT INTO users (username, password_hash, role, nama_lengkap, no_hp, alamat)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (u, pw_hash, "pelanggan", nama_lengkap, no_hp, alamat)
                )
            conn.commit()
        except Exception as e:
            conn.rollback()
            flash(f"Terjadi kesalahan saat mendaftar: {e}", "danger")
            return render_template("register.html", form=form)
        finally:
            conn.close()

        flash("Pendaftaran member berhasil! Silakan login dengan akun baru Anda.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form=form)

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah berhasil logout.", "info")
    return redirect(url_for("login"))


@app.route("/profil")
@login_required
def profil():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s", (session.get("username"),))
            user_row = cur.fetchone() or {}
    finally:
        conn.close()

    user_info = {
        "nama": user_row.get("nama_lengkap", ""),
        "role": user_row.get("role", ""),
        "no_hp": user_row.get("no_hp", ""),
        "alamat": user_row.get("alamat", ""),
    }
    return render_template("profil.html", user=user_info)


# --- LAPORAN PENJUALAN BULANAN ---
def ambil_penjualan_bulan_ini():
    sekarang = datetime.now()
    nama_bulan = sekarang.strftime("%B %Y")
    semua_pesanan = ambil_semua_pesanan()

    transaksi_bulan_ini = []
    for p in semua_pesanan:
        if p["status"] in ["Disetujui & Dikemas", "Sedang Diantar", "Selesai (Diterima Customer)"]:
            created = p.get("created_at")
            if isinstance(created, datetime):
                if created.month == sekarang.month and created.year == sekarang.year:
                    transaksi_bulan_ini.append(p)

    total_omzet = sum(p["total"] for p in transaksi_bulan_ini)
    total_sepatu_terjual = sum(
        item["qty"] for p in transaksi_bulan_ini for item in p["items"]
    )
    return nama_bulan, transaksi_bulan_ini, total_omzet, total_sepatu_terjual


@app.route("/admin/laporan-penjualan/pdf")
@login_required
@role_required("admin")
def download_laporan_penjualan_pdf():
    nama_bulan, transaksi, total_omzet, total_sepatu_terjual = ambil_penjualan_bulan_ini()

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4

        y = height - 50
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, "LAPORAN PENJUALAN BULANAN - KICKSSTORE")
        y -= 22

        c.setFont("Helvetica", 11)
        c.drawString(50, y, f"Periode: {nama_bulan} | Dicetak: {waktu_sekarang()}")
        y -= 25

        c.setFont("Helvetica-Bold", 11)
        c.drawString(50, y, f"Total Transaksi Sah: {len(transaksi)} pesanan")
        y -= 18
        c.drawString(50, y, f"Total Sepatu Terjual: {total_sepatu_terjual} pasang")
        y -= 18
        c.drawString(50, y, f"Total Omzet Bulan Ini: Rp {format_rupiah(total_omzet)}")
        y -= 30

        c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y, "Kode")
        c.drawString(120, y, "Customer")
        c.drawString(245, y, "Status")
        c.drawString(390, y, "Total")
        y -= 8
        c.line(50, y, width - 50, y)
        y -= 16

        c.setFont("Helvetica", 9.5)
        if not transaksi:
            c.drawString(50, y, "Belum ada transaksi yang disetujui pada bulan ini.")
        else:
            for p in transaksi:
                if y < 70:
                    c.showPage()
                    y = height - 50
                    c.setFont("Helvetica", 9.5)
                c.drawString(50, y, p["kode"])
                c.drawString(120, y, p["nama_pembeli"][:20])
                c.drawString(245, y, p["status"][:24])
                c.drawString(390, y, f"Rp {format_rupiah(p['total'])}")
                y -= 16

        c.save()
        buffer.seek(0)
        nama_file = f"Laporan_Penjualan_{datetime.now().strftime('%Y_%m')}.pdf"
        return send_file(
            buffer,
            as_attachment=True,
            download_name=nama_file,
            mimetype="application/pdf"
        )
    except ImportError:
        flash("Library reportlab belum terinstal. Jalankan: pip install reportlab", "danger")
        return redirect(url_for("admin_dashboard"))


# --- AREA ADMIN / RBAC ---
@app.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():
    data_sepatu = ambil_semua_produk()
    daftar_pesanan = ambil_semua_pesanan()

    total_produk = len(data_sepatu)
    stok_habis = sum(1 for s in data_sepatu if s["stok"] == 0)
    stok_menipis = sum(1 for s in data_sepatu if 0 < s["stok"] < 5)
    total_stok = sum(s["stok"] for s in data_sepatu)
    menunggu_acc = sum(1 for p in daftar_pesanan if p["status"] == "Menunggu Persetujuan Admin")
    dikemas = sum(1 for p in daftar_pesanan if p["status"] == "Disetujui & Dikemas")
    sedang_diantar = sum(1 for p in daftar_pesanan if p["status"] == "Sedang Diantar")
    sudah_diterima = sum(1 for p in daftar_pesanan if p["diterima_customer"])
    total_omzet = sum(p["total"] for p in daftar_pesanan if p["status"] != "Ditolak Admin")

    kategori_counts = {}
    for s in data_sepatu:
        kategori_counts[s["kategori"]] = kategori_counts.get(s["kategori"], 0) + 1

    nama_bulan, penjualan_bulan_ini, total_omzet_bulan_ini, total_sepatu_terjual = ambil_penjualan_bulan_ini()

    return render_template(
        "admin/dashboard.html",
        sepatu_list=data_sepatu,
        pesanan_list=daftar_pesanan,
        total_produk=total_produk,
        stok_habis=stok_habis,
        stok_menipis=stok_menipis,
        total_stok=total_stok,
        menunggu_acc=menunggu_acc,
        dikemas=dikemas,
        sedang_diantar=sedang_diantar,
        sudah_diterima=sudah_diterima,
        total_omzet=total_omzet,
        kategori_counts=kategori_counts,
        nama_bulan=nama_bulan,
        penjualan_bulan_ini=penjualan_bulan_ini,
        total_omzet_bulan_ini=total_omzet_bulan_ini,
        total_sepatu_terjual=total_sepatu_terjual
    )


@app.route("/admin/tambah-produk", methods=["GET", "POST"])
@login_required
@role_required("admin")
def tambah_produk():
    form = ProdukForm()
    if form.validate_on_submit():
        gambar_default = "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500"
        url_input = (getattr(form, "gambar_url", None).data or "").strip() if hasattr(form, "gambar_url") else ""
        file = form.gambar.data

        if url_input and (url_input.startswith("https://") or url_input.startswith("http://")):
            gambar_path = url_input
        else:
            gambar_path = gambar_default
            if file and file.filename:
                filename = secure_filename(file.filename)
                if filename:
                    upload_dir = app.config["UPLOAD_FOLDER"]
                    try:
                        os.makedirs(upload_dir, exist_ok=True)
                        file.save(os.path.join(upload_dir, filename))
                        if not os.environ.get("VERCEL"):
                            gambar_path = f"img/uploads/{filename}"
                    except OSError:
                        flash("Upload file lokal tidak tersedia di hosting ini; memakai gambar default atau URL.", "warning")

        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO produk_sepatu (nama, kategori, harga, stok, deskripsi, gambar)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        form.nama.data.strip(),
                        form.kategori.data,
                        form.harga.data,
                        form.stok.data,
                        form.deskripsi.data.strip() or "Koleksi sepatu terbaru KicksStore.",
                        gambar_path,
                    )
                )
            conn.commit()
        finally:
            conn.close()

        flash("Produk sepatu baru berhasil ditambahkan ke database!", "success")
        return redirect(url_for("admin_dashboard"))
    return render_template("admin/tambah_produk.html", form=form)


@app.route("/admin/hapus-produk/<int:sepatu_id>", methods=["POST"])
@login_required
@role_required("admin")
def hapus_produk(sepatu_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM produk_sepatu WHERE id = %s", (sepatu_id,))
        conn.commit()
    finally:
        conn.close()

    flash("Produk sepatu berhasil dihapus.", "warning")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/hapus-stok-habis", methods=["POST"])
@login_required
@role_required("admin")
def hapus_stok_habis():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM produk_sepatu WHERE stok <= 0")
        conn.commit()
    finally:
        conn.close()

    flash("Semua sepatu dengan stok habis (0) telah dibersihkan!", "warning")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/produk/<int:sepatu_id>/stok", methods=["POST"])
@login_required
@role_required("admin")
def update_stok_produk(sepatu_id):
    sepatu = ambil_produk_by_id(sepatu_id)
    if not sepatu:
        abort(404)
    try:
        stok_baru = int(request.form.get("stok", sepatu["stok"]))
        if stok_baru < 0:
            raise ValueError
    except ValueError:
        flash("Jumlah stok tidak valid (harus angka >= 0).", "danger")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE produk_sepatu SET stok = %s WHERE id = %s", (stok_baru, sepatu_id))
        conn.commit()
    finally:
        conn.close()

    flash(f"Stok {sepatu['nama']} diperbarui menjadi {stok_baru} pasang.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/pesanan/<kode>/approve", methods=["POST"])
@login_required
@role_required("admin")
def approve_pesanan(kode):
    pesanan = cari_pesanan(kode)
    if not pesanan:
        abort(404)

    if pesanan["status"] != "Menunggu Persetujuan Admin":
        flash(f"Pesanan {kode} sudah diproses sebelumnya.", "info")
        return redirect(url_for("admin_dashboard"))

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            for item in pesanan["items"]:
                cur.execute(
                    "UPDATE produk_sepatu SET stok = GREATEST(0, stok - %s) WHERE nama = %s",
                    (item["qty"], item["nama"])
                )

            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, lokasi_terkini = %s
                WHERE id = %s
                """,
                (
                    "Disetujui & Dikemas",
                    "Gudang KicksStore - Pembayaran terverifikasi, sedang dikemas",
                    pesanan["id"]
                )
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Pembayaran disetujui Admin. Pesanan masuk tahap pengemasan.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Pembayaran pesanan {kode} disetujui! Siap untuk dikirim.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/pesanan/<kode>/tolak", methods=["POST"])
@login_required
@role_required("admin")
def tolak_pesanan(kode):
    pesanan = cari_pesanan(kode)
    if not pesanan:
        abort(404)

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, lokasi_terkini = %s
                WHERE id = %s
                """,
                ("Ditolak Admin", "Pembayaran ditolak / tidak valid oleh Admin", pesanan["id"])
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Pesanan ditolak Admin karena verifikasi pembayaran gagal.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Pesanan {kode} ditandai ditolak.", "danger")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/pesanan/<kode>/kirim", methods=["POST"])
@login_required
@role_required("admin")
def kirim_pesanan(kode):
    pesanan = cari_pesanan(kode)
    if not pesanan:
        abort(404)

    if pesanan["status"] not in ["Disetujui & Dikemas", "Sedang Diantar"]:
        flash(f"Pesanan {kode} harus disetujui terlebih dahulu sebelum dikirim.", "warning")
        return redirect(url_for("admin_dashboard"))

    lokasi_baru = request.form.get("lokasi_terkini", "").strip() or "Dalam perjalanan menuju alamat pelanggan"
    kurir_baru = request.form.get("kurir", "").strip() or pesanan.get("kurir", "KicksExpress")

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, lokasi_terkini = %s, kurir = %s
                WHERE id = %s
                """,
                ("Sedang Diantar", lokasi_baru, kurir_baru, pesanan["id"])
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], f"Update pengiriman ({kurir_baru}): {lokasi_baru}")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Status & lokasi pengiriman pesanan {kode} diperbarui.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/pesanan/<kode>/selesai", methods=["POST"])
@login_required
@role_required("admin")
def tandai_diterima_admin(kode):
    pesanan = cari_pesanan(kode)
    if not pesanan:
        abort(404)

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, diterima_customer = TRUE, lokasi_terkini = %s
                WHERE id = %s
                """,
                (
                    "Selesai (Diterima Customer)",
                    f"Sudah diterima di tangan pelanggan ({pesanan['alamat']})",
                    pesanan["id"]
                )
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Admin mengonfirmasi barang sudah diterima pelanggan.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Pesanan {kode} ditandai sudah berada di tangan customer.", "success")
    return redirect(url_for("admin_dashboard"))


# --- KERANJANG, CHECKOUT & TRACKING CUSTOMER ---
@app.route("/tambah-keranjang/<int:sepatu_id>", methods=["GET", "POST"])
@login_required
@customer_only
def tambah_keranjang(sepatu_id):
    sepatu = ambil_produk_by_id(sepatu_id)
    if not sepatu or sepatu.get("stok", 0) <= 0:
        flash("Maaf, stok sepatu ini sedang habis!", "danger")
        return redirect(url_for("produk"))

    try:
        qty_tambah = max(1, int(request.values.get("qty", 1)))
    except (ValueError, TypeError):
        qty_tambah = 1
    ukuran = request.values.get("ukuran", "").strip()

    cart = session.get("cart", {})
    str_id = str(sepatu_id)
    qty_sekarang = cart.get(str_id, 0)
    if qty_sekarang + qty_tambah > sepatu["stok"]:
        flash(f"Stok {sepatu['nama']} hanya tersisa {sepatu['stok']} pasang.", "warning")
        cart[str_id] = sepatu["stok"]
    else:
        cart[str_id] = qty_sekarang + qty_tambah
        flash(f"{sepatu['nama']} ditambahkan ke keranjang!", "info")

    if ukuran:
        cart_sizes = session.get("cart_sizes", {})
        cart_sizes[str_id] = ukuran
        session["cart_sizes"] = cart_sizes

    session["cart"] = cart
    session.modified = True
    return redirect(url_for("keranjang"))


@app.route("/update-keranjang/<int:sepatu_id>", methods=["POST"])
@login_required
@customer_only
def update_keranjang(sepatu_id):
    sepatu = ambil_produk_by_id(sepatu_id)
    if not sepatu:
        abort(404)

    cart = session.get("cart", {})
    str_id = str(sepatu_id)
    aksi = request.form.get("aksi", "")
    qty_saat_ini = cart.get(str_id, 0)

    if aksi == "tambah":
        if qty_saat_ini + 1 > sepatu["stok"]:
            flash(f"Maksimal stok {sepatu['nama']} adalah {sepatu['stok']} pasang.", "warning")
        else:
            cart[str_id] = qty_saat_ini + 1
    elif aksi == "kurang":
        if qty_saat_ini <= 1:
            cart.pop(str_id, None)
            flash(f"{sepatu['nama']} dihapus dari keranjang.", "warning")
        else:
            cart[str_id] = qty_saat_ini - 1

    session["cart"] = cart
    session.modified = True
    return redirect(url_for("keranjang"))


@app.route("/keranjang")
@login_required
@customer_only
def keranjang():
    cart = session.get("cart", {})
    cart_sizes = session.get("cart_sizes", {})
    items = []
    total_harga = 0
    total_items = 0

    for str_id, qty in cart.items():
        sepatu = ambil_produk_by_id(int(str_id))
        if sepatu:
            subtotal = sepatu["harga"] * qty
            total_harga += subtotal
            total_items += qty
            items.append({
                "sepatu": sepatu,
                "qty": qty,
                "ukuran": cart_sizes.get(str_id, "42"),
                "subtotal": subtotal
            })

    return render_template("keranjang.html", items=items, total_harga=total_harga, total_items=total_items)


@app.route("/hapus-keranjang/<int:sepatu_id>")
@login_required
@customer_only
def hapus_keranjang(sepatu_id):
    cart = session.get("cart", {})
    cart_sizes = session.get("cart_sizes", {})
    str_id = str(sepatu_id)
    if str_id in cart:
        del cart[str_id]
        cart_sizes.pop(str_id, None)
        session["cart"] = cart
        session["cart_sizes"] = cart_sizes
        session.modified = True
        flash("Item dihapus dari keranjang.", "warning")
    return redirect(url_for("keranjang"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
@customer_only
def checkout():
    cart = session.get("cart", {})
    if not cart:
        flash("Keranjang belanja Anda masih kosong.", "warning")
        return redirect(url_for("produk"))

    cart_sizes = session.get("cart_sizes", {})
    items = []
    total_harga = 0
    for str_id, qty in cart.items():
        sepatu = ambil_produk_by_id(int(str_id))
        if sepatu:
            subtotal = sepatu["harga"] * qty
            total_harga += subtotal
            items.append({
                "produk_id": sepatu["id"],
                "nama": sepatu["nama"],
                "qty": qty,
                "ukuran": cart_sizes.get(str_id, "42"),
                "harga": sepatu["harga"],
                "subtotal": subtotal
            })

    if not items:
        flash("Produk di keranjang tidak ditemukan.", "warning")
        return redirect(url_for("produk"))

    form = CheckoutForm()
    if request.method == "GET" and not form.nama_pembeli.data:
        form.nama_pembeli.data = session.get("nama_lengkap", "")

    if form.validate_on_submit():
        pembayaran = form.pembayaran.data
        bukti_input = (form.bukti_bayar.data or "").strip()

        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s", (session.get("username"),))
                user_row = cur.fetchone()
                if not user_row:
                    flash("Akun pengguna tidak ditemukan di database.", "danger")
                    return redirect(url_for("logout"))

                cur.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM pesanan")
                next_id = cur.fetchone()["next_id"]
                kode_order = f"ORD-{1000 + next_id}"

                if bukti_input:
                    bukti_ref = bukti_input
                elif pembayaran == "COD (Bayar di Tempat)":
                    bukti_ref = "COD"
                else:
                    bukti_ref = f"PAY-{1000 + next_id}"

                cur.execute(
                    """
                    INSERT INTO pesanan (
                        kode_order, user_id, nama_pembeli, no_hp, alamat_pengiriman,
                        metode_pembayaran, bukti_bayar, total_harga, status,
                        lokasi_terkini, kurir, diterima_customer
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
                    """,
                    (
                        kode_order,
                        user_row["id"],
                        form.nama_pembeli.data.strip(),
                        form.no_hp.data.strip(),
                        form.alamat.data.strip(),
                        pembayaran,
                        bukti_ref,
                        total_harga,
                        "Menunggu Persetujuan Admin",
                        "Pembayaran diterima sistem - Menunggu persetujuan Admin",
                        "Belum ditugaskan"
                    )
                )
                pesanan_id = cur.lastrowid

                for item in items:
                    cur.execute(
                        """
                        INSERT INTO detail_pesanan (
                            pesanan_id, produk_id, nama_produk, ukuran, qty, harga_satuan, subtotal
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            pesanan_id,
                            item["produk_id"],
                            item["nama"],
                            item["ukuran"],
                            item["qty"],
                            item["harga"],
                            item["subtotal"]
                        )
                    )

                cur.execute(
                    "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                    (pesanan_id, f"Pembayaran ({pembayaran}, Ref: {bukti_ref}) dikirim. Menunggu approval Admin.")
                )
            conn.commit()
        finally:
            conn.close()

        session.pop("cart", None)
        session.pop("cart_sizes", None)
        flash(f"Pembayaran untuk pesanan {kode_order} terkirim! Menunggu persetujuan Admin sebelum dikirim.", "info")
        return redirect(url_for("pesanan_saya", kode=kode_order))

    return render_template("checkout.html", form=form, items=items, total_harga=total_harga)


@app.route("/pesanan-saya")
@login_required
@customer_only
def pesanan_saya():
    username = session.get("username")
    kode_pilihan = request.args.get("kode", "").strip()
    milik_user = ambil_semua_pesanan(username=username)
    return render_template("pesanan_saya.html", pesanan_list=milik_user, kode_pilihan=kode_pilihan)


@app.route("/pesanan-saya/<kode>/konfirmasi-diterima", methods=["POST"])
@login_required
@customer_only
def konfirmasi_diterima_customer(kode):
    kode_bersih = (kode or "").strip()
    pesanan = cari_pesanan(kode_bersih)
    if not pesanan:
        flash("Pesanan tidak ditemukan.", "danger")
        return redirect(url_for("pesanan_saya"))

    if pesanan["status"] != "Sedang Diantar":
        flash("Pesanan hanya bisa dikonfirmasi diterima setelah berstatus Sedang Diantar.", "warning")
        return redirect(url_for("pesanan_saya", kode=kode_bersih))

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, diterima_customer = TRUE, lokasi_terkini = %s
                WHERE id = %s
                """,
                (
                    "Selesai (Diterima Customer)",
                    f"Sudah sampai di tangan pelanggan ({pesanan['alamat']})",
                    pesanan["id"]
                )
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Pelanggan mengonfirmasi barang sudah diterima dengan baik.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Terima kasih! Pesanan {kode_bersih} telah dikonfirmasi sampai di tangan Anda.", "success")
    return redirect(url_for("pesanan_saya", kode=kode_bersih))

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, diterima_customer = TRUE, lokasi_terkini = %s
                WHERE id = %s
                """,
                (
                    "Selesai (Diterima Customer)",
                    f"Sudah sampai di tangan pelanggan ({pesanan['alamat']})",
                    pesanan["id"]
                )
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Pelanggan mengonfirmasi barang sudah diterima dengan baik.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Terima kasih! Pesanan {kode_bersih} telah dikonfirmasi sampai di tangan Anda.", "success")
    return redirect(url_for("pesanan_saya", kode=kode_bersih))

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pesanan
                SET status = %s, diterima_customer = TRUE, lokasi_terkini = %s
                WHERE id = %s
                """,
                (
                    "Selesai (Diterima Customer)",
                    f"Sudah sampai di tangan pelanggan ({pesanan['alamat']})",
                    pesanan["id"]
                )
            )
            cur.execute(
                "INSERT INTO riwayat_pesanan (pesanan_id, waktu, catatan) VALUES (%s, NOW(), %s)",
                (pesanan["id"], "Pelanggan mengonfirmasi barang sudah diterima dengan baik.")
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"Terima kasih! Pesanan {kode} telah dikonfirmasi sampai di tangan Anda.", "success")
    return redirect(url_for("pesanan_saya", kode=kode))


@app.route("/pesanan/<kode>/invoice")
@login_required
def invoice_pesanan(kode):
    pesanan = cari_pesanan(kode)
    if not pesanan:
        abort(404)
    return render_template("invoice.html", p=pesanan)





# --- ENDPOINT REST API DENGAN JWT ---
@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    u = data.get("username", "").lower()
    p = data.get("password", "")

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s", (u,))
            user = cur.fetchone()
    finally:
        conn.close()

    if not user or not check_password_hash(user["password_hash"], p):
        return {"msg": "Username atau password tidak valid"}, 401
    token = create_access_token(identity=u, additional_claims={"role": user["role"]})
    return {"access_token": token, "role": user["role"]}, 200


@app.get("/api/produk")
@jwt_required()
def api_produk():
    data_sepatu = ambil_semua_produk()
    return {
        "user": get_jwt_identity(),
        "total": len(data_sepatu),
        "data": data_sepatu
    }, 200


@app.errorhandler(403)
def akses_ditolak(e):
    return render_template("404.html", kode=403, pesan="Akses Ditolak (403 Forbidden) - Anda tidak memiliki izin untuk halaman ini."), 403


@app.errorhandler(404)
def halaman_tidak_ditemukan(e):
    return render_template("404.html", kode=404, pesan="Halaman atau Produk Tidak Ditemukan (404 Not Found)."), 404


if __name__ == "__main__":
    app.run(debug=True)