"""Antarmuka web (Streamlit) untuk Sistem Peminjaman Perpustakaan.

Jalankan dengan:  python -m streamlit run streamlit_app.py

Data disimpan permanen di data/perpustakaan.json (akun, buku, riwayat peminjaman).
Mode demo (akun contoh + simulasi tanggal): set variabel lingkungan PERPUS_DEMO=1.

Role:
- Tamu       : melihat katalog (klik buku untuk deskripsi), bisa masuk / daftar
- Pengunjung : meminjam, memperpanjang, mengembalikan buku, melihat riwayat
- Admin      : menambah, mengubah, dan menghapus buku (tidak meminjam)
"""
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from html import escape

import pandas as pd
import streamlit as st

from models.buku import Kategori
from models.peminjaman import PESAN_BELUM_LOGIN, LAMA_PINJAM
from models.penyimpanan import MODE_DEMO, muat_sistem, transaksi
from models.Pengguna import PenggunaError
from models.perpustakaan import PerpustakaanError

st.set_page_config(page_title="Perpustakaan Digital", page_icon="📚", layout="wide",
                   initial_sidebar_state="collapsed")


# ============================ DATA (dibaca dari JSON) ============================
def _pulihkan_login(sistem):
    """Pasang pengguna yang sedang login di sesi ini ke objek sistem hasil muat."""
    id_login = st.session_state.get("id_login")
    if id_login is not None:
        pengguna = sistem["akun"].cari(id_login)
        if pengguna is None:
            st.session_state.id_login = None
        else:
            pengguna.pulihkan_sesi()
            sistem["peminjaman"].pengguna_aktif = pengguna


def ambil_sistem():
    """Muat data terbaru (hanya untuk MENAMPILKAN). Untuk mengubah data pakai transaksi_sesi()."""
    sistem = muat_sistem()
    _pulihkan_login(sistem)
    return sistem


@contextmanager
def transaksi_sesi():
    """Baca-ubah-simpan data secara atomik (aman dari sesi lain) sebagai pengguna sesi ini.
    Jangan panggil st.rerun() di DALAM blok ini; panggil setelah blok selesai agar data tersimpan."""
    with transaksi() as sistem:
        _pulihkan_login(sistem)
        yield sistem


if "tema" not in st.session_state:
    st.session_state.tema = "gelap"

S = ambil_sistem()
koleksi, perpus, pjm, akun = S["koleksi"], S["perpus"], S["peminjaman"], S["akun"]


# ============================ TAMPILAN (CSS) ============================
PALET = {
    "gelap": {
        "bg": "#0e1022", "kartu": "#171a37", "garis": "#2a2f5a",
        "teks": "#f1f2ff", "redup": "#a0a5cc", "aksen": "#7c83f7", "aksen-teks": "#0e1022",
        "chip": "#13163a", "chip-aktif": "#f1f2ff", "chip-aktif-teks": "#0e1022",
        "hover": "rgba(255,255,255,.06)", "hijau": "#34d399",
        "hijau-bg": "rgba(52,211,153,.15)", "kuning": "#fbbf24", "kuning-bg": "rgba(251,191,36,.15)",
    },
    "terang": {
        "bg": "#f3f4ff", "kartu": "#ffffff", "garis": "#d9dcf3",
        "teks": "#15183b", "redup": "#656a98", "aksen": "#5d63f0", "aksen-teks": "#ffffff",
        "chip": "#ffffff", "chip-aktif": "#15183b", "chip-aktif-teks": "#ffffff",
        "hover": "rgba(21,24,59,.05)", "hijau": "#059669",
        "hijau-bg": "rgba(5,150,105,.12)", "kuning": "#b45309", "kuning-bg": "rgba(180,83,9,.12)",
    },
}

CSS_DASAR = """
<style>
html, body, .stApp { font-family: "Inter", "Segoe UI", system-ui, sans-serif; }
.stApp { background: var(--bg); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 1.6rem; max-width: 1250px; }
footer { visibility: hidden; }
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp li,
.stApp td, .stApp th, .stApp span { color: var(--teks); }
.stApp h1 { font-size: 2.5rem; font-weight: 800; margin-bottom: .2rem; }
.stApp .sapa { color: var(--redup); font-size: 1.1rem; margin-bottom: 1.4rem; }
.stApp .merek { display: flex; align-items: center; gap: .7rem; font-size: 1.35rem; font-weight: 800; }
.stApp .merek .logo { width: 2.4rem; height: 2.4rem; border-radius: .75rem; background: var(--aksen);
  color: var(--aksen-teks); display: flex; align-items: center; justify-content: center; font-size: 1.2rem; }

/* navbar */
.stApp .st-key-navbar { background: var(--kartu); border: 1px solid var(--garis); border-radius: 1.1rem;
  padding: .6rem 1.1rem; margin-bottom: 1.8rem; }
.stApp .st-key-navbar button { background: transparent; border: 1px solid var(--garis); border-radius: .8rem; }
.stApp .st-key-navbar button p { color: var(--teks); font-weight: 600; }
.stApp .pengguna-nav { display: flex; align-items: center; justify-content: flex-end; gap: .6rem; }
.stApp .pengguna-nav b { font-size: 1rem; }
.stApp .peran { padding: .15rem .7rem; border-radius: 999px; font-size: .8rem; font-weight: 700;
  color: var(--aksen); background: var(--hover); border: 1px solid var(--garis); }
.stApp [class*="st-key-nav_"] [role="radiogroup"] { gap: .35rem; justify-content: center; flex-wrap: wrap; }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"] { padding: .55rem 1.1rem; border-radius: .8rem;
  margin: 0; cursor: pointer; }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"] > div:not(:has(p)) { display: none; }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"] p { color: var(--redup); font-size: 1rem; }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"]:hover { background: var(--hover); }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"]:has(input:checked) { background: var(--aksen); }
.stApp [class*="st-key-nav_"] label[data-baseweb="radio"]:has(input:checked) p {
  color: var(--aksen-teks); font-weight: 700; }

/* kolom pencarian */
.stApp .stTextInput [data-baseweb="input"], .stApp .stDateInput [data-baseweb="input"] {
  background: var(--chip); border: 1px solid var(--garis); border-radius: .9rem; }
.stApp .stTextInput input, .stApp .stDateInput input { color: var(--teks); background: transparent; padding: .85rem 1rem; }
.stApp input::placeholder { color: var(--redup); }
.stApp [data-testid="stForm"] { border: 1px solid var(--garis); border-radius: 1rem; }

/* chip kategori */
.stApp .st-key-kat [role="radiogroup"] { gap: .6rem; flex-wrap: wrap; }
.stApp .st-key-kat label[data-baseweb="radio"] { background: var(--chip); border: 1px solid var(--garis);
  border-radius: 999px; padding: .55rem 1.15rem; margin: 0; cursor: pointer; }
.stApp .st-key-kat label[data-baseweb="radio"] > div:not(:has(p)) { display: none; }
.stApp .st-key-kat label[data-baseweb="radio"] p { color: var(--teks); font-size: 1rem; }
.stApp .st-key-kat label[data-baseweb="radio"]:has(input:checked) { background: var(--chip-aktif); }
.stApp .st-key-kat label[data-baseweb="radio"]:has(input:checked) p { color: var(--chip-aktif-teks); font-weight: 700; }

/* kartu */
.stApp [class*="st-key-kartu_"] { background: var(--kartu); border: 1px solid var(--garis);
  border-left: 7px solid var(--aksen); border-radius: 1.1rem; padding: 1.1rem 1.3rem 1.2rem 1.3rem; gap: .5rem;
  position: relative; }
.stApp .kat { color: var(--aksen); font-size: .9rem; font-weight: 700; }
.stApp .judul { font-size: 1.3rem; font-weight: 800; line-height: 1.3; margin: .15rem 0 .5rem 0; }
.stApp .info { color: var(--redup); font-size: .98rem; margin-bottom: .35rem; }
.stApp .baris { display: flex; justify-content: space-between; align-items: center; margin-top: .6rem; }
.stApp .harga { font-size: 1.2rem; font-weight: 800; }
.stApp .badge { padding: .2rem .8rem; border-radius: 999px; font-size: .88rem; font-weight: 700; }
.stApp .badge.tersedia { color: var(--hijau); background: var(--hijau-bg); }
.stApp .badge.dipinjam { color: var(--kuning); background: var(--kuning-bg); }
.stApp [class*="st-key-kartu_"] button { background: var(--aksen); border: 0; border-radius: .75rem;
  padding: .5rem 1.2rem; }
.stApp [class*="st-key-kartu_"] button p { color: var(--aksen-teks); font-weight: 700; }
.stApp [class*="st-key-kartu_"] button:disabled { opacity: .45; }

/* kartu buku bisa diklik: tombol transparan menutupi seluruh kartu, tombol Pinjam tetap di atasnya */
.stApp [class*="st-key-kartu_"]:has([class*="st-key-det_"]) { cursor: pointer; }
.stApp [class*="st-key-kartu_"]:has([class*="st-key-det_"]):hover { border-color: var(--aksen);
  background: var(--hover); }
.stApp [class*="st-key-det_"] { position: absolute; top: 0; left: 0; right: 0; bottom: 0; z-index: 1;
  width: 100%; margin: 0; }
.stApp [class*="st-key-det_"] .stButton, .stApp [class*="st-key-det_"] button { width: 100%; height: 100%; }
.stApp [class*="st-key-kartu_"] [class*="st-key-det_"] button { opacity: 0; cursor: pointer; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] { position: relative; z-index: 2; width: fit-content; }

/* banner pendaftaran berhasil */
.stApp .id-besar { background: var(--kartu); border: 1px solid var(--aksen); border-radius: 1rem;
  padding: 1rem 1.4rem; margin: .8rem 0; font-size: 1.2rem; }
.stApp .id-besar b { font-size: 2.4rem; color: var(--aksen); margin-left: .6rem; }

/* baris kelola buku (admin) */
.stApp .kolom-judul { color: var(--redup); font-size: .85rem; font-weight: 700; text-transform: uppercase; }
.stApp [class*="st-key-adm_"] { border-bottom: 1px solid var(--garis); padding: .3rem 0; }

/* tabel */
.stApp [data-testid="stTable"] table { border-collapse: collapse; width: 100%; }
.stApp [data-testid="stTable"] th { background: var(--chip); }
.stApp [data-testid="stTable"] th, .stApp [data-testid="stTable"] td { border: 1px solid var(--garis); }
</style>
"""


def suntik_css():
    p = PALET[st.session_state.tema]
    variabel = ":root {" + "".join(f"--{k}: {v};" for k, v in p.items()) + "}"
    st.markdown(CSS_DASAR + f"<style>{variabel}</style>", unsafe_allow_html=True)


# ============================ FUNGSI BANTU ============================
def tanggal_ke_datetime(d):
    return datetime.combine(d, time.min)


def tanggal_hari_ini():
    """Tanggal asli. Simulasi tanggal hanya dipakai di mode demo (kalau tidak, pengguna bisa
    memundurkan tanggal untuk menghindari denda atau memperpanjang buku yang sudah telat)."""
    if MODE_DEMO:
        return st.session_state.get("tgl_sim", date.today())
    return date.today()


def tampil_tabel(baris):
    df = pd.DataFrame(baris)
    df.index = range(1, len(df) + 1)
    st.table(df)


def judul_halaman(judul, sapa):
    st.markdown(f"# {judul}")
    st.markdown(f'<p class="sapa">{sapa}</p>', unsafe_allow_html=True)


def pengguna_sekarang():
    return pjm.pengguna_aktif if pjm.sudah_login() else None


def adalah_admin():
    p = pengguna_sekarang()
    return p is not None and p.is_admin


def pinjaman_aktif_saya():
    id_saya = pjm.pengguna_aktif.id_pengguna
    return [d for d in pjm.log_peminjaman.values() if d["id_pengguna"] == id_saya]


def wajib_pengunjung(pesan_tamu):
    """True jika pengguna adalah pengunjung yang sudah login; selain itu tampilkan info."""
    if not pjm.sudah_login():
        st.info(pesan_tamu)
        st.button("Ke halaman Masuk", on_click=ke_halaman, args=("Masuk",))
        return False
    if adalah_admin():
        st.info("Halaman ini hanya untuk pengunjung. Admin mengelola koleksi lewat menu Kelola Buku.")
        return False
    return True


# ---------- aksi tombol (callback: dijalankan sebelum halaman digambar ulang) ----------
# Tiap aksi memuat data terbaru, mengubahnya, lalu menyimpannya ke JSON.
def aksi_perpanjang(kode):
    with transaksi_sesi() as s:
        st.session_state.notif = s["peminjaman"].perpanjang_buku(
            kode, tanggal_ke_datetime(tanggal_hari_ini()))


def aksi_kembalikan(kode, hilang):
    with transaksi_sesi() as s:
        st.session_state.notif = s["peminjaman"].kembalikan_buku(
            kode, hilang, tanggal_ke_datetime(tanggal_hari_ini()))


def ganti_tema():
    st.session_state.tema = "terang" if st.session_state.tema == "gelap" else "gelap"


def ke_halaman(nama):
    st.session_state["nav_tamu"] = nama


def lanjut_masuk(id_pengguna):
    """Dari banner pendaftaran: buka halaman Masuk dengan kolom ID terisi."""
    st.session_state["nav_tamu"] = "Masuk"
    st.session_state["id_masuk"] = str(id_pengguna)
    st.session_state.pop("hasil_daftar", None)


def keluar():
    st.session_state.id_login = None
    st.session_state["nav_tamu"] = "Home"


# ============================ POPUP (DIALOG) ============================
def _info_buku(b):
    """Isi popup: detail dan deskripsi buku."""
    st.markdown(f"### {escape(b.judul)}")
    st.markdown(
        f"**Kategori:** {escape(b.kategori.label)}  \n"
        f"**Penulis:** {escape(koleksi.get_nama_penulis(b.id_penulis))}  \n"
        f"**Penerbit:** {escape(b.id_penerbit)}  \n"
        f"**ID Buku:** {escape(b.id_buku)}  \n"
        f"**Harga:** {b.harga_format}  \n"
        f"**Status:** {b.status}")
    st.markdown("**Deskripsi**")
    st.write(b.deskripsi)


@st.dialog("Detail buku")
def dialog_detail(kode):
    b = koleksi.cari_by_id_buku(kode)
    if b is None:
        st.error("Buku tidak ditemukan.")
        return
    _info_buku(b)
    if st.button("Tutup", use_container_width=True):
        st.rerun()


@st.dialog("Konfirmasi peminjaman")
def dialog_pinjam(kode):
    b = koleksi.cari_by_id_buku(kode)
    if b is None:
        st.error("Buku tidak ditemukan.")
        return
    _info_buku(b)
    batas = date.today() + timedelta(days=LAMA_PINJAM)
    st.warning(f"Apakah kamu yakin ingin meminjam buku ini? "
               f"Batas pengembalian: {batas:%Y-%m-%d} ({LAMA_PINJAM} hari).")
    ya, batal = st.columns(2)
    if ya.button("Ya, pinjam", type="primary", use_container_width=True):
        with transaksi_sesi() as s:
            st.session_state.notif = s["peminjaman"].pinjam_buku(
                kode, tanggal_ke_datetime(date.today()))
        st.rerun()
    if batal.button("Batal", use_container_width=True):
        st.rerun()


def _form_buku(kunci, b=None):
    """Isi form tambah/ubah buku. Mengembalikan (kirim, nilai-nilai)."""
    daftar_kat = list(Kategori)
    with st.form(kunci):
        judul = st.text_input("Judul", value=b.judul if b else "")
        kategori = st.selectbox("Kategori", daftar_kat, format_func=lambda k: k.label,
                                index=daftar_kat.index(b.kategori) if b else 0)
        penulis = st.text_input("Nama penulis",
                                value=koleksi.get_nama_penulis(b.id_penulis) if b else "")
        penerbit = st.text_input("ID penerbit", value=b.id_penerbit if b else "")
        harga = st.number_input("Harga (Rp)", min_value=0, step=1000,
                                value=b.harga if b else 50000)
        deskripsi = st.text_area("Deskripsi", value=b.deskripsi if b else "")
        kirim = st.form_submit_button("Simpan", type="primary")
    return kirim, (judul, penulis, penerbit, kategori, int(harga), deskripsi)


@st.dialog("Tambah buku")
def dialog_tambah():
    kirim, (judul, penulis, penerbit, kategori, harga, deskripsi) = _form_buku("form_tambah")
    if kirim:
        try:
            with transaksi_sesi() as s:
                b = s["perpus"].tambahBuku(s["peminjaman"].pengguna_aktif, judul, penulis,
                                           penerbit, kategori, harga, deskripsi)
        except PerpustakaanError as e:
            st.error(str(e))
        else:
            st.session_state.notif = (True, f"Buku \"{b.judul}\" ditambahkan ({b.id_buku}).")
            st.rerun()


@st.dialog("Ubah buku")
def dialog_edit(kode):
    b = koleksi.cari_by_id_buku(kode)
    if b is None:
        st.error("Buku tidak ditemukan.")
        return
    st.caption(f"ID Buku: {b.id_buku}")
    kirim, (judul, penulis, penerbit, kategori, harga, deskripsi) = _form_buku(f"form_edit_{kode}", b)
    if kirim:
        try:
            with transaksi_sesi() as s:
                s["perpus"].editBuku(s["peminjaman"].pengguna_aktif, kode, judul, penulis,
                                     penerbit, kategori, harga, deskripsi)
        except PerpustakaanError as e:
            st.error(str(e))
        else:
            st.session_state.notif = (True, f"Buku {kode} berhasil diubah.")
            st.rerun()


@st.dialog("Hapus buku")
def dialog_hapus(kode):
    b = koleksi.cari_by_id_buku(kode)
    if b is None:
        st.error("Buku tidak ditemukan.")
        return
    st.warning(f"Yakin ingin menghapus \"{b.judul}\" ({b.id_buku})? Tindakan ini tidak bisa dibatalkan.")
    ya, batal = st.columns(2)
    if ya.button("Ya, hapus", type="primary", use_container_width=True):
        try:
            with transaksi_sesi() as s:
                s["perpus"].hapusBuku(s["peminjaman"].pengguna_aktif, kode)
        except PerpustakaanError as e:
            st.error(str(e))
        else:
            st.session_state.notif = (True, f"Buku {kode} dihapus.")
            st.rerun()
    if batal.button("Batal", use_container_width=True):
        st.rerun()


# ============================ KARTU ============================
def kartu_buku(b):
    penulis = escape(koleksi.get_nama_penulis(b.id_penulis))
    kelas = "tersedia" if b.tersedia else "dipinjam"
    with st.container(key=f"kartu_{b.id_buku}"):
        # tombol transparan di atas seluruh kartu: klik kartu -> popup deskripsi
        if st.button("Lihat detail", key=f"det_{b.id_buku}"):
            dialog_detail(b.id_buku)
        st.markdown(
            f'<div class="kat">{escape(b.kategori.label)}</div>'
            f'<div class="judul">{escape(b.judul)}</div>'
            f'<div class="info">{penulis} · {escape(b.id_penerbit)}</div>'
            f'<div class="info">{escape(b.id_buku)}</div>'
            f'<div class="baris"><span class="harga">{b.harga_format}</span>'
            f'<span class="badge {kelas}">{b.status}</span></div>',
            unsafe_allow_html=True)
        if b.kategori == Kategori.MAJALAH:
            st.button("Baca di tempat", key=f"btn_{b.id_buku}", disabled=True)
        elif not b.tersedia:
            st.button(b.status, key=f"btn_{b.id_buku}", disabled=True)    # Dipinjam / Hilang
        elif adalah_admin():
            st.button("Pinjam", key=f"btn_{b.id_buku}", disabled=True,
                      help="Akun admin tidak dapat meminjam buku.")
        elif st.button("Pinjam", key=f"btn_{b.id_buku}"):
            if not pjm.sudah_login():
                st.toast(PESAN_BELUM_LOGIN, icon="⚠️")
            else:
                dialog_pinjam(b.id_buku)     # popup deskripsi + konfirmasi


def kartu_pinjaman(d):
    kode = d["id_buku"]
    with st.container(key=f"kartu_pjm_{kode}"):
        st.markdown(
            f'<div class="kat">{escape(d["id_peminjaman"])} · {escape(kode)}</div>'
            f'<div class="judul">{escape(d["judul"])}</div>'
            f'<div class="info">Dipinjam {d["tgl_pinjam"]:%Y-%m-%d} · '
            f'Jatuh tempo {d["jatuh_tempo"]:%Y-%m-%d} · '
            f'Diperpanjang {d["perpanjang"]}x</div>'
            f'<div class="baris"><span class="badge dipinjam">{d["status_peminjaman"].title()}</span></div>',
            unsafe_allow_html=True)
        k1, k2, k3, _ = st.columns([1.3, 1.3, 1.5, 5])
        k1.button("Perpanjang", key=f"prp_{kode}", on_click=aksi_perpanjang, args=(kode,))
        k2.button("Kembalikan", key=f"kmb_{kode}", on_click=aksi_kembalikan, args=(kode, False))
        k3.button("Lapor hilang", key=f"hlg_{kode}", on_click=aksi_kembalikan, args=(kode, True))


# ============================ HALAMAN ============================
def halaman_home():
    p = pengguna_sekarang()
    if p is None:
        sapa = "Halo! Masuk atau daftar dulu untuk meminjam. Klik buku untuk melihat deskripsinya."
    elif p.is_admin:
        sapa = f"Halo, {escape(p.nama)}. Kamu masuk sebagai admin; kelola koleksi lewat menu Kelola Buku."
    else:
        sapa = f"Halo, {escape(p.nama)}. Klik buku untuk melihat deskripsinya, lalu pinjam."
    judul_halaman("Katalog koleksi", sapa)

    kolom_cari, kolom_cek = st.columns([6, 1.5], vertical_alignment="center")
    q = kolom_cari.text_input("Cari", placeholder="Cari judul atau penulis",
                              label_visibility="collapsed", key="q")
    hanya_tersedia = kolom_cek.checkbox("Hanya yang tersedia", key="hanya_tersedia")

    # nilai opsi tetap ("Semua", "NOVEL", ...); jumlah buku hanya ada di label tampilan, supaya
    # pilihan tidak ter-reset ketika admin menambah/menghapus buku.
    def label_kategori(nilai):
        if nilai == "Semua":
            return "Semua"
        k = Kategori[nilai]
        return f"{k.label} ({len(koleksi.cari_by_kategori(k))})"

    pilih_kat = st.radio("Kategori", ["Semua"] + [k.name for k in Kategori], horizontal=True,
                         label_visibility="collapsed", key="kat", format_func=label_kategori)

    try:
        hasil = perpus.cariBuku(q, q) if q.strip() else koleksi.get_semua_buku()
        if pilih_kat != "Semua":
            id_cocok = {b.id_buku for b in perpus.filterKategori(Kategori[pilih_kat])}
            hasil = [b for b in hasil if b.id_buku in id_cocok]
    except PerpustakaanError as e:
        st.error(str(e))
        hasil = []
    if hanya_tersedia:
        hasil = [b for b in hasil if b.tersedia]

    if not hasil:
        st.info("Buku tidak ditemukan.")
        return
    for i in range(0, len(hasil), 3):
        kolom = st.columns(3, gap="medium")
        for k, b in zip(kolom, hasil[i:i + 3]):
            with k:
                kartu_buku(b)


def halaman_pinjaman():
    judul_halaman("Peminjaman", "Buku yang sedang kamu pinjam.")
    if not wajib_pengunjung("Masuk dulu untuk melihat pinjamanmu."):
        return
    if MODE_DEMO:
        st.date_input("Tanggal hari ini (mode demo: bisa diubah untuk simulasi denda)",
                      value=date.today(), key="tgl_sim")
    aktif = pinjaman_aktif_saya()
    if not aktif:
        st.info("Kamu tidak memiliki buku yang sedang dipinjam.")
        return
    st.caption("Perpanjangan 7 hari (maksimal 2x). Denda telat Rp 1.000/hari. "
               "Buku hilang diganti sebesar harga buku.")
    for d in aktif:
        kartu_pinjaman(d)


def halaman_riwayat():
    judul_halaman("Riwayat peminjaman", "Catatan peminjamanmu.")
    if not wajib_pengunjung("Masuk dulu untuk melihat riwayatmu."):
        return
    pengguna = pjm.pengguna_aktif
    st.subheader("Status peminjaman")
    status = pengguna.lihat_status_peminjaman()
    if status:
        tampil_tabel([{"ID": s["id"], "Judul": s["judul"], "Status": s["status"]} for s in status])
    else:
        st.info("Tidak ada peminjaman yang sedang berjalan.")
    st.subheader("Riwayat lengkap")
    riwayat = pengguna.lihat_riwayat_peminjaman()
    if riwayat:
        tampil_tabel([{
            "ID": r["id_peminjaman"], "Judul": r["judul"],
            "Tgl Pinjam": f"{r['tgl_pinjam']:%Y-%m-%d}",
            "Jatuh Tempo": f"{r['jatuh_tempo']:%Y-%m-%d}",
            "Diperpanjang": r["perpanjang"], "Status": r["status_peminjaman"],
            "Denda (Rp)": r["denda"],
        } for r in riwayat])
    else:
        st.info("Belum ada riwayat peminjaman.")


def halaman_masuk():
    judul_halaman("Masuk", "Masuk dengan ID dan password.")
    if pjm.sudah_login():
        st.info("Kamu sudah masuk.")
        return
    with st.form("form_login"):
        id_teks = st.text_input("ID Pengguna", key="id_masuk")
        password = st.text_input("Password", type="password")
        kirim = st.form_submit_button("Masuk", type="primary")
    if kirim:
        pesan_error, id_berhasil = None, None
        with transaksi() as s:       # percobaan gagal / akun terkunci ikut tersimpan
            pengguna = s["akun"].cari(id_teks)
            if pengguna is None:
                pesan_error = "ID tidak terdaftar (ID berupa angka)."
            else:
                try:
                    pengguna.login(password)
                    id_berhasil = pengguna.id_pengguna
                except PenggunaError as e:
                    pesan_error = str(e)
        if id_berhasil is not None:
            st.session_state.id_login = id_berhasil
            st.rerun()
        st.error(pesan_error)
    if MODE_DEMO:
        st.caption("Mode demo. Akun contoh: ID 1 (Budi) / rahasia123 · ID 2 (Siti) / passwordsiti · "
                   "ID 99 (Admin) / admin123")
    st.button("Belum punya akun? Daftar", on_click=ke_halaman, args=("Daftar",))


def halaman_daftar():
    judul_halaman("Daftar akun", "Buat akun pengunjung baru. ID dibuat otomatis.")
    if pjm.sudah_login():
        st.info("Kamu sudah masuk.")
        return

    hasil = st.session_state.get("hasil_daftar")
    if hasil:
        st.success(f"Pendaftaran berhasil! Akun atas nama {hasil['nama']} sudah dibuat.")
        st.markdown(f'<div class="id-besar">ID kamu:<b>{hasil["id"]}</b></div>',
                    unsafe_allow_html=True)
        st.caption("Catat ID ini. Untuk masuk, kamu cukup memakai ID dan password.")
        st.button("Lanjut ke halaman Masuk", type="primary", on_click=lanjut_masuk,
                  args=(hasil["id"],))
        return

    with st.form("form_daftar"):
        nama = st.text_input("Nama")
        password = st.text_input("Password (minimal 6 karakter)", type="password")
        konfirmasi = st.text_input("Ulangi password", type="password")
        kirim = st.form_submit_button("Daftar", type="primary")
    if kirim:
        try:
            with transaksi() as s:        # ID dibuat di dalam transaksi: tidak mungkin kembar
                pengguna = s["akun"].daftar(nama, password, konfirmasi)
                info = {"id": pengguna.id_pengguna, "nama": pengguna.nama}
        except PenggunaError as e:
            st.error(str(e))
        else:
            st.session_state.hasil_daftar = info
            st.rerun()
    st.button("Sudah punya akun? Masuk", on_click=ke_halaman, args=("Masuk",))


def halaman_kelola():
    judul_halaman("Kelola buku", "Tambah, ubah, atau hapus koleksi perpustakaan.")
    if not adalah_admin():
        st.error("Halaman ini hanya untuk admin.")
        return

    kolom_cari, kolom_tambah = st.columns([6, 1.6], vertical_alignment="center")
    q = kolom_cari.text_input("Cari buku", placeholder="Cari judul, penulis, atau ID buku",
                              label_visibility="collapsed", key="q_admin").strip().lower()
    if kolom_tambah.button("＋ Tambah buku", type="primary", use_container_width=True):
        dialog_tambah()

    semua = koleksi.get_semua_buku()
    if q:
        semua = [b for b in semua
                 if q in b.judul.lower() or q in b.id_buku.lower()
                 or q in koleksi.get_nama_penulis(b.id_penulis).lower()]
    if not semua:
        st.info("Buku tidak ditemukan.")
        return

    lebar = [1.2, 4, 2.3, 1.6, 1.3, 0.9, 0.9]
    for kol, teks in zip(st.columns(lebar), ["ID", "Judul", "Penulis", "Harga", "Status", "", ""]):
        kol.markdown(f'<span class="kolom-judul">{teks}</span>', unsafe_allow_html=True)
    for b in semua:
        with st.container(key=f"adm_{b.id_buku}"):
            c = st.columns(lebar, vertical_alignment="center")
            c[0].write(b.id_buku)
            c[1].write(b.judul)
            c[2].write(koleksi.get_nama_penulis(b.id_penulis))
            c[3].write(b.harga_format)
            c[4].write(b.status)
            if c[5].button("Edit", key=f"edt_{b.id_buku}"):
                dialog_edit(b.id_buku)
            if c[6].button("Hapus", key=f"del_{b.id_buku}", disabled=b.sedang_dipinjam,
                           help="Sedang dipinjam, tidak bisa dihapus" if b.sedang_dipinjam else None):
                dialog_hapus(b.id_buku)
    st.caption(f"Total: {len(semua)} buku")


# ============================ NAVBAR ============================
def daftar_menu():
    """Menu navbar sesuai role. Mengembalikan (kunci_role, {nama_menu: fungsi_halaman})."""
    if not pjm.sudah_login():
        return "tamu", {"Home": halaman_home, "Peminjaman": halaman_pinjaman,
                        "Riwayat Peminjaman": halaman_riwayat,
                        "Masuk": halaman_masuk, "Daftar": halaman_daftar}
    if adalah_admin():
        return "admin", {"Home": halaman_home, "Kelola Buku": halaman_kelola}
    return "pengunjung", {"Home": halaman_home, "Peminjaman": halaman_pinjaman,
                          "Riwayat Peminjaman": halaman_riwayat}


def navbar(kunci_role, menu):
    """Navbar di bagian atas setiap halaman. Mengembalikan nama halaman terpilih."""
    p = pengguna_sekarang()
    with st.container(key="navbar"):
        c_merek, c_menu, c_user = st.columns([2, 6, 3.2], vertical_alignment="center")
        c_merek.markdown('<div class="merek"><div class="logo">▢</div><span>Perpustakaan</span></div>',
                         unsafe_allow_html=True)
        with c_menu:
            pilihan = st.radio("Menu", list(menu), horizontal=True, key=f"nav_{kunci_role}",
                               label_visibility="collapsed")
        with c_user:
            if p is not None:
                kn, kt, kk = st.columns([2.2, 1, 1], vertical_alignment="center")
                kn.markdown(f'<div class="pengguna-nav"><b>{escape(p.nama)}</b>'
                            f'<span class="peran">{p.label_role}</span></div>',
                            unsafe_allow_html=True)
                kt.button("Tema", key="btn_tema", on_click=ganti_tema)
                kk.button("Keluar", key="btn_keluar", on_click=keluar)
            else:
                _, kt = st.columns([3, 1])
                kt.button("Tema", key="btn_tema", on_click=ganti_tema)
    return pilihan


# ============================ RAKIT HALAMAN ============================
suntik_css()
kunci_role, menu = daftar_menu()
halaman = navbar(kunci_role, menu)
if halaman != "Daftar":
    st.session_state.pop("hasil_daftar", None)     # banner ID hanya tampil di halaman Daftar

# pesan hasil aksi (pinjam, perpanjang, kembalikan, kelola buku)
notif = st.session_state.pop("notif", None)
if notif:
    berhasil, pesan = notif
    st.toast(pesan.replace("\n", "  \n"), icon="✅" if berhasil else "⚠️")

menu[halaman]()
