# Sistem Antrian Klinik (DFA)

Aplikasi demo antrian klinik berbasis **Flask** yang alur pelayanan pasiennya dikendalikan oleh sebuah **Deterministic Finite Automaton (DFA)**. Setiap perubahan status pasien harus lewat tabel transisi DFA, sehingga langkah yang tidak sah (misalnya melompat dari "Terdaftar" langsung ke "Diperiksa") otomatis ditolak.

Panel petugas sudah berisi 15 pasien dummy, jadi alur bisa langsung didemonstrasikan tanpa mengisi antrian manual.

## Menjalankan aplikasi

Butuh Python 3.9 atau lebih baru.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Buka <http://localhost:5000>. Halaman utama langsung masuk ke panel petugas.

Jika `requirements.txt` tidak ada atau kosong, cukup `pip install flask`.

## Halaman

| URL | Fungsi |
|---|---|
| `/` atau `/petugas` | Panel petugas: registrasi ulang, pemeriksaan awal, ruang dokter, penyerahan obat |
| `/layar` | Layar ruang tunggu (auto-refresh 3 detik) |
| `/pasien` | Formulir pendaftaran pasien tambahan |
| `/status/<nomor>` | Status dan riwayat satu pasien (auto-refresh 3 detik) |

## Alur pelayanan

1. **Registrasi ulang** – Pasien yang sudah terdaftar melakukan registrasi ulang untuk mengonfirmasi kunjungan (**Konfirmasi**) atau membatalkannya (**Batalkan** → *Batal*).
2. **Pemeriksaan awal** – Pasien yang terkonfirmasi menuju petugas administrasi untuk pengukuran suhu tubuh, penimbangan berat badan, dan pencatatan keluhan.
3. **Antrian dokter** – Pasien menunggu dipanggil sesuai urutan. Hanya pasien yang data pemeriksaan awalnya sudah tercatat yang masuk antrian. Setelah dipanggil (*Dipanggil*), pasien diperiksa dokter (*Diperiksa*).
4. **Penyerahan obat** – Setelah keluar dari ruang pemeriksaan, pasien menunggu obat.
5. **Selesai** – Obat diserahkan dan pelayanan tuntas.

```mermaid
stateDiagram-v2
    [*] --> Terdaftar
    Terdaftar --> PemeriksaanAwal: konfirmasi
    Terdaftar --> Batal: batal
    PemeriksaanAwal --> MenungguDokter: catat_triase
    MenungguDokter --> Dipanggil: panggil
    Dipanggil --> Diperiksa: mulai_periksa
    Diperiksa --> MenungguObat: selesai_periksa
    MenungguObat --> Selesai: serahkan_obat
    Selesai --> [*]
    Batal --> [*]
```

## Laporan: model DFA

DFA didefinisikan sebagai lima serangkai **M = (Q, Σ, δ, q₀, F)**.

**Q (himpunan state)**

`Terdaftar`, `Pemeriksaan Awal`, `Menunggu Dokter`, `Dipanggil`, `Diperiksa`, `Menunggu Obat`, `Selesai`, `Batal`

**Σ (alfabet / aksi)**

`daftar`, `konfirmasi`, `batal`, `catat_triase`, `panggil`, `mulai_periksa`, `selesai_periksa`, `serahkan_obat`

**q₀ (state awal)**: `Terdaftar`

**F (state akhir)**: `Selesai`, `Batal`

**δ (fungsi transisi)**

| State saat ini | Aksi | State berikutnya |
|---|---|---|
| Terdaftar | konfirmasi | Pemeriksaan Awal |
| Terdaftar | batal | Batal |
| Pemeriksaan Awal | catat_triase | Menunggu Dokter |
| Menunggu Dokter | panggil | Dipanggil |
| Dipanggil | mulai_periksa | Diperiksa |
| Diperiksa | selesai_periksa | Menunggu Obat |
| Menunggu Obat | serahkan_obat | Selesai |

Pasangan (state, aksi) yang tidak ada di tabel di atas **ditolak** dan dicatat di log sebagai `DITOLAK`. Karena transisinya deterministik, setiap pasangan yang valid hanya punya satu state tujuan.

> `daftar` ada di alfabet tetapi bukan transisi: ia membuat pasien baru langsung di state awal `Terdaftar`.

## Laporan: struktur program

```
.
├── app.py                  # Flask: routing + template HTML (Jinja)
├── antrian_klinik_dfa.py   # DFA, data pasien, dan mesin antrian
├── static/styles.css       # Tampilan
├── requirements.txt
└── README.md
```

**`antrian_klinik_dfa.py`**

- `DFA` – menyimpan Q, Σ, δ, q₀, F. Method `terima(state, simbol)` mengembalikan state berikutnya, atau `None` jika transisi tidak sah.
- `Pasien` – dataclass: nomor, nama, state, riwayat, serta suhu, berat badan, dan keluhan dari pemeriksaan awal.
- `MesinAntrian` – pengelola semua pasien dan antrian dokter (`deque`).
  - `daftar(nama)` membuat pasien baru dengan nomor `A-n`.
  - `kirim(nomor, simbol)` menjalankan satu transisi lewat DFA, mencatat riwayat dan log. Pasien masuk `antrian_dokter` otomatis saat state menjadi *Menunggu Dokter*.
  - `catat_triase(...)` memvalidasi input admin lalu memanggil `kirim(..., "catat_triase")`.
  - `panggil_berikutnya()` mengambil pasien terdepan di antrian dokter.

**`app.py`**

- Route Flask untuk tiap halaman dan aksi. Route `/aksi/<nomor>/<simbol>` bersifat generik: ia hanya meneruskan simbol ke DFA, dan DFA yang memutuskan valid atau tidak.
- `threading.Lock` mencegah dua klik bersamaan merusak antrian.
- Data disimpan di memori (tanpa database).

## Aturan dan validasi

- Suhu badan harus angka 30–45 °C, berat badan 1–300 kg, keluhan wajib diisi (maks. 200 karakter). Koma desimal (`37,5`) diterima.
- Pasien hanya bisa dipanggil dokter setelah data admin tersimpan.
- Satu dokter hanya menangani satu pasien: pemanggilan ditolak selama masih ada pasien berstatus *Dipanggil* atau *Diperiksa*.
- Semua penolakan tampil sebagai notifikasi merah dan tercatat di riwayat aktivitas.

## Pengujian

Alur sudah dicoba dengan test client Flask:

- Alur lengkap `Terdaftar → … → Selesai` berhasil dan riwayat tercatat berurutan.
- Pembatalan (`Terdaftar → Batal`) berhasil.
- Lompatan state (mis. `mulai_periksa` dari *Terdaftar*) ditolak.
- Panggil saat antrian dokter kosong ditolak.
- Input suhu non-angka ditolak.
- Semua halaman (`/petugas`, `/layar`, `/pasien`, `/status/<nomor>`) merespons 200.

## Keterbatasan

- Data hilang saat aplikasi dijalankan ulang (hanya di memori).
- Belum ada login/peran: semua aksi dilakukan dari satu panel petugas.
- Hanya satu ruang dokter dan satu antrian.
- Registrasi ulang dilakukan petugas, belum oleh pasien sendiri.
- Server pengembangan Flask, belum untuk produksi.