document.addEventListener('DOMContentLoaded', function () {
    // Foto yang gagal dimuat diganti placeholder (tanpa loop)
    document.querySelectorAll('img[data-fallback]').forEach(function (img) {
        img.addEventListener('error', function () {
            img.src = img.dataset.fallback;
        }, { once: true });
    });
    // Alert flash hilang otomatis setelah 5 detik
    document.querySelectorAll('.alert-dismissible').forEach(function (el) {
        setTimeout(function () { bootstrap.Alert.getOrCreateInstance(el).close(); }, 5000);
    });
});
