from collections import deque
from dataclasses import dataclass, field

# ---------------------------------------------------------------
# DFA alur pasien klinik
#
#  Terdaftar --konfirmasi--> Pemeriksaan Awal --catat_triase--> Menunggu Dokter
#  Terdaftar --batal-------> Batal
#  Menunggu Dokter --panggil--> Dipanggil --mulai_periksa--> Diperiksa
#  Diperiksa --selesai_periksa--> Menunggu Obat --serahkan_obat--> Selesai
# ---------------------------------------------------------------

Q = (
    "Terdaftar",        # sudah terdaftar, belum registrasi ulang
    "Pemeriksaan Awal",     # sudah konfirmasi, menuju petugas admin
    "Menunggu Dokter",  # data pemeriksaan awal tercatat; menunggu dipanggil
    "Dipanggil",        # dipanggil ke ruang pemeriksaan
    "Diperiksa",        # sedang diperiksa dokter
    "Menunggu Obat",    # selesai diperiksa, menunggu penyerahan obat
    "Selesai",
    "Batal",            # pasien membatalkan kunjungan
)

SIGMA = (
    "daftar",
    "konfirmasi",
    "batal",
    "catat_triase",
    "panggil",
    "mulai_periksa",
    "selesai_periksa",
    "serahkan_obat",
)

DELTA = {
    ("Terdaftar", "konfirmasi"): "Pemeriksaan Awal",
    ("Terdaftar", "batal"): "Batal",
    ("Pemeriksaan Awal", "catat_triase"): "Menunggu Dokter",
    ("Menunggu Dokter", "panggil"): "Dipanggil",
    ("Dipanggil", "mulai_periksa"): "Diperiksa",
    ("Diperiksa", "selesai_periksa"): "Menunggu Obat",
    ("Menunggu Obat", "serahkan_obat"): "Selesai",
}

Q0 = "Terdaftar"
F = ("Selesai", "Batal")


class DFA:
    def __init__(self, states, alphabet, transitions, initial, accepting):
        self.states = states
        self.alphabet = alphabet
        self.transitions = transitions
        self.initial = initial
        self.accepting = accepting

    def terima(self, state, symbol):
        if symbol not in self.alphabet:
            return None
        return self.transitions.get((state, symbol))


@dataclass
class Pasien:
    nomor: str
    nama: str
    state: str = Q0
    riwayat: list = field(default_factory=list)
    suhu: float = None
    berat: float = None
    keluhan: str = ""


class MesinAntrian:
    def __init__(self, dfa):
        self.dfa = dfa
        self.semua = {}
        self.antrian_dokter = deque()  # hanya pasien yang sudah lewat admin
        self.log = []
        self._urutan = 0

    def daftar(self, nama):
        self._urutan += 1
        nomor = f"A-{self._urutan}"
        pasien = Pasien(nomor, nama)
        pasien.riwayat = [f"{Q0} (daftar)"]
        self.semua[nomor] = pasien
        self.log.append(f"DITERIMA: {nomor} - {nama} (daftar)")
        return pasien

    def pasien_di(self, *states):
        return [p for p in self.semua.values() if p.state in states]

    def catat_triase(self, nomor, suhu, berat, keluhan):
        """Petugas admin mencatat suhu, berat badan, dan keluhan."""
        pasien = self.semua.get(nomor)
        if pasien is None:
            self.log.append(f"DITOLAK: Pasien {nomor} tidak ditemukan")
            return None
        try:
            suhu = float(str(suhu).replace(",", "."))
            berat = float(str(berat).replace(",", "."))
        except ValueError:
            self.log.append(f"DITOLAK: {nomor} suhu dan berat badan harus berupa angka")
            return pasien
        if not (30 <= suhu <= 45) or not (1 <= berat <= 300):
            self.log.append(f"DITOLAK: {nomor} suhu/berat badan di luar rentang wajar")
            return pasien
        keluhan = (keluhan or "").strip()[:200]
        if not keluhan:
            self.log.append(f"DITOLAK: {nomor} keluhan wajib diisi")
            return pasien
        return self.kirim(nomor, "catat_triase",
                          data={"suhu": suhu, "berat": berat, "keluhan": keluhan})

    def panggil_berikutnya(self):
        if self.pasien_di("Dipanggil", "Diperiksa"):
            self.log.append("DITOLAK: Masih ada pasien di ruang pemeriksaan")
            return None
        if not self.antrian_dokter:
            self.log.append("DITOLAK: Tidak ada pasien dalam antrian dokter")
            return None
        pasien = self.antrian_dokter.popleft()
        return self.kirim(pasien.nomor, "panggil")

    def kirim(self, nomor, symbol, data=None):
        pasien = self.semua.get(nomor)
        if pasien is None:
            self.log.append(f"DITOLAK: Pasien {nomor} tidak ditemukan")
            return None
        state_baru = self.dfa.terima(pasien.state, symbol)
        if state_baru is None:
            self.log.append(
                f"DITOLAK: {pasien.nomor} ({pasien.state}) tidak menerima {symbol}"
            )
            return pasien
        pasien.state = state_baru
        pasien.riwayat.append(f"{state_baru} ({symbol})")
        if data:
            for k, v in data.items():
                setattr(pasien, k, v)
        if state_baru == "Menunggu Dokter":
            self.antrian_dokter.append(pasien)
        self.log.append(f"DITERIMA: {pasien.nomor} {symbol}: {pasien.state}")
        return pasien