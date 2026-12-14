from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SelectField, IntegerField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, EqualTo

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(message="Username wajib diisi"), Length(min=3, max=30)])
    password = PasswordField("Password", validators=[DataRequired(message="Password wajib diisi"), Length(min=4)])
    submit = SubmitField("Masuk")

class ProdukForm(FlaskForm):
    nama = StringField("Nama Sepatu", validators=[DataRequired(message="Nama sepatu wajib diisi"), Length(min=3, max=60)])
    kategori = SelectField("Kategori", choices=[
        ("Lifestyle", "Lifestyle"),
        ("Running", "Running"),
        ("Casual", "Casual"),
        ("Basketball", "Basketball"),
        ("Retro", "Retro")
    ])
    harga = IntegerField("Harga (Rp)", validators=[DataRequired(message="Harga wajib berupa angka"), NumberRange(min=1000, message="Harga minimal Rp 1.000")])
    stok = IntegerField("Jumlah Stok", validators=[DataRequired(message="Stok wajib diisi"), NumberRange(min=0, message="Stok tidak boleh negatif")])
    deskripsi = TextAreaField("Deskripsi Singkat", validators=[Length(max=250)])
    gambar = FileField("Foto Sepatu (JPG/PNG/WEBP/AVIF)", validators=[FileAllowed(["jpg", "jpeg", "png", "webp", "avif"], "Hanya file gambar yang diizinkan!")])
    submit = SubmitField("Simpan Produk")

class CheckoutForm(FlaskForm):
    nama_pembeli = StringField("Nama Lengkap Pembeli", validators=[DataRequired(message="Nama pembeli wajib diisi"), Length(min=3, max=60)])
    no_hp = StringField("Nomor WhatsApp / HP", validators=[DataRequired(message="Nomor HP wajib diisi"), Length(min=9, max=16)])
    pembayaran = SelectField("Metode Pembayaran", choices=[
        ("Transfer Bank (BCA / Mandiri)", "Transfer Bank (BCA / Mandiri)"),
        ("E-Wallet (GoPay / OVO / DANA)", "E-Wallet (GoPay / OVO / DANA)"),
        ("COD (Bayar di Tempat)", "COD (Bayar di Tempat)")
    ])
    bukti_bayar = StringField("Kode / No. Referensi Pembayaran", validators=[DataRequired(message="Masukkan kode/ref pembayaran"), Length(min=3, max=40)])
    alamat = TextAreaField("Alamat Lengkap Pengiriman", validators=[DataRequired(message="Alamat wajib diisi"), Length(min=10, message="Masukkan alamat lengkap minimal 10 karakter")])
    submit = SubmitField("Kirim Pembayaran & Ajukan Pesanan")
    from wtforms.validators import EqualTo, Optional

class RegisterForm(FlaskForm):
    nama_lengkap = StringField(
        "Nama Lengkap",
        validators=[
            DataRequired(message="Nama lengkap wajib diisi"),
            Length(min=2, max=60, message="Nama lengkap 2-60 karakter")
        ]
    )
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username wajib diisi"),
            Length(min=3, max=30, message="Username 3-30 karakter")
        ]
    )
    no_hp = StringField(
        "Nomor WhatsApp / HP",
        validators=[
            Optional(),
            Length(min=8, max=20, message="Nomor HP tidak valid")
        ]
    )
    alamat = TextAreaField(
        "Alamat Pengiriman",
        validators=[
            Optional(),
            Length(max=250, message="Alamat maksimal 250 karakter")
        ]
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password wajib diisi"),
            Length(min=6, max=128, message="Password minimal 6 karakter")
        ]
    )
    konfirmasi_password = PasswordField(
        "Konfirmasi Password",
        validators=[
            DataRequired(message="Konfirmasi password wajib diisi"),
            EqualTo("password", message="Konfirmasi password tidak sama")
        ]
    )
    submit = SubmitField("Daftar Member")