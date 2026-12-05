import hashlib
import hmac
import os
from datetime import datetime, timedelta

ROLE_PENGUNJUNG = "pengunjung"
ROLE_ADMIN = "admin"
DAFTAR_ROLE = (ROLE_PENGUNJUNG, ROLE_ADMIN)
ITERASI_HASH = 120_000


def _hash_password(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"),
                               bytes.fromhex(salt_hex), ITERASI_HASH).hex()


class PenggunaError(Exception):
    pass


class DataTidakValidError(PenggunaError):
    pass


class LoginGagalError(PenggunaError):
    pass


class AkunTerkunciError(PenggunaError):
    pass


class BelumLoginError(PenggunaError):
    pass


class Pengguna:
    MAKS_GAGAL = 3
    DURASI_KUNCI = timedelta(hours=1)

    def __init__(self, id_pengguna, nama, password, role=ROLE_PENGUNJUNG):
        if not isinstance(id_pengguna, int) or isinstance(id_pengguna, bool) or id_pengguna <= 0:
            raise DataTidakValidError("ID harus bilangan bulat positif.")
        if not password or len(password) < 6:
            raise DataTidakValidError("Password minimal 6 karakter.")
        if role not in DAFTAR_ROLE:
            raise DataTidakValidError("Role tidak valid.")

        self._id_pengguna = id_pengguna
        self.nama = nama
        self._salt = os.urandom(16).hex()
        self._hash = _hash_password(password, self._salt)   # password tidak disimpan apa adanya
        self._role = role
        self._sedang_login = False
        self._gagal_login = 0
        self._terkunci_sampai = None
        self._daftar_peminjaman = []

    # ---------- Penyimpanan (JSON) ----------

    @classmethod
    def dari_data(cls, d):
        """Bangun objek Pengguna dari dict hasil ekspor_akun()."""
        p = cls.__new__(cls)
        p._id_pengguna = d["id"]
        p._nama = d["nama"]
        p._role = d["role"]
        p._salt = d["salt"]
        p._hash = d["hash"]
        p._sedang_login = False
        p._gagal_login = d.get("gagal_login", 0)
        terkunci = d.get("terkunci_sampai")
        p._terkunci_sampai = datetime.fromisoformat(terkunci) if terkunci else None
        p._daftar_peminjaman = []
        return p

    def ekspor_akun(self):
        return {
            "id": self._id_pengguna,
            "nama": self._nama,
            "role": self._role,
            "salt": self._salt,
            "hash": self._hash,
            "gagal_login": self._gagal_login,
            "terkunci_sampai": (self._terkunci_sampai.isoformat(timespec="seconds")
                                if self._terkunci_sampai else None),
        }

    def catatan_mentah(self):
        """Semua catatan peminjaman apa adanya (untuk disimpan)."""
        return self._daftar_peminjaman

    def muat_catatan(self, daftar):
        self._daftar_peminjaman = daftar

    def atur_password(self, password_baru):
        """Ganti password (dan buka kunci akun). Dipakai reset_admin.py."""
        if not password_baru or len(password_baru) < 6:
            raise DataTidakValidError("Password minimal 6 karakter.")
        self._salt = os.urandom(16).hex()
        self._hash = _hash_password(password_baru, self._salt)
        self._gagal_login = 0
        self._terkunci_sampai = None

    def pulihkan_sesi(self):
        """Tandai pengguna sedang login (dipakai antarmuka web yang memuat ulang data tiap interaksi)."""
        self._sedang_login = True

    # ---------- Properti ----------

    @property
    def id_pengguna(self):
        return self._id_pengguna

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise DataTidakValidError("Nama tidak boleh kosong.")
        if len(nilai.strip()) > 50:
            raise DataTidakValidError("Nama maksimal 50 karakter.")
        self._nama = nilai.strip()

    @property
    def role(self):
        return self._role

    @property
    def is_admin(self):
        return self._role == ROLE_ADMIN

    @property
    def label_role(self):
        return "Admin" if self.is_admin else "Pengunjung"

    @property
    def sedang_login(self):
        return self._sedang_login

    def login(self, password, waktu=None):
        waktu = waktu or datetime.now()

        if self._terkunci_sampai is not None:
            if waktu < self._terkunci_sampai:
                raise AkunTerkunciError("Akun terkunci, coba lagi nanti.")
            self._terkunci_sampai = None
            self._gagal_login = 0

        if hmac.compare_digest(_hash_password(password, self._salt), self._hash):
            self._gagal_login = 0
            self._sedang_login = True
            return True

        self._gagal_login += 1
        if self._gagal_login >= self.MAKS_GAGAL:
            self._terkunci_sampai = waktu + self.DURASI_KUNCI
            raise AkunTerkunciError("3x gagal login, akun terkunci 1 jam.")
        sisa = self.MAKS_GAGAL - self._gagal_login
        raise LoginGagalError(f"Password salah. Sisa percobaan: {sisa}")

    def logout(self):
        self._wajib_login()
        self._sedang_login = False

    def tambah_peminjaman(self, peminjaman):
        self._wajib_login()
        self._daftar_peminjaman.append(peminjaman)

    def lihat_riwayat_peminjaman(self):
        self._wajib_login()
        return list(self._daftar_peminjaman)

    def lihat_status_peminjaman(self):
        self._wajib_login()
        return [
            {
                "id": p["id_peminjaman"],
                "judul": p["judul"],
                "status": p["status_peminjaman"]
            }
            for p in self._daftar_peminjaman
            if p["status_peminjaman"] != "DIKEMBALIKAN"
        ]

    def _wajib_login(self):
        if not self._sedang_login:
            raise BelumLoginError("Silakan login terlebih dahulu.")
