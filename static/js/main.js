document.addEventListener('DOMContentLoaded', function () {
    // Foto yang gagal dimuat diganti placeholder (tanpa loop)
    document.querySelectorAll('img[data-fallback]').forEach(function (img) {
        img.addEventListener('error', function () {
            img.src = img.dataset.fallback;
        }, { once: true });
    });

    // Alert flash hilang otomatis setelah 5 detik
    document.querySelectorAll('.alert-dismissible').forEach(function (el) {
        setTimeout(function () {
            if (window.bootstrap && bootstrap.Alert) {
                bootstrap.Alert.getOrCreateInstance(el).close();
            }
        }, 5000);
    });

    // Quick-fill akun demo di halaman login
    document.querySelectorAll('[data-demo-user]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const userInput = document.querySelector('input[name="username"]');
            const passInput = document.querySelector('input[name="password"]');
            if (userInput && passInput) {
                userInput.value = btn.dataset.demoUser;
                passInput.value = btn.dataset.demoPass;
                userInput.focus();
            }
        });
    });

    // Filter status pesanan di Dashboard Admin
    const filterButtons = document.querySelectorAll('[data-order-filter]');
    const orderRows = document.querySelectorAll('[data-order-status]');
    if (filterButtons.length && orderRows.length) {
        filterButtons.forEach(function (btn) {
            btn.addEventListener('click', function () {
                const target = btn.dataset.orderFilter;
                filterButtons.forEach(function (b) { b.classList.remove('active'); });
                btn.classList.add('active');

                orderRows.forEach(function (row) {
                    const status = row.dataset.orderStatus || '';
                    if (target === 'all' || status.includes(target)) {
                        row.classList.remove('d-none');
                    } else {
                        row.classList.add('d-none');
                    }
                });
            });
        });
    }

    // Live preview upload gambar & kartu di Admin Tambah Produk
    const fileInput = document.querySelector('input[type="file"][name="gambar"]');
    const previewImg = document.getElementById('livePreviewImg');
    if (fileInput && previewImg) {
        fileInput.addEventListener('change', function (e) {
            const file = e.target.files && e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function (ev) {
                    previewImg.src = ev.target.result;
                };
                reader.readAsDataURL(file);
            }
        });
    }

    const nameInput = document.querySelector('input[name="nama"]');
    const katInput = document.querySelector('select[name="kategori"]');
    const hargaInput = document.querySelector('input[name="harga"]');
    const previewTitle = document.getElementById('livePreviewTitle');
    const previewKat = document.getElementById('livePreviewKat');
    const previewHarga = document.getElementById('livePreviewHarga');

    if (nameInput && previewTitle) {
        nameInput.addEventListener('input', function () {
            previewTitle.textContent = nameInput.value.trim() || 'Nama Sepatu Baru';
        });
    }
    if (katInput && previewKat) {
        katInput.addEventListener('change', function () {
            previewKat.textContent = katInput.value || 'Lifestyle';
        });
    }
    if (hargaInput && previewHarga) {
        hargaInput.addEventListener('input', function () {
            const val = parseInt(hargaInput.value, 10);
            previewHarga.textContent = isNaN(val) ? 'Rp 0' : 'Rp ' + val.toLocaleString('id-ID');
        });
    }
});
