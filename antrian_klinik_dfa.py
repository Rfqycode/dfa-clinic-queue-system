from collections import deque
from dataclasses import dataclass, field


Q = (
    "Menunggu",
    "Dipanggil",
    "Diperiksa",
    "Selesai",
)

SIGMA = (
    "daftar",
    "panggil",
    "mulai_periksa",
    "selesai_periksa",
)

DELTA = {
    ("Menunggu", "panggil"): "Dipanggil",
    ("Dipanggil", "mulai_periksa"): "Diperiksa",
    ("Diperiksa", "selesai_periksa"): "Selesai",
}

Q0 = "Menunggu"
F = ("Selesai",)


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


class MesinAntrian:
    def __init__(self, dfa):
        self.dfa = dfa
        self.semua = {}
        self.antrian = deque()
        self.log = []
        self._urutan = 0

    def daftar(self, nama):
        self._urutan += 1
        nomor = f"A-{self._urutan}"
        pasien = Pasien(nomor, nama)
        pasien.riwayat = [f"{Q0} (daftar)"]
        self.semua[nomor] = pasien
        self.antrian.append(pasien)
        self.log.append(f"DITERIMA: {nomor} - {nama} (daftar)")
        return pasien

    def panggil_berikutnya(self):
        if not self.antrian:
            self.log.append("DITOLAK: Tidak ada pasien yang menunggu")
            return None

        pasien = self.antrian.popleft()
        return self.kirim(pasien.nomor, "panggil")

    def kirim(self, nomor, symbol):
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
        self.log.append(
            f"DITERIMA: {pasien.nomor} {symbol}: {pasien.state}"
        )
        return pasien
