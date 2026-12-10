from threading import Lock

from flask import Flask, redirect, render_template_string, request, url_for

from antrian_klinik_dfa import DFA, MesinAntrian, Q, SIGMA, DELTA, Q0, F

app = Flask(__name__)

kunci = Lock()  # cegah dua klik bersamaan merusak antrian

BADGE = {
    "Terdaftar": "waiting", "Pemeriksaan Awal": "called", "Menunggu Dokter": "waiting",
    "Dipanggil": "called", "Diperiksa": "exam", "Menunggu Obat": "exam",
    "Selesai": "done", "Batal": "done",
}


def buat_mesin_demo():
    mesin_demo = MesinAntrian(DFA(Q, SIGMA, DELTA, Q0, F))
    nama_dummy = (
        "Andi Pratama", "Budi Santoso", "Citra Lestari", "Dewi Anggraini",
        "Eko Saputra", "Farah Nabila", "Gilang Ramadhan", "Hana Permata",
        "Irfan Maulana", "Jihan Safitri", "Kevin Saputra", "Laras Wulandari",
        "Miko Firmansyah", "Nadia Putri", "Rizky Hidayat",
    )
    for nama in nama_dummy:
        mesin_demo.daftar(nama)
    return mesin_demo


mesin = buat_mesin_demo()

BASE = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{% if refresh %}<meta http-equiv="refresh" content="3">{% endif %}
<title>{{ judul }} | Klinik Sehat</title>
<link rel="stylesheet" href="{{ url_for('static', filename='styles.css') }}">
</head><body>
<header class="topbar"><div class="topbar-inner"><a class="brand" href="/"><span class="brand-mark">+</span><span class="brand-copy">Klinik Sehat<small>SISTEM ANTRIAN</small></span></a>
<nav><a class="{{ 'active' if halaman_aktif == 'petugas' else '' }}" href="/petugas">Panel Petugas</a><a class="{{ 'active' if halaman_aktif == 'layar' else '' }}" href="/layar">Layar Antrian</a><a class="{{ 'active' if halaman_aktif == 'pasien' else '' }}" href="/pasien">Daftar Pasien</a></nav></div></header>
<main>{% block isi %}{% endblock %}</main><footer>Demo sistem antrian klinik <span>•</span> Alur pasien dikelola otomatis oleh DFA</footer></body></html>"""


def halaman(judul, isi, refresh=False, halaman_aktif="", **ctx):
    tpl = BASE.replace("{% block isi %}{% endblock %}", isi)
    return render_template_string(
        tpl, judul=judul, refresh=refresh, halaman_aktif=halaman_aktif,
        badge=BADGE, **ctx
    )


@app.route("/")
def beranda():
    return redirect(url_for("petugas"))


@app.route("/pasien")
def halaman_pasien():
    isi = """<section class="hero"><div><p class="eyebrow">Pendaftaran</p><h1>Ambil nomor antrian</h1>
<p class="subtitle">Masukkan nama untuk menambahkan pasien ke daftar. Setelah itu, lakukan registrasi ulang di petugas untuk mengonfirmasi kunjungan.</p></div></section>
<section class="panel"><form method="post" action="/daftar">
<div class="field"><label for="nama">Nama pasien</label>
<input id="nama" name="nama" required maxlength="40" placeholder="Contoh: Andi Pratama"></div>
<button class="btn" type="submit">Ambil nomor</button></form></section>"""
    return halaman("Pendaftaran Pasien", isi, halaman_aktif="pasien")


@app.post("/daftar")
def daftar():
    nama = request.form.get("nama", "").strip()[:40] or "Tanpa Nama"
    with kunci:
        p = mesin.daftar(nama)
    return redirect(url_for("status", nomor=p.nomor))


@app.route("/status/<nomor>")
def status(nomor):
    p = mesin.semua.get(nomor)
    if p is None:
        return halaman("Nomor tidak ditemukan", "<p>Periksa kembali nomor antrian Anda.</p>"), 404
    posisi = [x.nomor for x in mesin.antrian_dokter].index(nomor) + 1 if p in mesin.antrian_dokter else None
    isi = """<section class="hero"><div><p class="eyebrow">Status pasien</p><h1>Status antrian</h1>
<p class="subtitle">Halaman ini diperbarui otomatis setiap 3 detik.</p></div></section>
<section class="panel"><div class="big">{{ p.nomor }}</div><h2>{{ p.nama }}</h2>
<p>Status saat ini: <span class="badge {{ badge[p.state] }}">{{ p.state }}</span></p>
{% if posisi %}<p class="muted">Urutan ke-{{ posisi }} menuju ruang pemeriksaan.</p>{% endif %}
{% if p.state == 'Terdaftar' %}<p class="notice">Silakan melakukan registrasi ulang di petugas untuk mengonfirmasi kunjungan.</p>{% endif %}
{% if p.state == 'Pemeriksaan Awal' %}<p class="notice">Silakan menuju petugas administrasi untuk pemeriksaan suhu tubuh, penimbangan berat badan, dan pencatatan keluhan.</p>{% endif %}
{% if p.state == 'Menunggu Dokter' %}<p class="notice">Silakan menunggu hingga nomor antrian Anda dipanggil.</p>{% endif %}
{% if p.state == 'Dipanggil' %}<p class="notice">Giliran Anda telah tiba. Silakan menuju ruang pemeriksaan.</p>{% endif %}
{% if p.state == 'Menunggu Obat' %}<p class="notice">Pemeriksaan telah selesai. Silakan menunggu penyerahan obat.</p>{% endif %}
{% if p.state == 'Selesai' %}<p class="notice">Pelayanan telah selesai. Terima kasih.</p>{% endif %}
{% if p.state == 'Batal' %}<p class="muted">Kunjungan dibatalkan.</p>{% endif %}
{% if p.suhu %}<p class="muted">Suhu {{ p.suhu }} °C · Berat {{ p.berat }} kg · Keluhan: {{ p.keluhan }}</p>{% endif %}
<p class="history"><b>Riwayat:</b><br>{{ p.riwayat | join(' → ') }}</p></section>"""
    return halaman("Status Antrian", isi, refresh=True, p=p, posisi=posisi)


@app.route("/petugas")
def petugas():
    isi = """<section class="page-heading"><div><div class="eyebrow"><span class="live-dot"></span> DEMO KLINIK · SIAP DIGUNAKAN</div>
<h1>Selamat datang, Petugas</h1><p class="subtitle">Registrasi ulang → pemeriksaan awal → dokter → obat.</p></div>
<form method="post" action="/demo/reset" onsubmit="return confirm('Reset demo dan kembalikan 15 pasien ke antrian?')">
<button class="btn btn-quiet" type="submit"><span class="reset-icon">↻</span> Ulangi demo</button></form></section>

<section class="stats"><article class="stat stat-wait"><div class="stat-top"><span class="stat-icon">◷</span><span class="stat-label">Menunggu dokter</span></div><div class="stat-value">{{ n }}</div><div class="stat-note">pasien telah melewati pemeriksaan awal</div></article>
<article class="stat stat-active"><div class="stat-top"><span class="stat-icon">♧</span><span class="stat-label">Sedang diperiksa</span></div><div class="stat-value">{{ 1 if pasien_aktif else 0 }}</div><div class="stat-note">pasien sedang dipanggil/diperiksa</div></article>
<article class="stat stat-done"><div class="stat-top"><span class="stat-icon">✓</span><span class="stat-label">Selesai</span></div><div class="stat-value">{{ selesai }}</div><div class="stat-note">pasien telah dilayani</div></article></section>

{% if pesan %}<div class="notice {{ 'error' if pesan.startswith('DITOLAK') else '' }}"><span class="notice-icon">{{ '!' if pesan.startswith('DITOLAK') else '✓' }}</span>{{ pesan }}</div>{% endif %}

<section class="work-grid"><div class="main-column">

<section class="panel"><div class="panel-heading"><div><span class="section-kicker">REGISTRASI</span><h2>Registrasi ulang pasien</h2></div><span class="queue-count">{{ terdaftar | length }} PASIEN</span></div>
{% if terdaftar %}<div class="table-wrap"><table><thead><tr><th>No.</th><th>Pasien</th><th>Tindakan</th></tr></thead><tbody>
{% for p in terdaftar %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td><td>
<form method="post" action="/aksi/{{ p.nomor }}/konfirmasi" style="display:inline"><button class="btn btn-primary" type="submit">Konfirmasi</button></form>
<form method="post" action="/aksi/{{ p.nomor }}/batal" style="display:inline"><button class="btn btn-quiet" type="submit">Batalkan</button></form></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Tidak ada pasien yang menunggu registrasi ulang.</div>{% endif %}</section>

<section class="panel"><div class="panel-heading"><div><span class="section-kicker">PEMERIKSAAN AWAL</span><h2>Pencatatan data pasien</h2></div><span class="queue-count">{{ admin | length }} PASIEN</span></div>
{% if admin %}{% for p in admin %}<form method="post" action="/triase/{{ p.nomor }}" style="margin-bottom:16px">
<p><b>{{ p.nomor }}</b> · {{ p.nama }}</p>
<div class="field"><label>Suhu tubuh (°C)</label><input name="suhu" required inputmode="decimal" placeholder="36.5"></div>
<div class="field"><label>Berat badan (kg)</label><input name="berat" required inputmode="decimal" placeholder="60"></div>
<div class="field"><label>Keluhan</label><input name="keluhan" required maxlength="200" placeholder="Contoh: demam dan batuk sejak 2 hari"></div>
<button class="btn btn-primary" type="submit">Simpan data pemeriksaan</button></form>{% endfor %}
{% else %}<div class="empty">Belum ada pasien yang menunggu pemeriksaan awal.</div>{% endif %}</section>

<section class="panel queue-panel"><div class="panel-heading"><div><span class="section-kicker">PELAYANAN DOKTER</span><h2>Ruang pemeriksaan</h2></div><span class="queue-count">{{ n }} MENUNGGU</span></div>
{% if pasien_aktif %}<div class="current-patient"><div class="current-label"><span class="pulse-dot"></span>{{ 'SEDANG DIPANGGIL' if pasien_aktif.state == 'Dipanggil' else 'SEDANG DIPERIKSA' }}</div>
<div class="current-main"><div><div class="current-number">{{ pasien_aktif.nomor }}</div><div class="current-name">{{ pasien_aktif.nama }}</div>
<div class="muted">{{ pasien_aktif.suhu }} °C · {{ pasien_aktif.berat }} kg · {{ pasien_aktif.keluhan }}</div></div>
{% if pasien_aktif.state == 'Dipanggil' %}<form method="post" action="/aksi/{{ pasien_aktif.nomor }}/mulai_periksa"><button class="btn btn-primary" type="submit">Mulai periksa <span>→</span></button></form>
{% else %}<form method="post" action="/aksi/{{ pasien_aktif.nomor }}/selesai_periksa"><button class="btn btn-finish" type="submit">Selesaikan pemeriksaan <span>✓</span></button></form>{% endif %}</div>
<div class="progress-track"><span class="{{ 'progress-exam' if pasien_aktif.state == 'Diperiksa' else '' }}"></span></div>
<div class="progress-labels"><span class="progress-current">Dipanggil</span><span class="{{ 'progress-current' if pasien_aktif.state == 'Diperiksa' else '' }}">Diperiksa</span><span>Penyerahan obat</span></div></div>
{% elif antrian_pertama %}<div class="next-patient"><div class="next-number">{{ antrian_pertama.nomor }}</div><div class="next-details"><span class="next-label">URUTAN SELANJUTNYA</span><strong>{{ antrian_pertama.nama }}</strong><span class="muted">Keluhan: {{ antrian_pertama.keluhan }}</span></div>
<form method="post" action="/panggil"><button class="btn btn-primary btn-call" type="submit">Panggil pasien <span>→</span></button></form></div>
{% else %}<div class="empty-state"><span class="empty-icon">✓</span><strong>Tidak ada pasien dalam antrian dokter</strong><span>Pasien akan muncul setelah pemeriksaan awal selesai.</span></div>{% endif %}</section>

<section class="panel"><div class="panel-heading"><div><span class="section-kicker">FARMASI</span><h2>Penyerahan obat</h2></div><span class="queue-count">{{ obat | length }} PASIEN</span></div>
{% if obat %}<div class="table-wrap"><table><thead><tr><th>No.</th><th>Pasien</th><th></th></tr></thead><tbody>
{% for p in obat %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td><td>
<form method="post" action="/aksi/{{ p.nomor }}/serahkan_obat"><button class="btn btn-finish" type="submit">Serahkan obat ✓</button></form></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Tidak ada pasien yang menunggu obat.</div>{% endif %}</section>

<section class="panel patient-panel"><div class="panel-heading"><div><span class="section-kicker">DAFTAR PASIEN</span><h2>Semua pasien</h2></div><span class="muted">{{ semua | length }} pasien</span></div>
{% if semua %}<div class="table-wrap"><table><thead><tr><th>No.</th><th>Pasien</th><th>Status</th></tr></thead><tbody>
{% for p in semua %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td>
<td><span class="badge {{ badge[p.state] }}">{{ p.state }}</span></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Belum ada pasien.</div>{% endif %}</section>
</div>

<aside class="side-column"><section class="panel steps-panel"><span class="section-kicker">ALUR PELAYANAN</span><h2>Proses pasien</h2>
<div class="step-list"><div class="step"><span class="step-no">01</span><div><strong>Registrasi ulang</strong><p>Pasien mengonfirmasi kehadiran untuk berobat.</p></div></div>
<div class="step"><span class="step-no">02</span><div><strong>Pemeriksaan awal</strong><p>Petugas mencatat suhu, berat badan, dan keluhan.</p></div></div>
<div class="step"><span class="step-no">03</span><div><strong>Pemeriksaan dokter</strong><p>Pasien dipanggil sesuai urutan antrian.</p></div></div>
<div class="step"><span class="step-no">04</span><div><strong>Penyerahan obat</strong><p>Pasien menunggu obat setelah pemeriksaan.</p></div></div>
<div class="step"><span class="step-no">05</span><div><strong>Selesai</strong><p>Obat diserahkan dan pelayanan tuntas.</p></div></div></div></section>
<section class="panel activity-panel"><div class="panel-heading"><div><span class="section-kicker">RIWAYAT</span><h2>Aktivitas terbaru</h2></div></div>
{% if log %}<div class="log-list">{% for item in log %}<div class="log-row {{ 'error' if item.startswith('DITOLAK') else '' }}"><span class="log-dot"></span><span>{{ item }}</span></div>{% endfor %}</div>
{% else %}<div class="empty">Aktivitas akan muncul di sini.</div>{% endif %}</section></aside></section>"""
    return halaman(
        "Panel Petugas", isi, halaman_aktif="petugas",
        semua=list(mesin.semua.values()),
        n=len(mesin.antrian_dokter),
        terdaftar=mesin.pasien_di("Terdaftar"),
        admin=mesin.pasien_di("Pemeriksaan Awal"),
        obat=mesin.pasien_di("Menunggu Obat"),
        pasien_aktif=next(iter(mesin.pasien_di("Dipanggil", "Diperiksa")), None),
        selesai=len(mesin.pasien_di("Selesai")),
        antrian_pertama=mesin.antrian_dokter[0] if mesin.antrian_dokter else None,
        log=mesin.log[-7:][::-1], pesan=request.args.get("pesan"),
    )


@app.post("/triase/<nomor>")
def triase(nomor):
    with kunci:
        mesin.catat_triase(
            nomor,
            request.form.get("suhu", ""),
            request.form.get("berat", ""),
            request.form.get("keluhan", ""),
        )
    return redirect(url_for("petugas", pesan=mesin.log[-1]))


@app.post("/panggil")
def panggil():
    with kunci:
        mesin.panggil_berikutnya()
    return redirect(url_for("petugas", pesan=mesin.log[-1]))


@app.post("/aksi/<nomor>/<simbol>")
def aksi(nomor, simbol):
    with kunci:
        mesin.kirim(nomor, simbol)  # DFA yang memutuskan valid atau tidak
    return redirect(url_for("petugas", pesan=mesin.log[-1]))


@app.post("/demo/reset")
def reset_demo():
    global mesin
    with kunci:
        mesin = buat_mesin_demo()
    return redirect(url_for("petugas", pesan="Demo telah direset. Seluruh pasien siap melakukan registrasi ulang."))


@app.route("/layar")
def layar():
    isi = """<section class="hero"><div><p class="eyebrow">Informasi pasien</p><h1>Layar antrian</h1>
<p class="subtitle">Pembaruan otomatis setiap 3 detik.</p></div></section>
<section class="panel"><div class="panel-heading"><h2>Sedang diperiksa</h2><span class="muted">{{ aktif | length }} pasien</span></div>
{% if aktif %}<div class="table-wrap"><table><thead><tr><th>Nomor</th><th>Nama</th><th>Status</th></tr></thead><tbody>
{% for p in aktif %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td>
<td><span class="badge {{ badge[p.state] }}">{{ p.state }}</span></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Belum ada pasien yang sedang diperiksa.</div>{% endif %}</section>
<section class="panel"><div class="panel-heading"><h2>Antrian dokter</h2><span class="muted">{{ menunggu | length }} pasien</span></div>
{% if menunggu %}<div class="table-wrap"><table><thead><tr><th>Nomor</th><th>Nama pasien</th><th>Status</th></tr></thead><tbody>
{% for p in menunggu %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td><td><span class="badge waiting">Menunggu</span></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Tidak ada pasien yang menunggu.</div>{% endif %}</section>
<section class="panel"><div class="panel-heading"><h2>Penyerahan obat</h2><span class="muted">{{ obat | length }} pasien</span></div>
{% if obat %}<div class="table-wrap"><table><thead><tr><th>Nomor</th><th>Nama pasien</th></tr></thead><tbody>
{% for p in obat %}<tr><td class="ticket">{{ p.nomor }}</td><td class="patient">{{ p.nama }}</td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">Tidak ada pasien yang menunggu obat.</div>{% endif %}</section>"""
    return halaman("Layar Antrian", isi, refresh=True, halaman_aktif="layar",
                   aktif=mesin.pasien_di("Dipanggil", "Diperiksa"),
                   menunggu=list(mesin.antrian_dokter),
                   obat=mesin.pasien_di("Menunggu Obat"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)