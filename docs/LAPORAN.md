# Laporan redesign Fase 7–18

## Halaman

| Halaman | Alamat | Keterangan |
|---|---|---|
| Beranda | `/` | komponen diseragamkan, ilustrasi, angka naik |
| Dashboard | `/dashboard` | + tabel "Pembaruan data terbaru", urutkan di ponsel |
| Data Harga | `/data` | ilustrasi, rangka muat, kartu ponsel ringkas |
| Detail komoditas | `/komoditas/<id>` | komponen diseragamkan |
| Analisis | `/analisis` | komponen diseragamkan |
| Peringatan | `/perubahan` | komponen diseragamkan |
| Riwayat | `/histori` | komponen diseragamkan |
| Masuk | `/masuk` | **baru**: dua kolom, lihat/sembunyikan sandi, validasi |
| Dashboard Admin | `/admin` | **baru** |
| Data Komoditas | `/admin/komoditas` | **baru**, hanya baca |
| Data Harga (admin) | `/admin/harga` | **baru**, hanya baca, ekspor |
| Sinkronisasi Data | `/admin/sinkron` | **baru** |
| Riwayat Sinkronisasi | `/admin/riwayat` | **baru** |
| Halaman galat | 400, 404, 405, 500 | **baru** |

Komponen pakai ulang dan token: lihat `DESIGN-SYSTEM.md`.

## Penyegaran tipografi dan warna (v10)

Palet diturunkan dari logo, dua huruf dengan peran terpisah, ukuran huruf memakai satu skala,
garis tebal diganti panel bergaris tipis, sisi publik menjadi putih, dan tampilan grafik diseragamkan.
Judul kolom "Δ Rp" / "Δ %" diganti "Selisih" / "Persen". Data dan perhitungan tidak berubah.

## Endpoint

| Metode | Alamat | Akses |
|---|---|---|
| GET | `/`, `/dashboard`, `/data`, `/histori`, `/analisis`, `/perubahan`, `/komoditas/<id>` | publik |
| GET | `/export/csv`, `/export/xlsx` | publik |
| GET, POST | `/masuk` | publik (POST memakai CSRF) |
| POST | `/keluar` | admin + CSRF |
| GET | `/admin`, `/admin/komoditas`, `/admin/harga`, `/admin/sinkron`, `/admin/riwayat` | admin |
| GET | `/admin/sinkron/status` | admin, JSON, **baru** |
| POST | `/sinkron` (`hari` = 30, 90, atau 365) | admin + CSRF |

API luar (tidak diubah): SP2KP `master/api/variant` dan endpoint harga di `sp2kp.py`.

## Perubahan backend

- Tabel baru `sinkron_log`, dibuat otomatis. Tabel lama tidak diubah.
- `admin.py` baru; `/sinkron` pindah ke sana.
- Data dibaca sekali lalu disimpan di memori sampai berkas database berubah.
- Respons teks dikompresi gzip; aset statis di-cache dengan penanda versi.
- Header `no-store` untuk halaman admin, `nosniff`, dan `X-Frame-Options`.
- Klasifikasi Aman/Waspada/Siaga dan mekanisme login tidak berubah.

## Dependensi

- Python: `flask`, `requests`, `openpyxl`.
- Frontend (disimpan lokal): Chart.js 4.4.4 (MIT), Plus Jakarta Sans dan Source Sans 3 (OFL), sebagian Bootstrap Icons 1.11.3 (MIT).
- Dihapus: Bootstrap CSS/JS, font ikon Bootstrap, Lucide, Google Fonts.

## Struktur frontend

```
templates/            _makro.html, base.html (publik), admin/, masuk.html, galat.html, halaman publik
static/css/           tokens, base, app, admin, landing
static/js/            ui (bersama), app (publik), admin, landing
static/img/           ikon.svg, komoditas.svg, pasar.svg, logo
static/vendor, fonts
```

## Hasil pengujian

- `tests/`: 19 uji lolos (rute, cari/filter/urut/halaman, klasifikasi, ekspor, login, CSRF, batas
  percobaan, akses admin, sinkronisasi berhasil/sebagian/gagal dengan API tiruan).
- Interaksi di Chromium: 35 pemeriksaan lolos, tanpa galat JavaScript.
- Lebar 1440, 1366, 1024, 768, 390, 360 px: tidak ada gulir horizontal halaman.
- axe-core (WCAG 2.1 A/AA + best practice), 15 halaman pada 1366 dan 390 px: 0 pelanggaran.

Ukuran HTML terkirim (lokal):

| Halaman | Sebelum | Sesudah (gzip) |
|---|---|---|
| Dashboard | 352 KB | 19 KB |
| Detail komoditas | 139 KB | 10 KB |
| Peringatan | 69 KB | 8 KB |

Waktu respons server turun dari sekitar 70–90 ms ke 4–15 ms (setelah data tersimpan di memori).

## Bug yang diperbaiki (ada di versi sebelumnya)

1. Galat 500 pada tanggal ekstrem (`/analisis?akhir=0001-01-01`, `/histori?akhir=0001-01-05&id=1`); kini 400 dengan pesan.
2. Setelah menekan sinkronisasi, halaman belum menunjukkan status berjalan, sehingga bisa terpicu dua kali.
3. Angka di beranda sudah diberi penanda animasi tetapi animasinya belum ada.
4. CSS bertumpuk (aturan `body` dan warna didefinisikan ulang di beberapa berkas).
5. Logo 1 MB dimuat di setiap halaman; kini WebP 41 KB.

## Belum diimplementasikan

| Hal | Alasan |
|---|---|
| Filter/kolom/grafik per kategori | database tidak menyimpan kategori |
| Tambah, ubah, hapus data di admin | backend tidak punya fungsinya dan data harus sama dengan SP2KP |
| Username dan "ingat saya" | login yang ada hanya kata sandi |
| Menu Pengaturan, area notifikasi | tidak ada fitur di belakangnya |
| Foto komoditas | tidak ada foto berlisensi; dipakai ilustrasi SVG buatan sendiri |
| Heatmap | tidak dibuat; grafik garis dan batang sudah mencakup perbandingan |
| Riwayat sinkronisasi lama | baru dicatat sejak versi ini |

## Belum diuji

- Sinkronisasi nyata ke SP2KP (jaringan lingkungan pengerjaan menolak alamatnya). Yang diuji: jalur
  berhasil dengan API tiruan dan jalur gagal koneksi sungguhan.
- Safari, Firefox, perangkat fisik, dan pembaca layar.
