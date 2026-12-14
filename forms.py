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
    deskripsi = TextAreaField("Deskripsi Singkat", validators=[Optional(), Length(max=250)])
    gambar_url = StringField("URL Gambar (Opsional)", validators=[Optional(), Length(max=500)])
    gambar = FileField("Foto Sepatu (JPG/PNG/WEBP/AVIF)", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "avif"], "Hanya file gambar yang diizinkan!")])
    submit = SubmitField("Simpan Produk")
