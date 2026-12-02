import io
import unittest
from contextlib import redirect_stdout

from models.buku import Kategori
from models.koleksi_buku import KoleksiBuku


class TestKoleksiBuku(unittest.TestCase):
    def setUp(self):
        self.koleksi = KoleksiBuku()

    def test_jumlah_data_awal(self):
        self.assertEqual(len(self.koleksi.get_semua_buku()), 33)

    def test_jumlah_per_kategori(self):
        self.assertEqual(len(self.koleksi.cari_by_kategori(Kategori.NOVEL)), 10)
        self.assertEqual(len(self.koleksi.cari_by_kategori(Kategori.JURNAL)), 10)
        self.assertEqual(len(self.koleksi.cari_by_kategori(Kategori.KARYA_ILMIAH)), 10)
        self.assertEqual(len(self.koleksi.cari_by_kategori(Kategori.MAJALAH)), 3)

    def test_semua_buku_awal_tersedia(self):
        self.assertEqual(len(self.koleksi.get_buku_tersedia()), 33)

    def test_get_semua_buku_mengembalikan_salinan(self):
        self.koleksi.get_semua_buku().clear()
        self.assertEqual(len(self.koleksi.get_semua_buku()), 33)

    def test_buku_dipinjam_tidak_masuk_daftar_tersedia(self):
        self.koleksi.cari_by_id_buku("NOV-001").pinjam()
        self.assertEqual(len(self.koleksi.get_buku_tersedia()), 32)

    # ---- pencarian ----
    def test_cari_by_id_buku(self):
        buku = self.koleksi.cari_by_id_buku("NOV-001")
        self.assertEqual(buku.judul, "Laskar Pelangi")

    def test_cari_by_id_buku_tidak_peka_huruf_dan_spasi(self):
        self.assertIsNotNone(self.koleksi.cari_by_id_buku("  nov-001 "))

    def test_cari_by_id_buku_tidak_ada(self):
        self.assertIsNone(self.koleksi.cari_by_id_buku("XXX-999"))

    def test_cari_by_id_judul(self):
        hasil = self.koleksi.cari_by_id_judul("J002")
        self.assertEqual([b.judul for b in hasil], ["Sang Pemimpi"])

    def test_cari_by_id_penulis(self):
        self.assertEqual(len(self.koleksi.cari_by_id_penulis("P01")), 3)

    def test_cari_by_id_penerbit(self):
        self.assertEqual(len(self.koleksi.cari_by_id_penerbit("PB01")), 3)

    def test_cari_hasil_kosong(self):
        self.assertEqual(self.koleksi.cari_by_id_penulis("P99"), [])

    # ---- nama penulis ----
    def test_get_nama_penulis_ada(self):
        self.assertEqual(self.koleksi.get_nama_penulis("P01"), "Andrea Hirata")

    def test_get_nama_penulis_tidak_ada_mengembalikan_id(self):
        self.assertEqual(self.koleksi.get_nama_penulis("P99"), "P99")

    # ---- tampilan ----
    def test_tampilkan_daftar_kosong(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.koleksi.tampilkan([])
        self.assertIn("Buku tidak ditemukan", out.getvalue())

    def test_tampilkan_daftar_berisi(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.koleksi.tampilkan(self.koleksi.cari_by_id_penulis("P01"))
        teks = out.getvalue()
        self.assertIn("Laskar Pelangi", teks)
        self.assertIn("Total: 3 buku", teks)


if __name__ == "__main__":
    unittest.main(verbosity=2)
