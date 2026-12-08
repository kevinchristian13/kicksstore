# KicksStore — Sistem Informasi E-Commerce Sepatu (Python Flask)

Aplikasi web e-commerce sepatu yang menerapkan materi Pertemuan 9, 10, 12, dan 13:
- **Routing & Dynamic Routing** (`/produk/<int:id>`, `/cek-member/<username>`, query string `?q=`, custom error `404` & `403`).
- **Template Jinja2** (`base.html`, `{% extends %}`, `{% include %}`, percabangan, perulangan, dan filter kustom `| rupiah`).
- **Forms & Keamanan** (`Flask-WTF`, validator input, proteksi CSRF, upload file `secure_filename`, pola Post/Redirect/Get).
- **Autentikasi, Otorisasi & Deployment** (Password hashing `werkzeug.security`, role `admin` & `pelanggan`, REST API dengan `JWT`, konfigurasi `.env` & `config.py`).

## Akun Uji Coba
- **Admin:** `admin` / `admin123`
- **Pelanggan:** `kevin` / `kevin123`

## Cara Menjalankan
1. Ekstrak folder ini (pastikan tidak bertumpuk).
2. Buka terminal di dalam folder utama proyek, lalu instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan aplikasi:
   ```bash
   python app.py
   ```
4. Buka browser di `http://127.0.0.1:5000/`
