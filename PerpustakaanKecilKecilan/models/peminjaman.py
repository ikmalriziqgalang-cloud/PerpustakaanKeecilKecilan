from datetime import datetime, timedelta
from models.buku import Kategori

LAMA_PINJAM = 7
LAMA_PERPANJANG = 7
MAKS_PERPANJANG = 2
MAKS_PINJAMAN_AKTIF = 3
DENDA_PER_HARI = 1000
PESAN_BELUM_LOGIN = "Anda belum login. Silakan login terlebih dahulu."
PESAN_ADMIN = "Akun admin tidak dapat meminjam buku."


class Peminjaman:
    """Mengatur peminjaman, perpanjangan, dan pengembalian buku.

    Ada dua cara memakainya:
    - Konsol  : peminjaman(), perpanjang(), kembalikan()  (memakai input/print)
    - Antarmuka (Streamlit): pinjam_buku(), perpanjang_buku(), kembalikan_buku()
      yang menerima parameter dan mengembalikan (berhasil, pesan).

    Hanya pengunjung yang bisa meminjam; admin mengelola koleksi saja.
    """

    def __init__(self, koleksi, pengguna_aktif=None, fungsi_login=None):
        self.koleksi = koleksi
        self.pengguna_aktif = pengguna_aktif
        self.fungsi_login = fungsi_login
        self.log_peminjaman = {}
        self._nomor = 0

    def pulihkan_dari_akun(self, daftar_pengguna):
        """Susun ulang log peminjaman aktif dan nomor terakhir dari riwayat semua pengguna."""
        self.log_peminjaman = {}
        nomor = 0
        for p in daftar_pengguna:
            for c in p.catatan_mentah():
                nomor = max(nomor, int(c["id_peminjaman"].split("-")[1]))
                if c["status_peminjaman"] == "DIPINJAM":
                    self.log_peminjaman[c["id_buku"]] = c
        self._nomor = nomor

    # login
    def sudah_login(self):
        return self.pengguna_aktif is not None and self.pengguna_aktif.sedang_login

    def _cek_akses(self):
        """Pesan error jika belum login / admin, None jika boleh lanjut."""
        if not self.sudah_login():
            return PESAN_BELUM_LOGIN
        if self.pengguna_aktif.is_admin:
            return PESAN_ADMIN
        return None

    def __pastikan_login(self):
        if not self.sudah_login():
            print(PESAN_BELUM_LOGIN)
            if self.fungsi_login is not None:
                self.pengguna_aktif = self.fungsi_login()
        if not self.sudah_login():
            return False
        if self.pengguna_aktif.is_admin:
            print(PESAN_ADMIN)
            return False
        return True

    def __input_tanggal(self, teks):
        input_tgl = input(f"{teks} (YYYY-MM-DD) [Enter untuk Hari Ini]: ")
        if input_tgl.strip() == "":
            return datetime.now()
        try:
            return datetime.strptime(input_tgl.strip(), "%Y-%m-%d")
        except ValueError:
            print("Format tanggal salah!")
            return None

    # Pinjam (Fitur 2, 3, 4)
    def _cek_pinjam(self, kode):
        item = self.koleksi.cari_by_id_buku(kode)
        if item is None:
            return None, "Kode tidak ditemukan"
        if item.kategori == Kategori.MAJALAH:
            return None, "Majalah hanya boleh dibaca di Perpustakaan"
        if not item.tersedia:
            return None, f"Tidak tersedia, status: {item.status}"
        aktif = sum(1 for d in self.log_peminjaman.values()
                    if d["id_pengguna"] == self.pengguna_aktif.id_pengguna)
        if aktif >= MAKS_PINJAMAN_AKTIF:
            return None, (f"Batas peminjaman aktif ({MAKS_PINJAMAN_AKTIF} buku) sudah tercapai. "
                          "Kembalikan salah satu buku dulu.")
        return item, None

    def _lakukan_pinjam(self, item, tgl_pinjam):
        jatuh_tempo = tgl_pinjam + timedelta(days=LAMA_PINJAM)
        self._nomor += 1
        catatan = {
            "id_peminjaman": f"PJM-{self._nomor:03d}",
            "id_buku": item.id_buku,
            "judul": item.judul,
            "id_pengguna": self.pengguna_aktif.id_pengguna,
            "tgl_pinjam": tgl_pinjam,
            "jatuh_tempo": jatuh_tempo,
            "perpanjang": 0,
            "status_peminjaman": "DIPINJAM",
            "denda": 0,
        }
        item.pinjam()
        self.log_peminjaman[item.id_buku] = catatan
        self.pengguna_aktif.tambah_peminjaman(catatan)
        return "\n".join([
            "Peminjaman berhasil",
            f"Peminjam      : {self.pengguna_aktif.nama}",
            f"Judul         : {item.judul}",
            f"Tgl Pinjam    : {tgl_pinjam.strftime('%Y-%m-%d')}",
            f"Batas Kembali : {jatuh_tempo.strftime('%Y-%m-%d')} (Maksimal 1 minggu)",
        ])

    def pinjam_buku(self, kode, tgl_pinjam=None):
        """Versi UI. Mengembalikan (berhasil, pesan)."""
        akses = self._cek_akses()
        if akses:
            return False, akses
        item, error = self._cek_pinjam(kode)
        if error:
            return False, error
        return True, self._lakukan_pinjam(item, tgl_pinjam or datetime.now())

    def peminjaman(self):
        """Versi konsol."""
        if not self.__pastikan_login():
            return
        item, error = self._cek_pinjam(input("Masukan Kode Buku: "))
        if error:
            print(error)
            return
        tgl_pinjam = self.__input_tanggal("Masukan Tanggal Pinjam")
        if tgl_pinjam is None:
            print("Peminjaman dibatalkan.")
            return
        print(self._lakukan_pinjam(item, tgl_pinjam))

    # Perpanjang (Fitur 6)
    def _cek_perpanjang(self, kode):
        item = self.koleksi.cari_by_id_buku(kode)
        if item is None:
            return None, None, "Kode tidak ditemukan"
        data = self.log_peminjaman.get(item.id_buku)
        if data is None:
            return None, None, "Koleksi ini sedang tidak dipinjam!"
        if data["id_pengguna"] != self.pengguna_aktif.id_pengguna:
            return None, None, "Koleksi ini dipinjam oleh pengguna lain!"
        return item, data, None

    def _lakukan_perpanjang(self, data, tgl_sekarang):
        if tgl_sekarang.date() > data["jatuh_tempo"].date():
            hari = (tgl_sekarang.date() - data["jatuh_tempo"].date()).days
            return False, (f"Sudah lewat jatuh tempo {hari} hari. "
                           "Tidak bisa diperpanjang, silakan kembalikan.")
        if data["perpanjang"] >= MAKS_PERPANJANG:
            return False, f"Batas perpanjangan ({MAKS_PERPANJANG}x) sudah tercapai!"
        data["jatuh_tempo"] += timedelta(days=LAMA_PERPANJANG)
        data["perpanjang"] += 1
        return True, (f"Perpanjangan berhasil ({data['perpanjang']}/{MAKS_PERPANJANG}). "
                      f"Batas baru pengembalian: {data['jatuh_tempo'].strftime('%Y-%m-%d')}")

    def perpanjang_buku(self, kode, tgl_sekarang=None):
        """Versi UI. Mengembalikan (berhasil, pesan)."""
        akses = self._cek_akses()
        if akses:
            return False, akses
        item, data, error = self._cek_perpanjang(kode)
        if error:
            return False, error
        return self._lakukan_perpanjang(data, tgl_sekarang or datetime.now())

    def perpanjang(self):
        """Versi konsol."""
        if not self.__pastikan_login():
            return
        item, data, error = self._cek_perpanjang(input("Masukan kode yang ingin diperpanjang: "))
        if error:
            print(error)
            return
        tgl_sekarang = self.__input_tanggal("Masukan Tanggal Hari Ini")
        if tgl_sekarang is None:
            return
        print(self._lakukan_perpanjang(data, tgl_sekarang)[1])

    # Kembalikan (Fitur 5 & 7)
    def _cek_kembalikan(self, kode):
        item = self.koleksi.cari_by_id_buku(kode)
        if item is None:
            return None, None, "Kode tidak ditemukan"
        if item.kategori == Kategori.MAJALAH:
            return None, None, "Majalah tidak bisa dipinjam, jadi tidak perlu dikembalikan"
        data = self.log_peminjaman.get(item.id_buku)
        if data is None:
            return None, None, "Koleksi masih berada di perpustakaan / belum dipinjam"
        if data["id_pengguna"] != self.pengguna_aktif.id_pengguna:
            return None, None, "Koleksi ini dipinjam oleh pengguna lain!"
        return item, data, None

    def _lakukan_kembalikan(self, item, data, hilang, tgl_kembali):
        if hilang:
            data["denda"] = item.harga
            data["status_peminjaman"] = "HILANG"
            item.tandai_hilang()
            del self.log_peminjaman[item.id_buku]
            return f"Koleksi hilang. Wajib ganti rugi sesuai harga buku: {item.harga_format}"

        baris = []
        if tgl_kembali.date() > data["jatuh_tempo"].date():
            hari_telat = (tgl_kembali.date() - data["jatuh_tempo"].date()).days
            data["denda"] = hari_telat * DENDA_PER_HARI
            baris.append(f"Terlambat {hari_telat} hari. Denda keterlambatan: Rp {data['denda']:,}")

        item.kembalikan()
        data["status_peminjaman"] = "DIKEMBALIKAN"
        del self.log_peminjaman[item.id_buku]
        baris.append(f"Judul  : {item.judul} berhasil dikembalikan")
        return "\n".join(baris)

    def kembalikan_buku(self, kode, hilang=False, tgl_kembali=None):
        """Versi UI. Mengembalikan (berhasil, pesan)."""
        akses = self._cek_akses()
        if akses:
            return False, akses
        item, data, error = self._cek_kembalikan(kode)
        if error:
            return False, error
        return True, self._lakukan_kembalikan(item, data, hilang, tgl_kembali or datetime.now())

    def kembalikan(self):
        """Versi konsol."""
        if not self.__pastikan_login():
            return
        item, data, error = self._cek_kembalikan(input("Masukan kode: "))
        if error:
            print(error)
            return
        if input("Apakah koleksi hilang? (y/n): ").strip().lower() == "y":
            print(self._lakukan_kembalikan(item, data, True, None))
            return
        tgl_kembali = self.__input_tanggal("Masukan Tanggal Pengembalian")
        if tgl_kembali is None:
            return
        print(self._lakukan_kembalikan(item, data, False, tgl_kembali))
