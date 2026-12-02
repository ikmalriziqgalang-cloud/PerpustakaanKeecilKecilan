"""Antarmuka web (Streamlit) untuk Sistem Peminjaman Perpustakaan.

Jalankan dengan:  python -m streamlit run streamlit_app.py
"""
from datetime import date, datetime, time
from html import escape

import pandas as pd
import streamlit as st

from models.buku import Kategori
from models.koleksi_buku import KoleksiBuku
from models.peminjaman import Peminjaman
from models.Pengguna import Pengguna, PenggunaError
from models.Perpustakaan import Perpustakaan, PerpustakaanError

st.set_page_config(page_title="Perpustakaan Digital", page_icon="📚", layout="wide")


# ============================ DATA (disimpan per sesi) ============================
def buat_sistem():
    koleksi = KoleksiBuku()
    return {
        "koleksi": koleksi,
        "perpus": Perpustakaan("Perpustakaan Kecil", koleksi),
        "peminjaman": Peminjaman(koleksi),
        "pengguna": {
            1: Pengguna(1, "Budi", "rahasia123"),
            2: Pengguna(2, "Siti", "passwordsiti"),
        },
    }


if "sistem" not in st.session_state:
    st.session_state.sistem = buat_sistem()
if "tema" not in st.session_state:
    st.session_state.tema = "gelap"

S = st.session_state.sistem
koleksi, perpus, pjm = S["koleksi"], S["perpus"], S["peminjaman"]


# ============================ TAMPILAN (CSS) ============================
PALET = {
    "gelap": {
        "bg": "#0e1022", "side": "#0b0d1c", "kartu": "#171a37", "garis": "#2a2f5a",
        "teks": "#f1f2ff", "redup": "#a0a5cc", "aksen": "#7c83f7", "aksen-teks": "#0e1022",
        "chip": "#13163a", "chip-aktif": "#f1f2ff", "chip-aktif-teks": "#0e1022",
        "hover": "rgba(255,255,255,.06)", "hitung": "rgba(255,255,255,.10)",
        "hitung-aktif": "rgba(14,16,34,.18)", "hijau": "#34d399",
        "hijau-bg": "rgba(52,211,153,.15)", "kuning": "#fbbf24", "kuning-bg": "rgba(251,191,36,.15)",
    },
    "terang": {
        "bg": "#f3f4ff", "side": "#ffffff", "kartu": "#ffffff", "garis": "#d9dcf3",
        "teks": "#15183b", "redup": "#656a98", "aksen": "#5d63f0", "aksen-teks": "#ffffff",
        "chip": "#ffffff", "chip-aktif": "#15183b", "chip-aktif-teks": "#ffffff",
        "hover": "rgba(21,24,59,.05)", "hitung": "rgba(21,24,59,.08)",
        "hitung-aktif": "rgba(255,255,255,.25)", "hijau": "#059669",
        "hijau-bg": "rgba(5,150,105,.12)", "kuning": "#b45309", "kuning-bg": "rgba(180,83,9,.12)",
    },
}

CSS_DASAR = """
<style>
html, body, .stApp { font-family: "Inter", "Segoe UI", system-ui, sans-serif; }
.stApp { background: var(--bg); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: var(--side); border-right: 1px solid var(--garis); }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 2.6rem; max-width: 1250px; }
footer { visibility: hidden; }
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp li,
.stApp td, .stApp th, .stApp span { color: var(--teks); }
.stApp h1 { font-size: 2.5rem; font-weight: 800; margin-bottom: .2rem; }
.stApp .sapa { color: var(--redup); font-size: 1.1rem; margin-bottom: 1.4rem; }
.stApp .merek { display: flex; align-items: center; gap: .8rem; font-size: 1.5rem; font-weight: 800; margin-bottom: 1.2rem; }
.stApp .merek .logo { width: 2.6rem; height: 2.6rem; border-radius: .8rem; background: var(--aksen);
  color: var(--aksen-teks); display: flex; align-items: center; justify-content: center; font-size: 1.3rem; }
.stApp .pemisah { border: 0; border-top: 1px solid var(--garis); margin: 1rem 0; }
.stApp .pengguna { display: flex; flex-direction: column; margin-bottom: .6rem; }
.stApp .pengguna b { font-size: 1.15rem; }
.stApp .pengguna span { color: var(--redup); font-size: .95rem; }

/* kolom pencarian */
.stApp .stTextInput [data-baseweb="input"], .stApp .stDateInput [data-baseweb="input"] {
  background: var(--chip); border: 1px solid var(--garis); border-radius: .9rem; }
.stApp .stTextInput input, .stApp .stDateInput input { color: var(--teks); background: transparent; padding: .85rem 1rem; }
.stApp input::placeholder { color: var(--redup); }

/* menu samping */
.stApp .st-key-nav [role="radiogroup"] { gap: .35rem; }
.stApp .st-key-nav label[data-baseweb="radio"] { display: flex; align-items: center; width: 100%;
  padding: .75rem .9rem; border-radius: .85rem; margin: 0; cursor: pointer; }
.stApp .st-key-nav label[data-baseweb="radio"] > div:not(:has(p)) { display: none; }
.stApp .st-key-nav label[data-baseweb="radio"] p { color: var(--redup); font-size: 1.05rem; }
.stApp .st-key-nav label[data-baseweb="radio"]:hover { background: var(--hover); }
.stApp .st-key-nav label[data-baseweb="radio"]:has(input:checked) { background: var(--aksen); }
.stApp .st-key-nav label[data-baseweb="radio"]:has(input:checked) p { color: var(--aksen-teks); font-weight: 700; }
.stApp .st-key-nav label[data-baseweb="radio"]::after { margin-left: auto; background: var(--hitung);
  color: var(--teks); padding: .1rem .6rem; border-radius: 999px; font-size: .85rem; font-weight: 700; }
.stApp .st-key-nav label[data-baseweb="radio"]:has(input:checked)::after { background: var(--hitung-aktif); color: var(--aksen-teks); }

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
  border-left: 7px solid var(--aksen); border-radius: 1.1rem; padding: 1.1rem 1.3rem 1.2rem 1.3rem; gap: .5rem; }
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

/* tombol di menu samping */
.stApp [data-testid="stSidebar"] button { background: transparent; border: 1px solid var(--garis); border-radius: .8rem; }
.stApp [data-testid="stSidebar"] button p { color: var(--teks); font-weight: 600; }
.stApp [data-testid="stSidebar"] [data-testid="stForm"] { border: 1px solid var(--garis); border-radius: 1rem; }

/* tabel */
.stApp [data-testid="stTable"] table { border-collapse: collapse; width: 100%; }
.stApp [data-testid="stTable"] th { background: var(--chip); }
.stApp [data-testid="stTable"] th, .stApp [data-testid="stTable"] td { border: 1px solid var(--garis); }
</style>
"""


def suntik_css(jumlah_nav):
    p = PALET[st.session_state.tema]
    variabel = ":root {" + "".join(f"--{k}: {v};" for k, v in p.items()) + "}"
    hitung = "".join(
        f'.stApp .st-key-nav label[data-baseweb="radio"]:nth-of-type({i}) {{}}'
        f'.stApp .st-key-nav label[data-baseweb="radio"]:nth-of-type({i})::after {{ content: "{n}"; }}'
        for i, n in enumerate(jumlah_nav, 1)
    )
    st.markdown(CSS_DASAR + f"<style>{variabel}{hitung}</style>", unsafe_allow_html=True)


# ============================ FUNGSI BANTU ============================
def tanggal_ke_datetime(d):
    return datetime.combine(d, time.min)


def tampil_tabel(baris):
    df = pd.DataFrame(baris)
    df.index = range(1, len(df) + 1)
    st.table(df)


def judul_halaman(judul, sapa):
    st.markdown(f"# {judul}")
    st.markdown(f'<p class="sapa">{sapa}</p>', unsafe_allow_html=True)


def pinjaman_aktif_saya():
    id_saya = pjm.pengguna_aktif.id_pengguna
    return [d for d in pjm.log_peminjaman.values() if d["id_pengguna"] == id_saya]


# ---------- aksi tombol (callback: dijalankan sebelum halaman digambar ulang) ----------
def aksi_pinjam(kode):
    st.session_state.notif = pjm.pinjam_buku(kode, tanggal_ke_datetime(date.today()))


def aksi_perpanjang(kode):
    st.session_state.notif = pjm.perpanjang_buku(kode, tanggal_ke_datetime(st.session_state.tgl_sim))


def aksi_kembalikan(kode, hilang):
    st.session_state.notif = pjm.kembalikan_buku(
        kode, hilang, tanggal_ke_datetime(st.session_state.tgl_sim))


def ganti_tema():
    st.session_state.tema = "terang" if st.session_state.tema == "gelap" else "gelap"


def keluar():
    if pjm.sudah_login():
        pjm.pengguna_aktif.logout()
    pjm.pengguna_aktif = None


# ============================ KARTU ============================
def kartu_buku(b):
    penulis = escape(koleksi.get_nama_penulis(b.id_penulis))
    kelas = "tersedia" if b.tersedia else "dipinjam"
    with st.container(key=f"kartu_{b.id_buku}"):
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
            st.button("Dipinjam", key=f"btn_{b.id_buku}", disabled=True)
        else:
            st.button("Pinjam", key=f"btn_{b.id_buku}", on_click=aksi_pinjam, args=(b.id_buku,))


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
def halaman_katalog():
    if pjm.sudah_login():
        sapa = f"Halo, {escape(pjm.pengguna_aktif.nama)}. Cari judul atau penulis, lalu pinjam."
    else:
        sapa = "Halo! Masuk dulu lewat panel kiri untuk meminjam. Cari judul atau penulis di bawah."
    judul_halaman("Katalog koleksi", sapa)

    kolom_cari, kolom_cek = st.columns([6, 1.5], vertical_alignment="center")
    q = kolom_cari.text_input("Cari", placeholder="Cari judul atau penulis",
                              label_visibility="collapsed", key="q")
    hanya_tersedia = kolom_cek.checkbox("Hanya yang tersedia", key="hanya_tersedia")

    pilihan = {"Semua": None}
    for k in Kategori:
        pilihan[f"{k.label} ({len(koleksi.cari_by_kategori(k))})"] = k
    label_kat = st.radio("Kategori", list(pilihan), horizontal=True,
                         label_visibility="collapsed", key="kat")

    try:
        hasil = perpus.cariBuku(q, q) if q.strip() else koleksi.get_semua_buku()
        if pilihan[label_kat] is not None:
            id_cocok = {b.id_buku for b in perpus.filterKategori(pilihan[label_kat])}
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
    judul_halaman("Pinjaman saya", "Buku yang sedang kamu pinjam.")
    if not pjm.sudah_login():
        st.info("Masuk dulu lewat panel kiri untuk melihat pinjamanmu.")
        return
    st.date_input("Tanggal hari ini (bisa diubah untuk simulasi denda)",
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
    judul_halaman("Riwayat", "Catatan peminjamanmu.")
    if not pjm.sudah_login():
        st.info("Masuk dulu lewat panel kiri untuk melihat riwayatmu.")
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


# ============================ RAKIT HALAMAN ============================
login = pjm.sudah_login()
jumlah_nav = [
    len(koleksi.get_semua_buku()),
    len(pjm.pengguna_aktif.lihat_status_peminjaman()) if login else 0,
    len(pjm.pengguna_aktif.lihat_riwayat_peminjaman()) if login else 0,
]
suntik_css(jumlah_nav)

with st.sidebar:
    st.markdown('<div class="merek"><div class="logo">▢</div><span>Perpustakaan</span></div>',
                unsafe_allow_html=True)
    IKON = {"Katalog": "▢", "Pinjaman saya": "⊞", "Riwayat": "◷"}
    menu = st.radio("Menu", list(IKON), key="nav", label_visibility="collapsed",
                    format_func=lambda m: f"{IKON[m]}   {m}")
    st.markdown('<hr class="pemisah">', unsafe_allow_html=True)

    if login:
        st.markdown(f'<div class="pengguna"><b>{escape(pjm.pengguna_aktif.nama)}</b>'
                    f'<span>ID {pjm.pengguna_aktif.id_pengguna}</span></div>',
                    unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.button("Tema", key="btn_tema", on_click=ganti_tema)
        c2.button("Keluar", key="btn_keluar", on_click=keluar)
    else:
        with st.form("form_login"):
            id_teks = st.text_input("ID Pengguna")
            password = st.text_input("Password", type="password")
            kirim = st.form_submit_button("Masuk")
        if kirim:
            try:
                pengguna = S["pengguna"].get(int(id_teks))
            except ValueError:
                pengguna = None
                st.error("ID harus berupa angka.")
            else:
                if pengguna is None:
                    st.error("Pengguna tidak terdaftar.")
                else:
                    try:
                        pengguna.login(password)
                    except PenggunaError as e:
                        st.error(str(e))
                    else:
                        pjm.pengguna_aktif = pengguna
                        st.rerun()
        st.caption("Akun contoh: ID 1 / rahasia123, ID 2 / passwordsiti")
        st.button("Tema", key="btn_tema", on_click=ganti_tema)

# pesan hasil aksi (pinjam, perpanjang, kembalikan)
notif = st.session_state.pop("notif", None)
if notif:
    berhasil, pesan = notif
    st.toast(pesan.replace("\n", "  \n"), icon="✅" if berhasil else "⚠️")

{"Katalog": halaman_katalog, "Pinjaman saya": halaman_pinjaman, "Riwayat": halaman_riwayat}[menu]()
