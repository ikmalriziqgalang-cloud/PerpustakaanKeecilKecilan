import unittest

from models.buku import Buku, Kategori


class TestKategori(unittest.TestCase):
    def test_label(self):
        self.assertEqual(Kategori.NOVEL.label, "Novel")
        self.assertEqual(Kategori.KARYA_ILMIAH.label, "Karya Ilmiah")

    def test_ada_empat_kategori(self):
        self.assertEqual(len(list(Kategori)), 4)


class TestBuku(unittest.TestCase):
    def setUp(self):
        self.buku = Buku("NOV-001", "J001", "Laskar Pelangi", "P01", "PB01",
                         Kategori.NOVEL, 89000)

    def test_atribut_awal(self):
        self.assertEqual(self.buku.id_buku, "NOV-001")
        self.assertEqual(self.buku.id_judul, "J001")
        self.assertEqual(self.buku.judul, "Laskar Pelangi")
        self.assertEqual(self.buku.id_penulis, "P01")
        self.assertEqual(self.buku.id_penerbit, "PB01")
        self.assertEqual(self.buku.kategori, Kategori.NOVEL)
        self.assertEqual(self.buku.harga, 89000)

    def test_buku_baru_tersedia(self):
        self.assertTrue(self.buku.tersedia)
        self.assertEqual(self.buku.status, "Tersedia")

    def test_atribut_read_only(self):
        with self.assertRaises(AttributeError):
            self.buku.judul = "Judul Lain"
        with self.assertRaises(AttributeError):
            self.buku.tersedia = False

    def test_harga_format(self):
        self.assertEqual(self.buku.harga_format, "Rp 89.000")

    def test_harga_format_jutaan(self):
        buku = Buku("X", "J", "Judul", "P", "PB", Kategori.JURNAL, 1250000)
        self.assertEqual(buku.harga_format, "Rp 1.250.000")

    def test_pinjam_berhasil(self):
        self.assertTrue(self.buku.pinjam())
        self.assertFalse(self.buku.tersedia)
        self.assertEqual(self.buku.status, "Dipinjam")

    def test_pinjam_dua_kali_gagal(self):
        self.buku.pinjam()
        self.assertFalse(self.buku.pinjam())

    def test_kembalikan_berhasil(self):
        self.buku.pinjam()
        self.assertTrue(self.buku.kembalikan())
        self.assertTrue(self.buku.tersedia)

    def test_kembalikan_buku_yang_tidak_dipinjam(self):
        self.assertFalse(self.buku.kembalikan())

    def test_str(self):
        teks = str(self.buku)
        self.assertIn("NOV-001", teks)
        self.assertIn("Laskar Pelangi", teks)
        self.assertIn("Rp 89.000", teks)
        self.assertIn("Tersedia", teks)


if __name__ == "__main__":
    unittest.main(verbosity=2)
