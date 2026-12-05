from models.Pengguna import Pengguna, DataTidakValidError, ROLE_ADMIN


class DaftarAkun:
    def __init__(self):
        self._data = {}

    def tambah(self, pengguna):
        if pengguna.id_pengguna in self._data:
            raise DataTidakValidError("ID sudah dipakai.")
        self._data[pengguna.id_pengguna] = pengguna

    def semua(self):
        return list(self._data.values())

    def cari(self, id_pengguna):
        kunci = str(id_pengguna).strip()
        if not kunci.isdigit():
            return None
        return self._data.get(int(kunci))

    def _id_baru(self):
        terakhir = max((i for i, p in self._data.items() if p.role != ROLE_ADMIN), default=0)
        baru = terakhir + 1
        while baru in self._data:
            baru += 1
        return baru

    def daftar(self, nama, password, konfirmasi):  
        if password != konfirmasi:
            raise DataTidakValidError("Konfirmasi password tidak sama.")
        pengguna = Pengguna(self._id_baru(), nama, password)   
        self.tambah(pengguna)
        return pengguna
