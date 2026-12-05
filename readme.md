# Perpustakaan Digital

Jalankan web:      python -m streamlit run streamlit_app.py
Jalankan konsol:   python app.py
Data tersimpan di: data/perpustakaan.json

## Akun admin (ID 99)
Saat file data pertama kali dibuat, password admin diambil dari:
1. variabel lingkungan PERPUS_ADMIN_PASSWORD (min. 6 karakter), atau
2. kalau tidak ada: dibuat acak dan dicetak SEKALI di konsol server.

Lupa / ingin ganti password admin (juga membuka akun admin yang terkunci):
    python reset_admin.py "password-baru"

## Mode demo (hanya untuk presentasi/uji)
    PERPUS_DEMO=1 python -m streamlit run streamlit_app.py
Aktif: akun contoh Budi (ID 1 / rahasia123), Siti (ID 2 / passwordsiti), Admin (ID 99 / admin123)
dan simulasi tanggal di halaman Peminjaman. (Windows PowerShell: $env:PERPUS_DEMO="1")
Variabel ini hanya berpengaruh saat data/perpustakaan.json BELUM ada; hapus folder data/ untuk mengulang.
