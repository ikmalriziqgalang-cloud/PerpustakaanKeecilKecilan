import unittest
from Peminjaman import Peminjaman

class TestPeminjaman(unittest.TestCase):
    def setUp(self):
        self.peminjaman = Peminjaman()

    def test_peminjaman_berhasil(self):
        # Simulasi input untuk kode dan tanggal pinjam
        self.peminjaman.koleksi = [MockItem("B001", "Buku A", "tersedia")]
        self.peminjaman.pengguna_aktif = MockPengguna("User1")
        
        # Mock input untuk kode dan tanggal pinjam
        with unittest.mock.patch('builtins.input', side_effect=["B001", "2024-06-01"]):
            self.peminjaman.pinjam()
        
        # Cek apakah log peminjaman telah diperbarui
        self.assertIn("B001", self.peminjaman.log_peminjaman)
        self.assertEqual(self.peminjaman.log_peminjaman["B001"]["pengguna"], "User1")
        self.assertEqual(self.peminjaman.koleksi[0].stok, "Dipinjam")

    def test_perpanjang_berhasil(self):
        # Simulasi input untuk kode dan tanggal hari ini
        self.peminjaman.koleksi = [MockItem("B001", "Buku A", "Dipinjam")]
        self.peminjaman.pengguna_aktif = MockPengguna("User1")
        self.peminjaman.log_peminjaman["B001"] = {
            "pengguna": "User1",
            "tgl_pinjam": datetime(2024, 6, 1),
            "jatuh_tempo": datetime(2024, 6, 8),
            "perpanjang": 0
        }
        
        # Mock input untuk kode dan tanggal hari ini
        with unittest.mock.patch('builtins.input', side_effect=["B001", "2024-06-05"]):
            self.peminjaman.perpanjang()
        
        # Cek apakah jatuh tempo telah diperbarui
        self.assertEqual(self.peminjaman.log_peminjaman["B001"]["jatuh_tempo"], datetime(2024, 6, 15))