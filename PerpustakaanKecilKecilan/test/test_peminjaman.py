import io
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from unittest.mock import patch

from models.koleksi_buku import KoleksiBuku
from models.peminjaman import Peminjaman
from models.Pengguna import Pengguna


def jalankan(fungsi, masukan):
    """Jalankan method yang memakai input(). `masukan` = jawaban berurutan untuk input().
    Mengembalikan teks yang di-print. Jika method meminta input lebih banyak
    dari yang disiapkan, test akan error (StopIteration)."""
    out = io.StringIO()
    with patch("builtins.input", side_effect=masukan), redirect_stdout(out):
        fungsi()
    return out.getvalue()


class DasarTest(unittest.TestCase):
    def setUp(self):
        self.koleksi = KoleksiBuku()
        self.budi = Pengguna(1, "Budi", "rahasia123")
        self.siti = Pengguna(2, "Siti", "passwordsiti")
        self.budi.login("rahasia123")
        self.siti.login("passwordsiti")
        self.p = Peminjaman(self.koleksi, pengguna_aktif=self.budi)

    def pinjam(self, kode="NOV-001", tanggal="2026-11-01"):
        return jalankan(self.p.peminjaman, [kode, tanggal])


class TestLogin(DasarTest):
    def test_belum_login_tanpa_fungsi_login(self):
        p = Peminjaman(self.koleksi)
        # input() tidak boleh dipanggil karena proses berhenti di cek login
        teks = jalankan(p.peminjaman, [])
        self.assertIn("belum login", teks)
        self.assertEqual(p.log_peminjaman, {})

    def test_pengguna_belum_login_ditolak(self):
        baru = Pengguna(3, "Andi", "passwordandi")   # belum login
        p = Peminjaman(self.koleksi, pengguna_aktif=baru)
        teks = jalankan(p.peminjaman, [])
        self.assertIn("belum login", teks)

    def test_fungsi_login_dipanggil_saat_belum_login(self):
        p = Peminjaman(self.koleksi, fungsi_login=lambda: self.siti)
        jalankan(p.peminjaman, ["NOV-001", "2026-11-01"])
        self.assertIs(p.pengguna_aktif, self.siti)
        self.assertIn("NOV-001", p.log_peminjaman)

    def test_fungsi_login_gagal_membatalkan_proses(self):
        p = Peminjaman(self.koleksi, fungsi_login=lambda: None)
        jalankan(p.peminjaman, [])
        self.assertEqual(p.log_peminjaman, {})


class TestPeminjamanBuku(DasarTest):
    def test_pinjam_berhasil(self):
        teks = self.pinjam()
        self.assertIn("Peminjaman berhasil", teks)
        buku = self.koleksi.cari_by_id_buku("NOV-001")
        self.assertFalse(buku.tersedia)
        self.assertIn("NOV-001", self.p.log_peminjaman)

    def test_tanggal_jatuh_tempo_7_hari(self):
        self.pinjam()
        data = self.p.log_peminjaman["NOV-001"]
        self.assertEqual(data["tgl_pinjam"], datetime(2026, 11, 1))
        self.assertEqual(data["jatuh_tempo"], datetime(2026, 11, 8))

    def test_masuk_riwayat_pengguna(self):
        self.pinjam()
        riwayat = self.budi.lihat_riwayat_peminjaman()
        self.assertEqual(len(riwayat), 1)
        self.assertEqual(riwayat[0]["id_peminjaman"], "PJM-001")
        self.assertEqual(self.budi.lihat_status_peminjaman()[0]["status"], "DIPINJAM")

    def test_id_peminjaman_bertambah(self):
        self.pinjam("NOV-001")
        self.pinjam("NOV-002")
        ids = [r["id_peminjaman"] for r in self.budi.lihat_riwayat_peminjaman()]
        self.assertEqual(ids, ["PJM-001", "PJM-002"])

    def test_kode_tidak_ditemukan(self):
        teks = jalankan(self.p.peminjaman, ["XXX-999"])
        self.assertIn("Kode tidak ditemukan", teks)
        self.assertEqual(self.p.log_peminjaman, {})

    def test_majalah_tidak_boleh_dipinjam(self):
        teks = jalankan(self.p.peminjaman, ["MAJ-001"])
        self.assertIn("Majalah hanya boleh dibaca", teks)
        self.assertTrue(self.koleksi.cari_by_id_buku("MAJ-001").tersedia)

    def test_buku_sudah_dipinjam(self):
        self.pinjam()
        p2 = Peminjaman(self.koleksi, pengguna_aktif=self.siti)
        teks = jalankan(p2.peminjaman, ["NOV-001"])
        self.assertIn("Tidak tersedia", teks)

    def test_format_tanggal_salah_membatalkan(self):
        teks = jalankan(self.p.peminjaman, ["NOV-001", "01-11-2026"])
        self.assertIn("Format tanggal salah", teks)
        self.assertIn("dibatalkan", teks)
        self.assertTrue(self.koleksi.cari_by_id_buku("NOV-001").tersedia)
        self.assertEqual(self.p.log_peminjaman, {})

    def test_tanggal_kosong_memakai_hari_ini(self):
        self.pinjam(tanggal="")
        data = self.p.log_peminjaman["NOV-001"]
        selisih = abs((datetime.now() - data["tgl_pinjam"]).total_seconds())
        self.assertLess(selisih, 5)


class TestPerpanjang(DasarTest):
    def setUp(self):
        super().setUp()
        self.pinjam()   # NOV-001, 2026-11-01, jatuh tempo 2026-11-08

    def test_perpanjang_berhasil(self):
        teks = jalankan(self.p.perpanjang, ["NOV-001", "2026-11-05"])
        self.assertIn("Perpanjangan berhasil", teks)
        data = self.p.log_peminjaman["NOV-001"]
        self.assertEqual(data["jatuh_tempo"], datetime(2026, 11, 15))
        self.assertEqual(data["perpanjang"], 1)

    def test_batas_perpanjang_2x(self):
        jalankan(self.p.perpanjang, ["NOV-001", "2026-11-05"])
        jalankan(self.p.perpanjang, ["NOV-001", "2026-11-10"])
        teks = jalankan(self.p.perpanjang, ["NOV-001", "2026-11-12"])
        self.assertIn("Batas perpanjangan", teks)
        self.assertEqual(self.p.log_peminjaman["NOV-001"]["perpanjang"], 2)

    def test_tidak_bisa_perpanjang_setelah_jatuh_tempo(self):
        teks = jalankan(self.p.perpanjang, ["NOV-001", "2026-11-10"])
        self.assertIn("lewat jatuh tempo", teks)
        self.assertEqual(self.p.log_peminjaman["NOV-001"]["perpanjang"], 0)

    def test_perpanjang_buku_tidak_dipinjam(self):
        teks = jalankan(self.p.perpanjang, ["NOV-002"])
        self.assertIn("tidak dipinjam", teks)

    def test_perpanjang_buku_milik_orang_lain(self):
        p2 = Peminjaman(self.koleksi, pengguna_aktif=self.siti)
        p2.log_peminjaman = self.p.log_peminjaman   # data peminjaman yang sama
        teks = jalankan(p2.perpanjang, ["NOV-001"])
        self.assertIn("pengguna lain", teks)

    def test_perpanjang_kode_tidak_ada(self):
        teks = jalankan(self.p.perpanjang, ["XXX-999"])
        self.assertIn("Kode tidak ditemukan", teks)


class TestKembalikan(DasarTest):
    def setUp(self):
        super().setUp()
        self.pinjam()   # NOV-001, 2026-11-01, jatuh tempo 2026-11-08

    def test_kembalikan_tepat_waktu(self):
        teks = jalankan(self.p.kembalikan, ["NOV-001", "n", "2026-11-07"])
        self.assertIn("berhasil dikembalikan", teks)
        self.assertNotIn("Denda", teks)
        self.assertTrue(self.koleksi.cari_by_id_buku("NOV-001").tersedia)
        self.assertNotIn("NOV-001", self.p.log_peminjaman)
        self.assertEqual(self.budi.lihat_riwayat_peminjaman()[0]["status_peminjaman"],
                         "DIKEMBALIKAN")
        self.assertEqual(self.budi.lihat_status_peminjaman(), [])

    def test_kembalikan_terlambat_kena_denda(self):
        teks = jalankan(self.p.kembalikan, ["NOV-001", "n", "2026-11-12"])
        self.assertIn("Terlambat 4 hari", teks)
        riwayat = self.budi.lihat_riwayat_peminjaman()[0]
        self.assertEqual(riwayat["denda"], 4000)

    def test_kembalikan_tepat_di_hari_jatuh_tempo_tanpa_denda(self):
        jalankan(self.p.kembalikan, ["NOV-001", "n", "2026-11-08"])
        self.assertEqual(self.budi.lihat_riwayat_peminjaman()[0]["denda"], 0)

    def test_buku_hilang_denda_sesuai_harga(self):
        teks = jalankan(self.p.kembalikan, ["NOV-001", "y"])
        self.assertIn("hilang", teks)
        riwayat = self.budi.lihat_riwayat_peminjaman()[0]
        self.assertEqual(riwayat["status_peminjaman"], "HILANG")
        self.assertEqual(riwayat["denda"], 89000)
        # buku hilang tidak boleh tersedia lagi
        self.assertFalse(self.koleksi.cari_by_id_buku("NOV-001").tersedia)
        self.assertNotIn("NOV-001", self.p.log_peminjaman)

    def test_kembalikan_buku_belum_dipinjam(self):
        teks = jalankan(self.p.kembalikan, ["NOV-002"])
        self.assertIn("belum dipinjam", teks)

    def test_kembalikan_buku_milik_orang_lain(self):
        p2 = Peminjaman(self.koleksi, pengguna_aktif=self.siti)
        p2.log_peminjaman = self.p.log_peminjaman
        teks = jalankan(p2.kembalikan, ["NOV-001"])
        self.assertIn("pengguna lain", teks)
        self.assertFalse(self.koleksi.cari_by_id_buku("NOV-001").tersedia)

    def test_kembalikan_majalah(self):
        teks = jalankan(self.p.kembalikan, ["MAJ-001"])
        self.assertIn("Majalah tidak bisa dipinjam", teks)

    def test_kembalikan_kode_tidak_ada(self):
        teks = jalankan(self.p.kembalikan, ["XXX-999"])
        self.assertIn("Kode tidak ditemukan", teks)

    def test_tanggal_kembali_salah_tidak_mengubah_data(self):
        jalankan(self.p.kembalikan, ["NOV-001", "n", "salah"])
        self.assertIn("NOV-001", self.p.log_peminjaman)
        self.assertFalse(self.koleksi.cari_by_id_buku("NOV-001").tersedia)

    def test_pinjam_ulang_setelah_dikembalikan(self):
        jalankan(self.p.kembalikan, ["NOV-001", "n", "2026-11-07"])
        teks = self.pinjam("NOV-001", "2026-11-09")
        self.assertIn("Peminjaman berhasil", teks)


class TestApiUntukUI(DasarTest):
    """Method versi UI (Streamlit): parameter langsung, mengembalikan (berhasil, pesan)."""

    def test_pinjam_buku_berhasil(self):
        ok, pesan = self.p.pinjam_buku("NOV-001", datetime(2026, 11, 1))
        self.assertTrue(ok)
        self.assertIn("Peminjaman berhasil", pesan)
        self.assertFalse(self.koleksi.cari_by_id_buku("NOV-001").tersedia)

    def test_pinjam_buku_belum_login(self):
        p = Peminjaman(self.koleksi)
        ok, pesan = p.pinjam_buku("NOV-001")
        self.assertFalse(ok)
        self.assertIn("belum login", pesan)

    def test_pinjam_majalah_ditolak(self):
        ok, pesan = self.p.pinjam_buku("MAJ-001")
        self.assertFalse(ok)
        self.assertIn("Majalah", pesan)

    def test_perpanjang_buku(self):
        self.p.pinjam_buku("NOV-001", datetime(2026, 11, 1))
        ok, pesan = self.p.perpanjang_buku("NOV-001", datetime(2026, 11, 5))
        self.assertTrue(ok)
        self.assertEqual(self.p.log_peminjaman["NOV-001"]["jatuh_tempo"], datetime(2026, 11, 15))

    def test_perpanjang_setelah_jatuh_tempo_ditolak(self):
        self.p.pinjam_buku("NOV-001", datetime(2026, 11, 1))
        ok, pesan = self.p.perpanjang_buku("NOV-001", datetime(2026, 11, 10))
        self.assertFalse(ok)
        self.assertIn("lewat jatuh tempo", pesan)

    def test_kembalikan_buku_terlambat(self):
        self.p.pinjam_buku("NOV-001", datetime(2026, 11, 1))
        ok, pesan = self.p.kembalikan_buku("NOV-001", False, datetime(2026, 11, 12))
        self.assertTrue(ok)
        self.assertIn("Terlambat 4 hari", pesan)
        self.assertEqual(self.budi.lihat_riwayat_peminjaman()[0]["denda"], 4000)

    def test_kembalikan_buku_hilang(self):
        self.p.pinjam_buku("NOV-001", datetime(2026, 11, 1))
        ok, pesan = self.p.kembalikan_buku("NOV-001", True)
        self.assertTrue(ok)
        self.assertIn("hilang", pesan)
        self.assertEqual(self.budi.lihat_riwayat_peminjaman()[0]["status_peminjaman"], "HILANG")

    def test_kembalikan_buku_belum_dipinjam(self):
        ok, pesan = self.p.kembalikan_buku("NOV-002")
        self.assertFalse(ok)
        self.assertIn("belum dipinjam", pesan)


if __name__ == "__main__":
    unittest.main(verbosity=2)
