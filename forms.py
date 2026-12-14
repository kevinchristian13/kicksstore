from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField,
    PasswordField,
    TextAreaField,
    SelectField,
    IntegerField,
    DecimalField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    ValidationError,
    NumberRange,
    EqualTo,
)


class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired(message="Username wajib diisi"), Length(min=3, max=30)],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Password wajib diisi"), Length(min=4)],
    )
    submit = SubmitField("Masuk")


class ProdukForm(FlaskForm):
    nama = StringField(
        "Nama Sepatu",
        validators=[DataRequired(message="Nama sepatu wajib diisi"), Length(min=3, max=60)],
    )
    kategori = SelectField(
        "Kategori",
        choices=[
            ("Lifestyle", "Lifestyle"),
            ("Running", "Running"),
            ("Casual", "Casual"),
            ("Basketball", "Basketball"),
            ("Retro", "Retro"),
        ],
    )
    harga = IntegerField(
        "Harga (Rp)",
        validators=[
            DataRequired(message="Harga wajib berupa angka"),
            NumberRange(min=1000, message="Harga minimal Rp 1.000"),
        ],
    )
    stok = IntegerField(
        "Jumlah Stok",
        validators=[
            DataRequired(message="Stok wajib diisi"),
            NumberRange(min=0, message="Stok tidak boleh negatif"),
        ],
    )
    deskripsi = TextAreaField(
        "Deskripsi Singkat",
        validators=[Optional(), Length(max=250)],
    )
    gambar_url = StringField(
        "URL Gambar (Opsional)",
        validators=[Optional(), Length(max=500)],
    )
    gambar = FileField(
        "Foto Sepatu (JPG/PNG/WEBP/AVIF)",
        validators=[
            Optional(),
            FileAllowed(["jpg", "jpeg", "png", "webp", "avif"], "Hanya file gambar yang diizinkan!"),
        ],
    )
    submit = SubmitField("Simpan Produk")


class CheckoutForm(FlaskForm):
    nama_pembeli = StringField("Nama Pembeli", validators=[DataRequired(), Length(max=120)])
    no_hp = StringField("No. HP", validators=[DataRequired(), Length(max=25)])
    pembayaran = SelectField(
        "Metode Pembayaran",
        choices=[
            ("Transfer Bank (BCA / Mandiri)", "Transfer Bank (BCA / Mandiri)"),
            ("E-Wallet (GoPay / OVO / DANA)", "E-Wallet (GoPay / OVO / DANA)"),
            ("COD (Bayar di Tempat)", "COD (Bayar di Tempat)"),
        ],
    )
    bukti_bayar = StringField(
        "No. Referensi / Bukti Bayar",
        validators=[Optional(), Length(max=100)],
    )
    alamat = TextAreaField("Alamat Pengiriman", validators=[DataRequired()])
    submit = SubmitField("Konfirmasi & Bayar")

    def validate_bukti_bayar(self, field):
        metode = (self.pembayaran.data or "").strip()
        nilai = (field.data or "").strip()
        if metode != "COD (Bayar di Tempat)" and not nilai:
            raise ValidationError("Nomor referensi atau bukti pembayaran wajib diisi.")


class RegisterForm(FlaskForm):
    nama_lengkap = StringField(
        "Nama Lengkap",
        validators=[
            DataRequired(message="Nama lengkap wajib diisi"),
            Length(min=2, max=60, message="Nama lengkap 2-60 karakter"),
        ],
    )
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username wajib diisi"),
            Length(min=3, max=30, message="Username 3-30 karakter"),
        ],
    )
    no_hp = StringField(
        "Nomor WhatsApp / HP",
        validators=[
            Optional(),
            Length(min=8, max=20, message="Nomor HP tidak valid"),
        ],
    )
    alamat = TextAreaField(
        "Alamat Pengiriman",
        validators=[
            Optional(),
            Length(max=250, message="Alamat maksimal 250 karakter"),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password wajib diisi"),
            Length(min=6, max=128, message="Password minimal 6 karakter"),
        ],
    )
    konfirmasi_password = PasswordField(
        "Konfirmasi Password",
        validators=[
            DataRequired(message="Konfirmasi password wajib diisi"),
            EqualTo("password", message="Konfirmasi password tidak sama"),
        ],
    )
    submit = SubmitField("Daftar Member")
