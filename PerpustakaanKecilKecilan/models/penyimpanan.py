import json
import os
import secrets
import threading
from contextlib import contextmanager
from datetime import datetime

from models.akun import DaftarAkun
from models.koleksi_buku import KoleksiBuku
from models.peminjaman import Peminjaman
from models.perpustakaan import Perpustakaan
from models.Pengguna import Pengguna, ROLE_ADMIN

NAMA_PERPUSTAKAAN = "Perpustakaan Kecil"
FILE_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "perpustakaan.json")
KUNCI_TANGGAL = ("tgl_pinjam", "jatuh_tempo")
_KUNCI = threading.RLock()

MODE_DEMO = os.environ.get("PERPUS_DEMO", "").strip() == "1"

def _catatan_ke_json(catatan):
    d = dict(catatan)
    for k in KUNCI_TANGGAL:
        d[k] = d[k].isoformat(timespec="seconds")
    return d


def _catatan_dari_json(d):
    c = dict(d)
    for k in KUNCI_TANGGAL:
        c[k] = datetime.fromisoformat(c[k])
    return c


def _rakit(koleksi, akun):
    peminjaman = Peminjaman(koleksi)
    peminjaman.pulihkan_dari_akun(akun.semua())
    return {
        "koleksi": koleksi,
        "perpus": Perpustakaan(NAMA_PERPUSTAKAAN, koleksi),
        "peminjaman": peminjaman,
        "akun": akun,
    }


def _password_admin():
  
    sandi = os.environ.get("PERPUS_ADMIN_PASSWORD", "").strip()
    if len(sandi) >= 6:
        return sandi
    if MODE_DEMO:
        return "admin123"
    sandi = secrets.token_urlsafe(9)
    print(f"[Perpustakaan] Akun admin dibuat. ID: 99 | Password: {sandi}  (catat, hanya tampil sekali)",
          flush=True)
    return sandi


def _sistem_awal():
    akun = DaftarAkun()
    if MODE_DEMO:
        akun.tambah(Pengguna(1, "Budi", "rahasia123"))
        akun.tambah(Pengguna(2, "Siti", "passwordsiti"))
    akun.tambah(Pengguna(99, "Admin", _password_admin(), role=ROLE_ADMIN))
    return _rakit(KoleksiBuku(), akun)


def _dari_data(data):
    koleksi = KoleksiBuku()
    koleksi.muat(data)
    akun = DaftarAkun()
    for d in data["akun"]:
        p = Pengguna.dari_data(d)
        p.muat_catatan([_catatan_dari_json(c) for c in d.get("peminjaman", [])])
        akun.tambah(p)
    return _rakit(koleksi, akun)


def _ke_data(sistem):
    akun = []
    for p in sistem["akun"].semua():
        d = p.ekspor_akun()
        d["peminjaman"] = [_catatan_ke_json(c) for c in p.catatan_mentah()]
        akun.append(d)
    return {"versi": 1, **sistem["koleksi"].ekspor(), "akun": akun}


def simpan_sistem(sistem, file=FILE_DATA):
    teks = json.dumps(_ke_data(sistem), indent=2, ensure_ascii=False)
    with _KUNCI:
        if os.path.exists(file):
            with open(file, encoding="utf-8") as f:
                if f.read() == teks:
                    return False
        os.makedirs(os.path.dirname(file), exist_ok=True)
        sementara = file + ".tmp"
        with open(sementara, "w", encoding="utf-8") as f:
            f.write(teks)
        os.replace(sementara, file)       
    return True


def muat_sistem(file=FILE_DATA):
    with _KUNCI:
        if not os.path.exists(file):
            sistem = _sistem_awal()
            simpan_sistem(sistem, file)
            return sistem
        try:
            with open(file, encoding="utf-8") as f:
                return _dari_data(json.load(f))
        except (json.JSONDecodeError, KeyError, ValueError, TypeError):
            os.replace(file, file + ".rusak-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
            sistem = _sistem_awal()
            simpan_sistem(sistem, file)
            return sistem


@contextmanager
def transaksi(file=FILE_DATA):
    with _KUNCI:
        sistem = muat_sistem(file)
        yield sistem
        simpan_sistem(sistem, file)
