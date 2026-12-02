# Sistem Antrian Klinik

Aplikasi demo antrian klinik berbasis Flask. Panel petugas sudah berisi 15 pasien dummy, sehingga alur pelayanan dapat langsung didemonstrasikan tanpa mengisi antrian secara manual.

## Menjalankan aplikasi

Gunakan Python 3.9 atau yang lebih baru.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Buka [http://localhost:5000](http://localhost:5000). Halaman utama menampilkan panel petugas.

## Demo alur pelayanan

1. Klik **Panggil pasien** untuk memanggil pasien terdepan.
2. Klik **Mulai periksa** untuk memindahkan pasien ke status pemeriksaan.
3. Klik **Tandai selesai** setelah pelayanan selesai.
4. Ulangi untuk pasien berikutnya. Tombol **Ulangi demo** mengembalikan 15 pasien ke antrian awal.

## Halaman

- `/` atau `/petugas` — panel petugas dan kendali antrian.
- `/layar` — tampilan ruang tunggu yang diperbarui otomatis.
- `/pasien` — formulir pendaftaran pasien tambahan.

Data antrian disimpan di memori dan akan kembali ke kondisi awal saat aplikasi dijalankan ulang.
