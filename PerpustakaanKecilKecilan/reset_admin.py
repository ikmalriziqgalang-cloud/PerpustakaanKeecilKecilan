"""Ganti password admin (sekaligus membuka kunci akun admin).

Pakai:  python reset_admin.py "password-baru"
Jika argumen dikosongkan, password akan ditanyakan.
"""
import getpass
import sys

from models.penyimpanan import transaksi
from models.Pengguna import PenggunaError

sandi = sys.argv[1] if len(sys.argv) > 1 else getpass.getpass("Password admin baru (min. 6 karakter): ")
try:
    with transaksi() as s:
        admin = next(p for p in s["akun"].semua() if p.is_admin)
        admin.atur_password(sandi)
        print(f"Password admin (ID {admin.id_pengguna}) berhasil diganti.")
except PenggunaError as e:
    sys.exit(f"Gagal: {e}")
