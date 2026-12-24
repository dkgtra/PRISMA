# Design system PRISMA

## Token (`static/css/tokens.css`)

Warna diturunkan dari logo PRISMA (navy, biru, jingga).

| Kelompok | Variabel | Nilai |
|---|---|---|
| Utama / sekunder / aksen | `--primer` `--sekunder` `--aksen` | #0E2247, #1565B0, #E8920F |
| Latar / permukaan / garis | `--latar` `--permukaan` `--garis` `--garis-sedang` `--garis-kuat` | #F6F7F9, #FFFFFF, #E4E7EE, #CDD3DF, #8490A6 |
| Teks utama / sekunder | `--teks` `--teks-2` | #16223B, #526079 |
| Sukses / waspada / bahaya / info | `--sukses` `--waspada` `--bahaya` `--info` (+ `-teks`) | #17804F, #B7860B, #C4372F, #1565B0 |
| Huruf judul | `--huruf-judul` | Plus Jakarta Sans 700: judul dan angka besar |
| Huruf isi | `--huruf` | Source Sans 3 400/600/700: teks, tabel, tombol, grafik |
| Ukuran | `--t-xs` `--t-s` `--t-m` `--t-l` `--t-xl` `--t-2xl` | 13, 14,4, 16, 18, 22, 25–30 px |
| Ukuran angka | `--t-angka` `--t-angka-l` `--t-hero` | 26, 40, 34–54 px |
| Jarak | `--s1` … `--s6` | 4, 8, 16, 24, 40, 72 px |
| Sudut / bayangan | `--r1` `--r2` `--r3` `--bayang-1` `--bayang-2` | 6, 8, 12 px |
| Durasi | `--cepat` `--sedang` `--lambat` | 160, 260, 450 ms |
| Easing | `--ease` | cubic-bezier(.2,.7,.3,1) |

Aturan pemakaian:

- Jingga hanya penanda merek (menu aktif, urutan tabel aktif), tidak pernah untuk status.
- Versi `-teks` dipakai untuk tulisan agar kontrasnya memenuhi WCAG AA.
- Warna grafik antarkomoditas: #1565B0, #D9730D, #00897B, #7B55C7, #C2457E (`WARNA_GRAFIK` di `js/ui.js`),
  sudah diperiksa untuk buta warna. Merah/hijau tidak dipakai agar tidak terbaca sebagai status.

## Berkas CSS

| Berkas | Isi |
|---|---|
| `tokens.css` | token dan font |
| `base.css` | tombol, formulir, panel, lencana, alert, toast, dialog, keadaan kosong, rangka muat, tooltip, motion |
| `app.css` | sidebar, topbar, breadcrumb, footer, tabel, pagination, grafik, filter, tata letak responsif |
| `admin.css` | tema panel admin dan halaman masuk |
| `landing.css` | khusus beranda |

## Komponen pakai ulang

Makro di `templates/_makro.html`:

| Makro | Fungsi |
|---|---|
| `ikon(nama)` | ikon dari sprite `img/ikon.svg` (Bootstrap Icons) |
| `gbr(nama)` | foto atau ilustrasi komoditas |
| `lencana(status)` | status dengan warna, ikon, dan teks |
| `remah(jejak)` | breadcrumb |
| `nomor(rute, hal, n, arg)` | pagination |
| `kosong(judul, isi)` | keadaan kosong, bisa diberi tombol lewat `{% call %}` |
| `peringatan(jenis, judul, isi)` | alert sebaris |
| `dialog_konfirmasi()` | dialog konfirmasi |

Kelas: `.btn` (`-primary`, `-outline-primary`, `-light`, `-sm`), `.form-control`, `.form-select`,
`.panel`, `.kepala`, `.kepala-bagian`, `.ringkas`, `.filter`, `.kartu-ponsel`, `.grafik`.

Perilaku (`js/ui.js`): `toast(pesan, {jenis, urung})`, `<form data-konfirmasi data-judul data-ya>`,
`<form data-rangka="#hasil">`, `[data-kirim]`, `[data-hitung]`, `.muncul`.

## Gerak

Interaksi 160 ms, transisi 260 ms, pemunculan 450 ms. Tanpa efek pantul.
`prefers-reduced-motion` mematikan seluruh animasi, termasuk grafik dan angka naik.

## Foto komoditas

Simpan `static/img/komoditas/<kelompok>.webp` (persegi, sekitar 128 px) untuk mengganti ilustrasi.
Kelompok: beras, cabai, bawang, bawang-putih, daging, ayam, telur, ikan, minyak, karung, susu,
sayur, tomat, umbi, kacang, tahu, mie, buah, lain.
