# PRISMA Kabupaten Gianyar

Pemantauan harga bahan pokok Kabupaten Gianyar dari data SP2KP Kementerian Perdagangan.

## Menjalankan

Perlu Python 3.10 atau lebih baru.

```
pip install -r requirements.txt
python app.py          # buka http://127.0.0.1:5000
```

Semua aset (font, ikon, Chart.js) sudah ada di `static/`, jadi tampilan tidak butuh CDN.
Internet hanya diperlukan untuk sinkronisasi.

## Login admin

Saat `python app.py` dijalankan pertama kali, terminal meminta kata sandi admin.
Cukup sekali: hash-nya disimpan di `.sandi_admin` (jangan dibagikan atau di-commit).

    python app.py --ganti-sandi   # ganti atau reset kata sandi

`PRISMA_ADMIN_PASSWORD` masih bisa dipakai (misalnya di server) dan diutamakan.
`PRISMA_SECRET_KEY` opsional. Tanpa itu, sesi login berakhir setiap aplikasi dijalankan ulang.
Panel admin ada di `/admin`.

## Sinkronisasi data

```
python sync.py         # 30 hari terakhir
python sync.py 90      # rentang lebih panjang
```

Bisa juga dari Panel admin > Sinkronisasi Data. Untuk otomatis harian, jadwalkan
`python sync.py` di Task Scheduler. Setiap proses tercatat di Riwayat Sinkronisasi.

## Pengujian

```
python -m unittest discover tests
```

Uji memakai salinan database dan tiruan API, jadi `harga.db` tidak disentuh.

## Sebelum dipasang di server

`python app.py` memakai server bawaan Flask untuk pemakaian lokal. Untuk server publik:
gunakan server WSGI (misalnya `waitress`), aktifkan HTTPS, dan isi `PRISMA_SECRET_KEY`.

Dokumentasi lain: `docs/DESIGN-SYSTEM.md` dan `docs/LAPORAN.md`.
