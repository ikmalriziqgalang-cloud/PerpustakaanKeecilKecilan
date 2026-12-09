"""Antarmuka web (Streamlit) untuk Sistem Peminjaman Perpustakaan "Litera".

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

import streamlit as st

from models.buku import Kategori
from models.peminjaman import PESAN_BELUM_LOGIN, LAMA_PINJAM
from models.penyimpanan import MODE_DEMO, muat_sistem, transaksi
from models.Pengguna import PenggunaError
from models.perpustakaan import PerpustakaanError

st.set_page_config(page_title="Litera — Perpustakaan Digital", page_icon="📖",
                   layout="wide", initial_sidebar_state="collapsed")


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


S = ambil_sistem()
koleksi, perpus, pjm, akun = S["koleksi"], S["perpus"], S["peminjaman"], S["akun"]


# ============================ TAMPILAN (CSS) ============================
CSS_DASAR = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800;900&display=swap');

html, body, .stApp { font-family: "Poppins", "Segoe UI", system-ui, sans-serif; }
.stApp *:not([data-testid="stIconMaterial"]),
div[data-testid="stDialog"] *:not([data-testid="stIconMaterial"]),
div[data-testid="stToast"] *:not([data-testid="stIconMaterial"]) {
  font-family: "Poppins", "Segoe UI", system-ui, sans-serif !important; }
[data-testid="stIconMaterial"] { font-family: "Material Symbols Rounded" !important; }
.stApp, [data-testid="stAppViewContainer"] {
  background: linear-gradient(180deg, #4a63f0 0%, #6f83f5 18%, #a4b2f8 38%,
              #d9dffb 56%, #eef1f8 74%, #f4f5f7 100%);
  background-attachment: fixed;
  background-repeat: no-repeat;
  background-size: cover;
  min-height: 100vh;
}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
footer { visibility: hidden; }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 1.1rem; max-width: 1250px; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li,
.stApp td, .stApp th, .stApp label { color: #0b1145; }

/* ---------- navbar ---------- */
.stApp .st-key-navbar { background: transparent; border: 0; padding: .2rem 0 0; margin-bottom: 1.2rem; }
.stApp .merek { display: flex; align-items: baseline; gap: 1.2rem; }
.stApp .merek-nama { font-size: 2rem; font-weight: 700; color: #ffffff; letter-spacing: .3px; }
.stApp .merek-user { font-size: 1.55rem; font-style: italic; color: #ffffff; font-weight: 400; }
.stApp [class*="st-key-navlink_"] button {
  background: transparent !important; border: 0 !important; box-shadow: none !important;
  padding: .15rem .1rem !important; }
.stApp [class*="st-key-navlink_"] button p {
  color: #e8ecff !important; font-size: 1.02rem; font-weight: 500;
  -webkit-text-stroke: 0; text-shadow: none; }
.stApp [class*="st-key-navlink_"] button:hover:not(:disabled) { background: transparent !important; }
/* bold semu: menebalkan teks tanpa mengubah lebar, jadi teks lain tidak bergeser */
.stApp [class*="st-key-navlink_"] button:hover:not(:disabled) p {
  color: #ffffff !important; -webkit-text-stroke: .5px currentColor;
  text-shadow: 0 0 .4px currentColor; }
.stApp [class*="st-key-navlink_"][class*="_aktif"] button {
  opacity: 1 !important; background: transparent !important; border: 0 !important;
  cursor: default !important; }
.stApp [class*="st-key-navlink_"][class*="_aktif"] button p {
  color: #ffffff !important; -webkit-text-stroke: .5px currentColor;
  text-shadow: 0 0 .4px currentColor; }

/* ---------- efek hover tombol ---------- */
.stApp button, div[data-testid="stDialog"] button {
  transition: transform .15s ease, filter .15s ease, background-color .15s ease;
  transform-origin: center; }
.stApp button:hover:not(:disabled),
div[data-testid="stDialog"] button:hover:not(:disabled) {
  filter: brightness(.9); transform: scale(1.035); }
.stApp [class*="st-key-det_"] button:hover { transform: none; filter: none; }
.stApp [class*="st-key-navlink_"] button:hover { transform: none; filter: none; }

/* ---------- hero ---------- */
.stApp .hero { text-align: center; margin: 2.2rem 0 2.4rem; }
.stApp .hero-judul {
  font-size: clamp(2.3rem, 4.6vw, 4rem); font-weight: 800; letter-spacing: -1.5px; line-height: 1.05; }
.stApp .hero-putih { color: #eef2ff; text-shadow: 0 4px 18px rgba(18, 30, 90, .18); }
.stApp .hero-miring {
  font-style: italic;
  background: linear-gradient(90deg, #a9b8ff 0%, #4b64ee 55%, #2440d8 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent; }
.stApp .hero-navy { color: #0b1145; }
.stApp .hero-nama {
  font-size: clamp(1.9rem, 3.8vw, 3.1rem); font-weight: 800; color: #0b1145;
  margin-top: .1rem; letter-spacing: -1px; }

/* ---------- judul halaman dalam ---------- */
.stApp .judul-halaman {
  font-size: clamp(2.4rem, 4.5vw, 3.6rem); font-weight: 800; color: #0b1145;
  margin: 1.6rem 0 .2rem; letter-spacing: -1.5px; }
.stApp .sapa-halaman { font-size: .95rem; color: #0b1145; margin: 0 0 1.2rem; }

/* ---------- katalog ---------- */
.stApp .katalog-kepala { display: flex; align-items: baseline; gap: 2rem; margin: 1.2rem 0 .8rem; flex-wrap: wrap; }
.stApp .katalog-kepala h2 { font-size: 1.6rem; font-weight: 800; margin: 0; color: #0b1145; }
.stApp .katalog-kepala p { margin: 0; font-size: .92rem; color: #1b2145; }
.stApp .st-key-cari { margin-bottom: 1.3rem; }
.stApp .st-key-cari [data-baseweb="input"] {
  background: #ffffff; border: 0; border-radius: 16px; box-shadow: 0 8px 24px rgba(25, 40, 120, .10); }
.stApp .st-key-cari input { background: transparent; color: #0b1145; padding: .95rem 1.2rem; font-size: .95rem; }
.stApp .st-key-cari input::placeholder { color: #8a90a8; }

/* ---------- cover buku ---------- */
.stApp .cover {
  position: relative;
  background: linear-gradient(160deg, #5566ee 0%, #8d9af6 48%, #d7dcfc 100%);
  border-radius: 12px; min-height: 185px; display: flex; align-items: center;
  justify-content: center; padding: 1.2rem; overflow: hidden; }
.stApp .cover:has(.cover-meta) { padding-bottom: 2.8rem; }
.stApp .cover span {
  display: block; max-width: 88%;
  color: #0b1145; font-weight: 900; font-size: clamp(1.3rem, 2.2vw, 2.4rem);
  line-height: .95; text-align: center; letter-spacing: -1px; word-break: break-word; }
.stApp .cover .cover-meta {
  position: absolute; left: 18px; right: 18px; bottom: 14px; text-align: left;
  font-size: .84rem; font-weight: 700; color: #0b1145; }
.stApp .cover-sedang span { font-size: clamp(1.05rem, 1.8vw, 1.8rem); }
.stApp .cover-panjang span { font-size: clamp(.95rem, 1.4vw, 1.4rem); }
.stApp .cover-mini span { font-size: clamp(.85rem, 1.2vw, 1.2rem); }
.stApp .cover-dialog { min-height: 210px; margin-bottom: .6rem; }
.stApp .cover-dialog span { font-size: clamp(1.6rem, 3vw, 2.4rem); }

/* ---------- kartu ---------- */
.stApp [class*="st-key-kartu_"] {
  background: #ffffff; border: 0; border-radius: 18px; padding: 12px 12px 14px;
  box-shadow: 0 12px 28px rgba(20, 35, 110, .14); gap: .3rem; position: relative; }
.stApp [class*="st-key-kartu_"]:not([class*="st-key-kartu_pjm_"]) {
  border-radius: 14px; padding: 10px 10px 18px; gap: .2rem; }
.stApp [class*="st-key-kartu_"]:has([class*="st-key-det_"]) { cursor: pointer; }
.stApp [class*="st-key-kartu_"]:not([class*="st-key-kartu_pjm_"]) .cover {
  aspect-ratio: 1.55 / 1; min-height: 0; border-radius: 12px; }
.stApp [class*="st-key-kartu_"]:not([class*="st-key-kartu_pjm_"]) .cover span {
  max-width: 90%; font-size: clamp(1rem, 3.5vw, 2rem); line-height: .92;
  letter-spacing: -1.5px; word-break: normal; overflow-wrap: break-word; }
.stApp .meta-kat {
  font-size: .82rem; font-weight: 700; color: #0b1145;
  margin: 1.3rem 18px 0; }
.stApp .meta-harga {
  font-size: 2.6rem; font-weight: 900; color: #0b1145; letter-spacing: -.5px;
  line-height: 1; margin: .15rem 18px .2rem; }
.stApp .meta-harga .rp { font-size: .6em; font-weight: 900; letter-spacing: 0; }
.stApp [class*="st-key-aksi_"] { padding: 0 18px; margin-top: .9rem; gap: .7rem !important; }
.stApp .badge {
  display: inline-block; width: auto; text-align: center; padding: .38rem .95rem;
  border-radius: 7px; font-size: .78rem; font-weight: 700; }
.stApp .badge.tersedia { background: #8ff0a4; color: #0b5c22; }
.stApp .badge.tidak { background: #ff9aa2; color: #7a0d16; }

/* tombol transparan penutup kartu + tombol pinjam */
.stApp [class*="st-key-det_"] { position: absolute; inset: 0; z-index: 1; width: 100%; margin: 0; }
.stApp [class*="st-key-det_"] .stButton, .stApp [class*="st-key-det_"] button { width: 100%; height: 100%; }
.stApp [class*="st-key-kartu_"] [class*="st-key-det_"] button {
  opacity: 0; background: transparent; border: 0; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] { position: relative; z-index: 2; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] button {
  background: #8fa6f5; border: 0; border-radius: 8px; width: auto; min-width: 142px;
  padding: .48rem 1.4rem; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] button p {
  color: #ffffff; font-weight: 700; font-size: .88rem; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] button:disabled {
  background: #a9b8f7; opacity: 1; }
.stApp [class*="st-key-kartu_"] [class*="st-key-btn_"] button:disabled p { color: #ffffff; }

/* ---------- kartu peminjaman ---------- */
.stApp [class*="st-key-kartu_pjm_"] {
  border-radius: 16px; padding: 12px 12px 16px; gap: .25rem; }
.stApp [class*="st-key-kartu_pjm_"] .cover {
  aspect-ratio: 1.76 / 1; min-height: 0; border-radius: 10px; }
.stApp [class*="st-key-kartu_pjm_"] .cover span {
  max-width: 90%; font-size: clamp(1rem, 3.5vw, 2rem); line-height: .92;
  letter-spacing: -1.5px; word-break: normal; overflow-wrap: break-word; }
.stApp .pjm-id {
  font-size: .9rem; font-weight: 700; color: #0b1145;
  margin: .95rem 18px .15rem; }
.stApp .pjm-info {
  font-size: .76rem; color: #161d3d; font-weight: 600;
  line-height: 1.45; margin: 0 18px; }
.stApp [class*="st-key-aksi_pjm_"] { padding: 0 18px; margin-top: .85rem; }
.stApp [class*="st-key-aksi_pjm_"] [data-testid="stHorizontalBlock"] {
  gap: .5rem !important; }
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-prp_"] button,
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-kmb_"] button,
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-hlg_"] button {
  background: #8fa6f5; border: 0; border-radius: 8px; width: 100%;
  padding: .45rem .2rem; }
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-prp_"] button p,
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-kmb_"] button p,
.stApp [class*="st-key-kartu_pjm_"] [class*="st-key-hlg_"] button p {
  color: #ffffff; font-size: .7rem; font-weight: 600; white-space: nowrap; }

/* ---------- panel form (Masuk / Daftar) ---------- */
.stApp [class*="st-key-panel_masuk"], .stApp [class*="st-key-panel_daftar"] {
  background: #ffffff; border-radius: 26px; padding: 2rem 2.6rem 2.2rem;
  max-width: 720px; margin: 1.8rem auto 2.2rem; box-shadow: 0 22px 55px rgba(20, 35, 110, .22);
  gap: .6rem; }
.stApp .form-judul {
  text-align: center; font-size: clamp(2.4rem, 4vw, 3.2rem); font-weight: 800;
  color: #0b1145; margin: .4rem 0 1.6rem; letter-spacing: -1px; }
.stApp .form-judul .aksen { font-weight: 900; }
.stApp [class*="st-key-panel_masuk"] [data-baseweb="input"],
.stApp [class*="st-key-panel_daftar"] [data-baseweb="input"] {
  background: #ffffff; border: 2px solid #3358f4; border-radius: 12px; }
.stApp [class*="st-key-panel_masuk"] input,
.stApp [class*="st-key-panel_daftar"] input {
  background: transparent; color: #0b1145; padding: .7rem .9rem; }
.stApp [class*="st-key-panel_masuk"] [data-testid="stWidgetLabel"] p,
.stApp [class*="st-key-panel_daftar"] [data-testid="stWidgetLabel"] p {
  color: #2447e0; font-weight: 600; font-size: .9rem; }
.stApp [class*="st-key-panel_masuk"] [data-testid="stFormSubmitButton"] button,
.stApp [class*="st-key-panel_daftar"] [data-testid="stFormSubmitButton"] button,
.stApp [class*="st-key-panel_masuk"] button[kind="primaryFormSubmit"],
.stApp [class*="st-key-panel_daftar"] button[kind="primaryFormSubmit"] {
  background: #8fa6f5; border: 0; border-radius: 10px; padding: .55rem 1rem; }
.stApp [class*="st-key-panel_masuk"] [data-testid="stFormSubmitButton"] button p,
.stApp [class*="st-key-panel_daftar"] [data-testid="stFormSubmitButton"] button p,
.stApp [class*="st-key-panel_masuk"] button[kind="primaryFormSubmit"] p,
.stApp [class*="st-key-panel_daftar"] button[kind="primaryFormSubmit"] p {
  color: #ffffff; font-weight: 700; }
.stApp .bantuan { color: #e23b3b; font-size: .72rem; margin: -.35rem 0 .6rem .2rem; }
.stApp .bantuan-tengah { text-align: center; color: #4a5070; font-size: .72rem; margin: -.1rem 0 .8rem; }
.stApp .atau { text-align: center; color: #6a6f88; font-size: .8rem; margin: .55rem 0 .45rem; }
.stApp [class*="st-key-tautan_"] button {
  background: #2b2d33; border: 0; border-radius: 10px; width: 100%; padding: .55rem 1rem; }
.stApp [class*="st-key-tautan_"] button p { color: #ffffff; font-weight: 700; font-size: .9rem; }
.stApp [class*="st-key-lanjut_masuk"] button {
  background: #8fa6f5; border: 0; border-radius: 10px; width: 100%; }
.stApp [class*="st-key-lanjut_masuk"] button p { color: #ffffff; font-weight: 700; }
.stApp .kotak-id {
  border: 2px solid #3358f4; border-radius: 12px; padding: .8rem 1rem; text-align: center;
  font-size: 1.5rem; color: #0b1145; margin: .6rem 0 .4rem; }
.stApp .kotak-id span { font-size: 1.5rem; }
.stApp .kotak-id b { font-size: 2.1rem; font-style: italic; margin-left: .4rem; }
.stApp .kotak-sukses {
  background: #b8f5c1; border: 1px solid #7ed88c; color: #1d6b2c; border-radius: 8px;
  padding: .7rem .9rem; text-align: center; font-size: .82rem; margin: .4rem 0 1rem; }

/* ---------- tabel kartu (riwayat) ---------- */
.stApp .tbl-kartu {
  background: rgba(255, 255, 255, .55); border: 1px solid rgba(255, 255, 255, .85);
  border-radius: 24px; padding: 1.2rem 1.5rem 1.4rem; margin-bottom: 1.3rem;
  box-shadow: 0 10px 30px rgba(20, 35, 110, .08); }
.stApp .tbl-kartu h3 { font-size: 1.9rem; font-weight: 800; color: #0b1145; margin: 0 0 .9rem; }
.stApp .tbl-head { display: grid; gap: .55rem; margin-bottom: .55rem; }
.stApp .tbl-pill {
  background: #dfe5f7; border-radius: 10px; padding: .5rem .6rem; font-size: .82rem;
  color: #0b1145; text-align: center; }
.stApp .tbl-row {
  display: grid; gap: .55rem; background: #ffffff; border-radius: 12px;
  padding: .8rem .7rem; margin-bottom: .5rem; align-items: center; }
.stApp .tbl-row span { font-size: .82rem; color: #20264a; }

/* ---------- kelola buku (admin) ---------- */
.stApp .st-key-kelola_cari { margin-bottom: 1rem; }
.stApp .st-key-kelola_cari [data-baseweb="input"] {
  background: #ffffff; border: 0; border-radius: 12px; box-shadow: 0 6px 18px rgba(25, 40, 120, .08); }
.stApp .st-key-kelola_cari input { background: transparent; color: #0b1145; padding: .7rem .9rem; }
.stApp [class*="st-key-btn_tambah"] button {
  background: #3f63f5; border: 0; border-radius: 10px; width: 100%; }
.stApp [class*="st-key-btn_tambah"] button p { color: #ffffff; font-weight: 700; }
.stApp [class*="st-key-tabel_admin"] {
  background: rgba(255, 255, 255, .5); border: 1px solid rgba(255, 255, 255, .85);
  border-radius: 22px; padding: 1rem 1.2rem 1.2rem; }
.stApp .kolom-judul {
  display: block; background: #dfe5f7; border-radius: 10px; padding: .5rem .4rem;
  font-size: .78rem; font-weight: 600; color: #0b1145; text-align: center; }
.stApp [class*="st-key-adm_"] {
  background: #ffffff; border-radius: 12px; padding: .45rem .6rem; margin-bottom: .45rem; }
.stApp [class*="st-key-adm_"] button {
  background: #ffffff; border: 1px solid #dfe3ee; border-radius: 9px;
  width: 100%; padding: .3rem .5rem; }
.stApp [class*="st-key-adm_"] button p { color: #0b1145; font-weight: 600; font-size: .8rem; }
.stApp [class*="st-key-adm_"] button:disabled { opacity: .5; }

/* ---------- dialog (popup) ---------- */
.stApp div[data-testid="stDialog"] div[role="dialog"] { background: #ffffff; border-radius: 18px; }
.stApp .dialog-judul { font-size: 1.7rem; font-weight: 800; color: #0b1145; margin: .2rem 0 .5rem; }
.stApp .detail { margin: .2rem 0 .6rem; }
.stApp .detail > div {
  display: grid; grid-template-columns: 105px 1fr; font-size: .88rem;
  color: #0b1145; line-height: 1.5; }
.stApp .detail > div span:first-child { font-weight: 700; }
.stApp .dialog-label { font-weight: 700; font-size: .9rem; margin-top: .3rem; }
.stApp .kotak-kuning {
  background: #fdf3b4; border-radius: 8px; padding: .8rem 1rem; color: #9a7b12;
  font-size: .88rem; line-height: 1.45; margin: .6rem 0 .8rem; }
.stApp div[data-testid="stDialog"] button[kind="primary"] {
  background: #8fa6f5; border: 0; border-radius: 10px; }
.stApp div[data-testid="stDialog"] button[kind="secondary"] {
  background: #2b2d33; border: 0; border-radius: 10px; }
.stApp div[data-testid="stDialog"] button[kind="secondary"] p { color: #ffffff; }
</style>
"""


def suntik_css():
    st.markdown(CSS_DASAR, unsafe_allow_html=True)


# ============================ FUNGSI BANTU ============================
def tanggal_ke_datetime(d):
    return datetime.combine(d, time.min)


def tanggal_hari_ini():
    """Tanggal asli. Simulasi tanggal hanya dipakai di mode demo (kalau tidak, pengguna bisa
    memundurkan tanggal untuk menghindari denda atau memperpanjang buku yang sudah telat)."""
    if MODE_DEMO:
        return st.session_state.get("tgl_sim", date.today())
    return date.today()


def judul_halaman(judul, sapa=None):
    st.markdown(f'<h1 class="judul-halaman">{escape(judul)}</h1>', unsafe_allow_html=True)
    if sapa:
        st.markdown(f'<p class="sapa-halaman">{escape(sapa)}</p>', unsafe_allow_html=True)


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
        st.button("Ke halaman Masuk", key="ke_masuk", on_click=ke_halaman, args=("Masuk",))
        return False
    if adalah_admin():
        st.info("Halaman ini hanya untuk pengunjung. Admin mengelola koleksi lewat menu Kelola buku.")
        return False
    return True


def _cover_judul(judul, kelas="", meta=""):
    panjang = len(judul)
    kata_terpanjang = max((len(k) for k in judul.split()), default=0)
    if panjang > 34 or kata_terpanjang >= 11:
        kelas = f"{kelas} cover-mini".strip()
    elif panjang > 24 or kata_terpanjang >= 9:
        kelas = f"{kelas} cover-panjang".strip()
    elif panjang > 14 or kata_terpanjang >= 7:
        kelas = f"{kelas} cover-sedang".strip()
    isi_meta = f'<div class="cover-meta">{meta}</div>' if meta else ""
    return f'<div class="cover {kelas}"><span>{escape(judul)}</span>{isi_meta}</div>'


def _cover_html(b, kelas=""):
    penulis = escape(koleksi.get_nama_penulis(b.id_penulis))
    return _cover_judul(b.judul, kelas, f"{penulis} / {escape(b.id_penerbit)}")


def _badge_status(b):
    if b.tersedia:
        return '<span class="badge tersedia">Tersedia</span>'
    return '<span class="badge tidak">Tidak Tersedia</span>'


def tabel_kartu(judul, header, baris, lebar):
    """Tabel bergaya kartu: header berbentuk pill, baris putih membulat."""
    kolom = " ".join(f"{x}fr" for x in lebar)
    kepala = "".join(f'<span class="tbl-pill">{escape(str(h))}</span>' for h in header)
    isi = ""
    for row in baris:
        sel = "".join(f"<span>{escape(str(v))}</span>" for v in row)
        isi += f'<div class="tbl-row" style="grid-template-columns:{kolom}">{sel}</div>'
    st.markdown(
        f'<div class="tbl-kartu"><h3>{escape(judul)}</h3>'
        f'<div class="tbl-head" style="grid-template-columns:{kolom}">{kepala}</div>'
        f'{isi}</div>',
        unsafe_allow_html=True)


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


KUNCI_HALAMAN = {"tamu": "halaman_tamu", "pengunjung": "halaman_pengunjung",
                 "admin": "halaman_admin"}


def halaman_terpilih(kunci_role, menu):
    kunci = KUNCI_HALAMAN[kunci_role]
    if st.session_state.get(kunci) not in menu:
        st.session_state[kunci] = "Home"
    return st.session_state[kunci]


def pindah_halaman(kunci_role, nama):
    st.session_state[KUNCI_HALAMAN[kunci_role]] = nama


def ke_halaman(nama):
    st.session_state[KUNCI_HALAMAN["tamu"]] = nama


def lanjut_masuk(id_pengguna):
    """Dari banner pendaftaran: buka halaman Masuk dengan kolom ID terisi."""
    st.session_state[KUNCI_HALAMAN["tamu"]] = "Masuk"
    st.session_state["id_masuk"] = str(id_pengguna)
    st.session_state.pop("hasil_daftar", None)


def keluar():
    st.session_state.id_login = None
    for kunci in KUNCI_HALAMAN.values():
        st.session_state[kunci] = "Home"


# ============================ POPUP (DIALOG) ============================
@st.dialog("Detail buku", width="large")
def dialog_buku(kode):
    b = koleksi.cari_by_id_buku(kode)
    if b is None:
        st.error("Buku tidak ditemukan.")
        return

    p = pengguna_sekarang()
    boleh_pinjam = (p is not None and not p.is_admin and b.tersedia
                    and b.kategori != Kategori.MAJALAH)

    st.markdown(_cover_html(b, "cover-dialog"), unsafe_allow_html=True)
    judul = "Konfirmasi Peminjaman" if boleh_pinjam else "Detail buku"
    st.markdown(f'<h3 class="dialog-judul">{judul}</h3>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="detail">'
        f'<div><span>Kategori</span><span>: {escape(b.kategori.label)}</span></div>'
        f'<div><span>Penulis</span><span>: {escape(koleksi.get_nama_penulis(b.id_penulis))}</span></div>'
        f'<div><span>Penerbit</span><span>: {escape(b.id_penerbit)}</span></div>'
        f'<div><span>ID Buku</span><span>: {escape(b.id_buku)}</span></div>'
        f'<div><span>Harga</span><span>: {b.harga_format}</span></div>'
        f'<div><span>Status</span><span>: {escape(b.status)}</span></div>'
        f'</div>',
        unsafe_allow_html=True)
    st.markdown('<div class="dialog-label">Deskripsi</div>', unsafe_allow_html=True)
    st.write(b.deskripsi)

    if boleh_pinjam:
        batas = date.today() + timedelta(days=LAMA_PINJAM)
        st.markdown(
            f'<div class="kotak-kuning">Apakah kamu yakin ingin meminjam buku ini?<br>'
            f'Batas pengembalian: {batas:%Y-%m-%d} ({LAMA_PINJAM} hari).</div>',
            unsafe_allow_html=True)
        ya, batal = st.columns(2)
        if ya.button("Ya, pinjam", type="primary", use_container_width=True):
            with transaksi_sesi() as s:
                st.session_state.notif = s["peminjaman"].pinjam_buku(
                    kode, tanggal_ke_datetime(date.today()))
            st.rerun()
        if batal.button("Batal", use_container_width=True):
            st.rerun()
        return

    if p is None:
        st.info("Masuk atau daftar dulu untuk meminjam buku ini.")
    elif p.is_admin:
        st.info("Akun admin tidak dapat meminjam buku.")
    elif b.kategori == Kategori.MAJALAH:
        st.info("Majalah hanya boleh dibaca di tempat.")
    elif not b.tersedia:
        st.info(f"Buku sedang {b.status.lower()}.")
    if st.button("Tutup", use_container_width=True):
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
    harga = f"{b.harga:,}".replace(",", ".")
    with st.container(key=f"kartu_{b.id_buku}"):
        # tombol transparan di atas seluruh kartu: klik kartu -> popup deskripsi/peminjaman
        if st.button("Lihat detail", key=f"det_{b.id_buku}"):
            dialog_buku(b.id_buku)
        st.markdown(_cover_html(b), unsafe_allow_html=True)
        st.markdown(
            f'<div class="meta-kat">{escape(b.kategori.label)} / '
            f'{escape(b.id_buku.replace("-", " - "))}</div>'
            f'<div class="meta-harga"><span class="rp">RP</span>{harga}</div>',
            unsafe_allow_html=True)
        with st.container(horizontal=True, key=f"aksi_{b.id_buku}",
                          gap="small", vertical_alignment="center"):
            if b.kategori == Kategori.MAJALAH:
                st.button("Baca di tempat", key=f"btn_{b.id_buku}", disabled=True)
            elif not b.tersedia or adalah_admin():
                st.button("Pinjam", key=f"btn_{b.id_buku}", disabled=True)
            elif st.button("Pinjam", key=f"btn_{b.id_buku}"):
                if not pjm.sudah_login():
                    st.toast(PESAN_BELUM_LOGIN, icon="⚠️")
                else:
                    dialog_buku(b.id_buku)
            st.markdown(_badge_status(b), unsafe_allow_html=True)


def kartu_pinjaman(d):
    kode = d["id_buku"]
    with st.container(key=f"kartu_pjm_{kode}"):
        st.markdown(_cover_judul(d["judul"]), unsafe_allow_html=True)
        st.markdown(
            f'<div class="pjm-id">{escape(d["id_peminjaman"])} | {escape(kode)}</div>'
            f'<div class="pjm-info">Dipinjam {d["tgl_pinjam"]:%Y-%m-%d}</div>'
            f'<div class="pjm-info">Jatuh tempo {d["jatuh_tempo"]:%Y-%m-%d}</div>'
            f'<div class="pjm-info">Diperpanjang {d["perpanjang"]}x</div>',
            unsafe_allow_html=True)
        with st.container(key=f"aksi_pjm_{kode}"):
            k1, k2, k3 = st.columns(3)
            k1.button("Perpanjang", key=f"prp_{kode}", use_container_width=True,
                      on_click=aksi_perpanjang, args=(kode,))
            k2.button("Kembalikan", key=f"kmb_{kode}", use_container_width=True,
                      on_click=aksi_kembalikan, args=(kode, False))
            k3.button("Lapor Kehilangan", key=f"hlg_{kode}", use_container_width=True,
                      on_click=aksi_kembalikan, args=(kode, True))


# ============================ HALAMAN ============================
def halaman_home():
    p = pengguna_sekarang()
    nama = f'<div class="hero-nama">{escape(p.nama)}</div>' if p is not None else ""
    st.markdown(
        f'<div class="hero"><div class="hero-judul">'
        f'<span class="hero-putih">Selamat</span> '
        f'<span class="hero-miring">Datang</span> '
        f'<span class="hero-navy">di Litera</span></div>{nama}</div>',
        unsafe_allow_html=True)

    if p is None:
        sapa = ('<p>Masuk atau daftar dulu untuk meminjam. '
                'Klik buku untuk melihat deskripsinya.</p>')
    else:
        sapa = ""
    st.markdown(f'<div class="katalog-kepala"><h2>Katalog Koleksi</h2>{sapa}</div>',
                unsafe_allow_html=True)

    with st.container(key="cari"):
        q = st.text_input("Cari", placeholder="Cari Judul atau Penulis",
                          label_visibility="collapsed", key="q")

    try:
        hasil = perpus.cariBuku(q, q) if q.strip() else koleksi.get_semua_buku()
    except PerpustakaanError as e:
        st.error(str(e))
        hasil = []

    if not hasil:
        st.info("Buku tidak ditemukan.")
        return
    for i in range(0, len(hasil), 3):
        kolom = st.columns(3, gap="medium")
        for k, b in zip(kolom, hasil[i:i + 3]):
            with k:
                kartu_buku(b)


def halaman_pinjaman():
    judul_halaman("Peminjaman")
    if not wajib_pengunjung("Masuk dulu untuk melihat pinjamanmu."):
        return
    if MODE_DEMO:
        st.date_input("Tanggal hari ini (mode demo: bisa diubah untuk simulasi denda)",
                      value=date.today(), key="tgl_sim")
    aktif = pinjaman_aktif_saya()
    if not aktif:
        st.markdown('<p class="sapa-halaman">*Tidak ada buku yang sedang dipinjam</p>',
                    unsafe_allow_html=True)
        return
    st.markdown(
        '<p class="sapa-halaman">Perpanjangan 7 hari (maksimal 2x). Denda telat Rp 1.000/hari. '
        'Buku hilang diganti sebesar harga buku.</p>',
        unsafe_allow_html=True)
    for i in range(0, len(aktif), 3):
        kolom = st.columns(3, gap="medium")
        for k, d in zip(kolom, aktif[i:i + 3]):
            with k:
                kartu_pinjaman(d)


def halaman_riwayat():
    judul_halaman("Riwayat Peminjaman", "Catatan peminjamanmu.")
    if not wajib_pengunjung("Masuk dulu untuk melihat riwayatmu."):
        return
    pengguna = pjm.pengguna_aktif

    status = pengguna.lihat_status_peminjaman()
    if status:
        tabel_kartu(
            "Status Peminjaman", ["ID", "Judul Buku", "Status"],
            [[s["id"], s["judul"], s["status"].title()] for s in status],
            [1.2, 2.2, 1.2])
    else:
        st.info("Tidak ada peminjaman yang sedang berjalan.")

    riwayat = pengguna.lihat_riwayat_peminjaman()
    if riwayat:
        tabel_kartu(
            "Riwayat lengkap",
            ["ID", "Judul Buku", "Tgl Pinjam", "Jatuh Tempo", "Diperpanjang", "Status", "Denda(Rp)"],
            [[r["id_peminjaman"], r["judul"], f"{r['tgl_pinjam']:%Y-%m-%d}",
              f"{r['jatuh_tempo']:%Y-%m-%d}", r["perpanjang"],
              r["status_peminjaman"].title(), r["denda"]] for r in riwayat],
            [1, 1.8, 1, 1, .8, 1, .8])
    else:
        st.info("Belum ada riwayat peminjaman.")


def halaman_masuk():
    if pjm.sudah_login():
        with st.container(key="panel_masuk"):
            st.markdown('<h2 class="form-judul">Masuk</h2>', unsafe_allow_html=True)
            st.info("Kamu sudah masuk.")
        return

    with st.container(key="panel_masuk"):
        st.markdown('<h2 class="form-judul">Masuk</h2>', unsafe_allow_html=True)
        with st.form("form_login"):
            id_teks = st.text_input("ID Pengguna", key="id_masuk")
            password = st.text_input("Password", type="password")
            kirim = st.form_submit_button("Masuk", type="primary", use_container_width=True)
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
                st.session_state[KUNCI_HALAMAN["pengunjung"]] = "Home"
                st.session_state[KUNCI_HALAMAN["admin"]] = "Home"
                st.rerun()
            st.error(pesan_error)
        st.markdown('<div class="atau">Atau</div>', unsafe_allow_html=True)
        st.button("Belum punya akun? Daftar", key="tautan_daftar", use_container_width=True,
                  on_click=ke_halaman, args=("Daftar",))
        if MODE_DEMO:
            st.caption("Mode demo. Akun contoh: ID 1 (Budi) / rahasia123 · ID 2 (Siti) / passwordsiti · "
                       "ID 99 (Admin) / admin123")


def halaman_daftar():
    if pjm.sudah_login():
        with st.container(key="panel_daftar"):
            st.markdown('<h2 class="form-judul">Daftar <span class="aksen">Akun</span></h2>',
                        unsafe_allow_html=True)
            st.info("Kamu sudah masuk.")
        return

    hasil = st.session_state.get("hasil_daftar")
    with st.container(key="panel_daftar"):
        st.markdown('<h2 class="form-judul">Daftar <span class="aksen">Akun</span></h2>',
                    unsafe_allow_html=True)
        if hasil:
            st.markdown(
                f'<div class="kotak-id"><span>ID kamu:</span>'
                f'<b>{escape(str(hasil["id"]))}</b></div>',
                unsafe_allow_html=True)
            st.markdown(
                '<div class="bantuan-tengah">*Catat ID ini. Untuk masuk, kamu cukup memakai '
                'ID dan password.</div>',
                unsafe_allow_html=True)
            st.markdown(
                f'<div class="kotak-sukses">Pendaftaran berhasil! Akun atas nama '
                f'({escape(hasil["nama"])}) sudah dibuat.</div>',
                unsafe_allow_html=True)
            st.button("Lanjut ke halaman Masuk", key="lanjut_masuk", type="primary",
                      use_container_width=True, on_click=lanjut_masuk, args=(hasil["id"],))
            return

        with st.form("form_daftar"):
            nama = st.text_input("Nama")
            password = st.text_input("Password (minimal 6 karakter)", type="password")
            st.markdown('<div class="bantuan">*Password minimal 6 karakter</div>',
                        unsafe_allow_html=True)
            konfirmasi = st.text_input("Ulangi password", type="password")
            kirim = st.form_submit_button("Daftar", type="primary", use_container_width=True)
        if kirim:
            try:
                with transaksi() as s:        # ID dibuat di dalam transaksi: tidak mungkin kembar
                    pengguna = s["akun"].daftar(nama, password, konfirmasi)
                    info = {"id": pengguna.id_pengguna, "nama": pengguna.nama}
            except PenggunaError as e:
                st.error(str(e))
                if konfirmasi and password != konfirmasi:
                    st.markdown('<div class="bantuan">*Konfirmasi password tidak sama</div>',
                                unsafe_allow_html=True)
            else:
                st.session_state.hasil_daftar = info
                st.rerun()
        st.markdown('<div class="atau">Atau</div>', unsafe_allow_html=True)
        st.button("Sudah punya akun? Masuk", key="tautan_masuk", use_container_width=True,
                  on_click=ke_halaman, args=("Masuk",))


def halaman_kelola():
    judul_halaman("Kelola Buku", "Tambah, ubah, atau hapus koleksi perpustakaan.")
    if not adalah_admin():
        st.error("Halaman ini hanya untuk admin.")
        return

    with st.container(key="kelola_cari"):
        kolom_cari, kolom_tambah = st.columns([6, 1.6], vertical_alignment="center")
        q = kolom_cari.text_input("Cari buku", placeholder="Cari Judul atau Penulis",
                                  label_visibility="collapsed", key="q_admin").strip().lower()
        if kolom_tambah.button("+ Tambah Buku", key="btn_tambah", type="primary",
                               use_container_width=True):
            dialog_tambah()

    semua = koleksi.get_semua_buku()
    if q:
        semua = [b for b in semua
                 if q in b.judul.lower() or q in b.id_buku.lower()
                 or q in koleksi.get_nama_penulis(b.id_penulis).lower()]
    if not semua:
        st.info("Buku tidak ditemukan.")
        return

    lebar = [1.2, 4, 2.6, 1.6, 1.5, 0.9, 0.9]
    with st.container(key="tabel_admin"):
        for kol, teks in zip(st.columns(lebar), ["ID", "Judul Buku", "Penulis", "Harga(Rp)",
                                                 "Status", "", ""]):
            if teks:
                kol.markdown(f'<span class="kolom-judul">{teks}</span>', unsafe_allow_html=True)
        for b in semua:
            with st.container(key=f"adm_{b.id_buku}"):
                c = st.columns(lebar, vertical_alignment="center")
                c[0].write(b.id_buku)
                c[1].write(b.judul)
                c[2].write(koleksi.get_nama_penulis(b.id_penulis))
                c[3].write(str(b.harga))
                c[4].write(b.status)
                if c[5].button("Edit", key=f"edt_{b.id_buku}", use_container_width=True):
                    dialog_edit(b.id_buku)
                if c[6].button("Hapus", key=f"del_{b.id_buku}", use_container_width=True,
                               disabled=b.sedang_dipinjam,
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
        return "admin", {"Home": halaman_home, "Kelola buku": halaman_kelola,
                         "Keluar": keluar}
    return "pengunjung", {"Home": halaman_home, "Peminjaman": halaman_pinjaman,
                          "Riwayat Peminjaman": halaman_riwayat, "Keluar": keluar}


def navbar(kunci_role, menu):
    """Navbar di bagian atas setiap halaman. Mengembalikan nama halaman terpilih."""
    p = pengguna_sekarang()
    nama = f'<span class="merek-user">{escape(p.nama)}</span>' if p is not None else ""
    aktif = halaman_terpilih(kunci_role, menu)
    with st.container(key="navbar"):
        c_merek, c_menu = st.columns([3.2, 8], vertical_alignment="center")
        c_merek.markdown(
            f'<div class="merek"><span class="merek-nama">Litera</span>{nama}</div>',
            unsafe_allow_html=True)
        with c_menu:
            with st.container(horizontal=True, horizontal_alignment="right",
                              vertical_alignment="center", gap="large"):
                for item in menu:
                    slug = item.lower().replace(' ', '_')
                    aktif_item = item == aktif
                    kunci = f"navlink_{kunci_role}_{slug}" + ("_aktif" if aktif_item else "")
                    if aktif_item:
                        st.button(item, key=kunci, disabled=True)
                    elif item == "Keluar":
                        st.button(item, key=kunci, on_click=keluar)
                    else:
                        st.button(item, key=kunci, on_click=pindah_halaman,
                                  args=(kunci_role, item))
    return aktif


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
