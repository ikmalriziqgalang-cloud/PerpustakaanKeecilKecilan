from models.buku import Kategori
from models.penyimpanan import muat_sistem, simpan_sistem
from models.perpustakaan import PerpustakaanError
from models.Pengguna import PenggunaError


def login_dari_input(akun):
    """Minta ID dan password, lalu kembalikan objek Pengguna jika berhasil."""
    pengguna = akun.cari(input("ID Pengguna: "))
    if pengguna is None:
        print("ID tidak terdaftar (ID berupa angka).")
        return None
    try:
        pengguna.login(input("Password: "))
    except PenggunaError as e:
        print(e)
        return None
    print(f"Selamat datang, {pengguna.nama} ({pengguna.label_role})!")
    return pengguna


def signup_dari_input(akun):
    """Daftar akun pengunjung baru; ID dibuat otomatis."""
    try:
        pengguna = akun.daftar(input("Nama: "), input("Password (min. 6 karakter): "),
                               input("Ulangi password: "))
    except PenggunaError as e:
        print(f"Pendaftaran gagal: {e}")
        return
    print(f"Pendaftaran berhasil! ID kamu: {pengguna.id_pengguna} (pakai ID ini untuk login).")


def pilih_kategori():
    daftar = list(Kategori)
    for i, k in enumerate(daftar, 1):
        print(f"{i}. {k.label}")
    try:
        nomor = int(input("Pilih nomor kategori: "))
    except ValueError:
        return None
    return daftar[nomor - 1] if 1 <= nomor <= len(daftar) else None


def tampil_data_pengguna(peminjaman, jenis):
    pengguna = peminjaman.pengguna_aktif
    if pengguna is None or not pengguna.sedang_login:
        print("Silakan login dulu (menu 10).")
        return
    data = (pengguna.lihat_riwayat_peminjaman() if jenis == "riwayat"
            else pengguna.lihat_status_peminjaman())
    if not data:
        print("Belum ada data.")
    for d in data:
        print(d)


def main():
    sistem = muat_sistem()          # data dibaca dari data/perpustakaan.json
    akun, perpus, peminjaman = sistem["akun"], sistem["perpus"], sistem["peminjaman"]
    peminjaman.fungsi_login = lambda: login_dari_input(akun)

    menu = """
===== {nama} =====
1. Daftar buku          6. Kembalikan buku
2. Daftar kategori      7. Perpanjang peminjaman
3. Cari buku            8. Riwayat peminjaman saya
4. Filter kategori      9. Status peminjaman saya
5. Pinjam buku         10. Login / Logout
11. Daftar akun baru     0. Keluar
(Kelola buku untuk admin tersedia di antarmuka web: streamlit run streamlit_app.py)"""

    while True:
        print(menu.format(nama=perpus.nama_perpustakaan))
        pilihan = input("Pilih menu: ").strip()
        try:
            if pilihan == "1":
                perpus.tampilkanDaftarBuku()
            elif pilihan == "2":
                perpus.tampilkanKategori()
            elif pilihan == "3":
                hasil = perpus.cariBuku(input("Judul (boleh kosong): "),
                                        input("Penulis (boleh kosong): "))
                perpus.tampilkanDaftarBuku(hasil)
            elif pilihan == "4":
                kategori = pilih_kategori()
                if kategori is None:
                    print("Pilihan kategori tidak valid.")
                else:
                    perpus.tampilkanDaftarBuku(perpus.filterKategori(kategori))
            elif pilihan == "5":
                peminjaman.peminjaman()
            elif pilihan == "6":
                peminjaman.kembalikan()
            elif pilihan == "7":
                peminjaman.perpanjang()
            elif pilihan == "8":
                tampil_data_pengguna(peminjaman, "riwayat")
            elif pilihan == "9":
                tampil_data_pengguna(peminjaman, "status")
            elif pilihan == "10":
                aktif = peminjaman.pengguna_aktif
                if aktif is not None and aktif.sedang_login:
                    aktif.logout()
                    peminjaman.pengguna_aktif = None
                    print("Logout berhasil.")
                else:
                    peminjaman.pengguna_aktif = login_dari_input(akun)
            elif pilihan == "11":
                signup_dari_input(akun)
            elif pilihan == "0":
                print("Terima kasih.")
                break
            else:
                print("Menu tidak dikenal.")
        except (PenggunaError, PerpustakaanError) as e:
            print(f"Kesalahan: {e}")
        finally:
            simpan_sistem(sistem)    # simpan setiap ada perubahan (akun, peminjaman)


if __name__ == "__main__":
    main()
