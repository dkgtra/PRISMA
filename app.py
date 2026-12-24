import csv, gzip, io
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, abort, render_template, request, send_file, url_for
from openpyxl import Workbook
from werkzeug.exceptions import HTTPException
from admin import pasang_admin
from auth import pasang
from lapor import pasang_lapor
from datetime import date as _hari
from services import angka, banding, muat, persen, rupiah, tgl

app = Flask(__name__)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = timedelta(days=7)  # aman: alamat aset memuat versi file
pasang(app)
pasang_admin(app)
pasang_lapor(app)
app.jinja_env.filters.update(tgl=tgl, rp=rupiah, pct=persen, angka=angka)
STATIS = Path(app.static_folder)

def aset(nama):
    return url_for("static", filename=nama, v=int((STATIS / nama).stat().st_mtime))

import foto_komoditas

GRUP = (("telur", "telur"), ("ayam", "ayam"), ("daging", "daging"), ("ikan", "ikan"), ("udang", "ikan"),
        ("beras", "beras"), ("cabai", "cabai"), ("bawang putih", "bawang-putih"), ("bawang", "bawang"),
        ("minyak", "minyak"), ("gula", "karung"), ("garam", "karung"), ("tepung", "karung"), ("susu", "susu"),
        ("kacang panjang", "sayur"), ("kacang", "kacang"), ("kedelai", "kacang"), ("tahu", "tahu"), ("tempe", "tahu"),
        ("mie", "mie"), ("pisang", "buah"), ("jeruk", "buah"), ("tomat", "tomat"), ("kentang", "umbi"),
        ("ketela", "umbi"), ("sawi", "sayur"), ("kangkung", "sayur"), ("ketimun", "sayur"))

def gambar_komoditas(nama):
    """(kelompok ilustrasi, alamat foto atau None). Urutan: foto khusus komoditas, foto unduhan, foto kelompok."""
    g = next((g for kata, g in GRUP if kata in nama.lower()), "lain")
    for calon in (foto_komoditas.slug(nama), foto_komoditas.slug(foto_komoditas.artikel(nama)), g):
        berkas = foto_komoditas.cari(calon)
        if berkas:
            return g, aset(f"img/komoditas/{berkas.name}")
    return g, None

app.jinja_env.globals.update(aset=aset, gambar_komoditas=gambar_komoditas)

@app.after_request
def rapikan(r):
    if request.path.startswith(("/admin", "/masuk")):
        r.headers["Cache-Control"] = "no-store"
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("X-Frame-Options", "DENY")
    jenis = (r.mimetype or "")
    if (r.status_code == 200 and "gzip" in request.headers.get("Accept-Encoding", "") and not r.headers.get("Content-Encoding")
            and (jenis.startswith("text/") or jenis in ("application/json", "application/javascript", "image/svg+xml"))):
        r.direct_passthrough = False
        isi = r.get_data()
        if len(isi) > 1000:
            r.set_data(gzip.compress(isi, 5))
            r.headers["Content-Encoding"] = "gzip"
            r.headers.add("Vary", "Accept-Encoding")
    return r

PESAN_GALAT = {400: "Permintaan tidak dapat diproses", 404: "Halaman tidak ditemukan",
               405: "Alamat ini tidak bisa dibuka langsung", 500: "Terjadi gangguan pada sistem"}

@app.errorhandler(Exception)
def galat(e):
    kode = e.code if isinstance(e, HTTPException) else 500
    if isinstance(e, HTTPException) and kode < 400:
        return e
    if kode == 500:
        app.logger.exception(e)
    rinci = e.description if kode == 400 else "Silakan coba kembali atau buka halaman lain."
    # dirender tanpa context processor agar tetap tampil walau database bermasalah
    return app.jinja_env.get_template("galat.html").render(kode=kode, judul=PESAN_GALAT.get(kode, "Terjadi kesalahan"),
                                                           rinci=rinci, aset=aset, url_for=url_for), kode

def pilih_tanggal(tanggal):
    minta = request.args.get("tgl")
    if not minta: return tanggal[-1] if tanggal else None
    return max((t for t in tanggal if t <= minta), default=None)

@app.context_processor
def umum():
    _, tanggal, meta = muat()
    try: diminta = _hari.fromisoformat(request.args.get("tgl", "")).isoformat()
    except ValueError: diminta = None
    return dict(diminta=diminta, semua=tanggal, terbaru=tanggal[-1] if tanggal else None, meta=meta)

@app.route("/")
def beranda():
    item, tanggal, _ = muat()
    t = tanggal[-1] if tanggal else None
    baris = [banding(k, t) for k in item if t in k["harga"]]
    urut = sorted(baris, key=lambda b: -abs(b["persen"] or 0))
    pilih = []
    for kata in ("beras", "cabai", "telur", "bawang", "minyak", "gula"):
        pilih += next(([b] for b in urut if kata in b["nama"].lower() and b not in pilih), [])
    pilih = (pilih + [b for b in urut if b not in pilih])[:6]
    pilih.sort(key=lambda b: -abs(b["persen"] or 0))
    kelompok = {s: [b for b in urut if b["status"] == s] for s in ("Aman", "Waspada", "Siaga")}
    seri = tanggal[-30:]
    grafik = dict(label=[tgl(x, True) for x in seri], awal=pilih[0]["id"] if pilih else None,
                  item=[dict(id=k["id"], nama=k["nama"], harga=[k["harga"].get(x) for x in seri]) for k in item])
    return render_template("beranda.html", t=t, pilih=pilih, kelompok=kelompok, total=len(baris), grafik=grafik, cincin=urut[:12])

@app.route("/dashboard")
def dashboard():
    item, tanggal, _ = muat()
    t = pilih_tanggal(tanggal)
    baris = [banding(k, t) for k in item if t in k["harga"]]
    ada = sorted((b for b in baris if b["persen"] is not None), key=lambda b: -abs(b["persen"]))
    hitung = {s: sum(b["status"] == s for b in ada) for s in ("Aman", "Waspada", "Siaga")}
    naik = [b for b in ada if b["delta"] > 0]
    turun = [b for b in ada if b["delta"] < 0]
    stabil = len(ada) - len(naik) - len(turun)
    seri = [t_ for t_ in tanggal if t and t_ <= t]
    grafik = dict(tanggal=seri, label=[tgl(x, True) for x in seri],
                  item=[dict(id=k["id"], nama=k["nama"], harga=[k["harga"].get(x) for x in seri]) for k in item],
                  awal=[b["id"] for b in ada[:3]])
    pembaruan = []
    for x in reversed(seri[-5:]):
        b = [banding(k, x) for k in item if x in k["harga"]]
        pembaruan.append(dict(t=x, banyak=len(b), naik=sum((v["delta"] or 0) > 0 for v in b), turun=sum((v["delta"] or 0) < 0 for v in b)))
    return render_template("dashboard.html", pembaruan=pembaruan, baris=baris, t=t, total=len(baris), banyak=len(ada), hitung=hitung,
                           naik=naik, turun=turun, stabil=stabil, top=[b for b in ada if b["delta"]][:3], grafik=grafik)

@app.route("/komoditas/<int:kid>")
def detail(kid):
    item, tanggal, _ = muat()
    k = next((x for x in item if x["id"] == kid), None) or abort(404)
    riwayat = [(t, banding(k, t)) for t in reversed(k["urut"])]
    grafik = dict(tanggal=tanggal, label=[tgl(x, True) for x in tanggal], awal=[kid],
                  item=[dict(id=kid, nama=k["nama"], harga=[k["harga"].get(x) for x in tanggal])])
    return render_template("detail.html", k=k, riwayat=riwayat, grafik=grafik)

@app.route("/analisis")
def analisis():
    item, tanggal, _ = muat()
    if not tanggal: return render_template("analisis.html", ada=[], awal="", akhir="", cepat=[], total=0)
    akhir = request.args.get("akhir") or tanggal[-1]
    mundur = lambda n: (datetime.fromisoformat(akhir) - timedelta(days=n)).date().isoformat()
    try:
        cepat = [(label, mundur(n)) for label, n in (("30 hari", 30), ("90 hari", 90), ("1 tahun", 365))]
    except (ValueError, OverflowError):
        abort(400, "Format tanggal tidak dikenali.")
    awal = request.args.get("awal") or cepat[0][1]
    seri = [t for t in tanggal if awal <= t <= akhir]
    ada = []
    for k in item:
        h = [k["harga"][t] for t in seri if t in k["harga"]]
        if len(h) > 1:
            ada.append(dict(id=k["id"], nama=k["nama"], satuan=k["satuan"], awal=h[0], akhir=h[-1], maks=max(h), mins=min(h),
                            delta=h[-1] - h[0], persen=(h[-1] - h[0]) / h[0] * 100, rentang=(max(h) - min(h)) / min(h) * 100))
    ada.sort(key=lambda b: -abs(b["persen"]))
    grafik = dict(tanggal=seri, label=[tgl(x, True) for x in seri], awal=[b["id"] for b in ada[:3]],
                  item=[dict(id=k["id"], nama=k["nama"], harga=[k["harga"].get(x) for x in seri]) for k in item])
    return render_template("analisis.html", ada=ada, awal=awal, akhir=akhir, cepat=cepat, total=len(ada), grafik=grafik,
        naik=sorted((b for b in ada if b["delta"] > 0), key=lambda b: -b["persen"]),
        turun=sorted((b for b in ada if b["delta"] < 0), key=lambda b: b["persen"]),
        stabil=[b for b in ada if b["rentang"] < 1])

@app.route("/perubahan")
def perubahan():
    item, tanggal, _ = muat()
    t = pilih_tanggal(tanggal)
    baris = []
    for k in item:
        if t not in k["harga"]: continue
        hari = [x for x in k["urut"] if x <= t][-30:]
        h = [k["harga"][x] for x in hari]
        r = max(h) - min(h)
        titik = " ".join(f"{i * 100 / max(len(h) - 1, 1):.1f},{28 - (v - min(h)) / r * 26 if r else 15:.1f}" for i, v in enumerate(h))
        baris.append(dict(banding(k, t), lalu=hari[-2] if len(hari) > 1 else None, titik=titik,
                          maks=max(h), mins=min(h), banyak=len(h)))
    baris.sort(key=lambda b: -abs(b["persen"] or 0))
    return render_template("perubahan.html", t=t, baris=baris,
                           hitung={s: sum(b["status"] == s for b in baris) for s in ("Siaga", "Waspada", "Aman")})

def matriks():
    item, tanggal, _ = muat()
    a = request.args
    awal, akhir, q, kid = a.get("awal"), a.get("akhir"), a.get("q", "").strip(), a.get("id", type=int)
    kolom = [t for t in tanggal if (not awal or t >= awal) and (not akhir or t <= akhir)]
    if not awal: kolom = kolom[-7:]
    baris = [dict(k, sel=[banding(k, t) for t in kolom]) for k in item
             if (not kid or k["id"] == kid) and q.lower() in k["nama"].lower()]
    return item, kolom, baris

URUT = dict(nama=("Nama A–Z", lambda b: b["nama"].lower()), murah=("Harga terendah", lambda b: b["harga"]),
            mahal=("Harga tertinggi", lambda b: -b["harga"]), ubah=("Perubahan terbesar", lambda b: -abs(b["persen"] or 0)))

@app.route("/data")
def data():
    item, tanggal, _ = muat()
    a = request.args
    t = pilih_tanggal(tanggal)
    q, status = a.get("q", "").strip(), a.get("status", "")
    urut = a.get("urut") if a.get("urut") in URUT else "nama"
    baris = [banding(k, t) for k in item if t in k["harga"] and q.lower() in k["nama"].lower()]
    baris = sorted((b for b in baris if not status or b["status"] == status), key=URUT[urut][1])
    n = max(1, -(-len(baris) // 15))
    hal = min(max(a.get("hal", 1, type=int), 1), n)
    arg = dict(tgl=a.get("tgl", ""), q=q, status=status, urut=urut)
    return render_template("data.html", t=t, baris=baris[(hal-1)*15:hal*15], jumlah=len(baris),
                           hal=hal, n=n, arg=arg, pilihan=URUT)

@app.route("/histori")
def histori():
    a = request.args
    for x in (a.get("awal"), a.get("akhir")):
        try:
            if x and datetime.fromisoformat(x).year < 1900:
                raise ValueError
        except ValueError:
            abort(400, "Format tanggal tidak dikenali.")
    item, kolom, baris = matriks()
    k = next((x for x in item if x["id"] == a.get("id", type=int)), None)
    if k: return riwayat_satu(item, k)
    n = max(1, -(-len(baris) // 15))
    hal = min(max(a.get("hal", 1, type=int), 1), n)
    nk = max(1, -(-len(kolom) // 31))  # tanggal dibagi per 31 kolom
    kol = min(max(a.get("kol", 1 if a.get("awal") else nk, type=int), 1), nk)
    iris = slice((kol - 1) * 31, kol * 31)
    tampil = [dict(b, sel=b["sel"][iris]) for b in baris[(hal-1)*15:hal*15]]
    return render_template("histori.html", k=None, item=item, kolom=kolom[iris], baris=tampil, total=len(kolom), kol=kol, nk=nk,
                           jumlah=len(baris), hal=hal, n=n, arg={x: v for x, v in a.items() if x != "hal"})

def riwayat_satu(item, k):
    a = request.args
    semua = k["urut"]
    akhir = a.get("akhir") or semua[-1]
    awal = a.get("awal") or (datetime.fromisoformat(akhir) - timedelta(days=30)).date().isoformat()
    seri = [t for t in semua if awal <= t <= akhir]
    lalu = [t for t in semua if t < awal][-len(seri):] if seri else []
    def ringkas(ts):
        h = [k["harga"][t] for t in ts]
        return dict(rata=sum(h) / len(h), mins=min(h), maks=max(h), dari=ts[0], sampai=ts[-1], banyak=len(h)) if h else None
    kini, dulu = ringkas(seri), ringkas(lalu)
    urut = a.get("urut", "baru")
    catatan = [(t, banding(k, t)) for t in seri]
    if urut in ("mahal", "murah"): catatan.sort(key=lambda x: x[1]["harga"], reverse=urut == "mahal")
    elif urut != "lama": catatan.reverse()
    n = max(1, -(-len(catatan) // 20))
    hal = min(max(a.get("hal", 1, type=int), 1), n)
    grafik = dict(tanggal=seri, label=[tgl(x, True) for x in seri], awal=[k["id"]],
                  item=[dict(id=k["id"], nama=k["nama"], harga=[k["harga"][x] for x in seri])])
    cepat = [(l, (datetime.fromisoformat(akhir) - timedelta(days=d)).date().isoformat()) for l, d in (("30 hari", 30), ("90 hari", 90), ("1 tahun", 365))]
    return render_template("histori.html", k=k, item=item, awal=awal, akhir=akhir, kini=kini, dulu=dulu,
        selisih=(kini["rata"] - dulu["rata"]) / dulu["rata"] * 100 if kini and dulu else None,
        catatan=catatan[(hal-1)*20:hal*20], grafik=grafik, cepat=cepat, urut=urut, hal=hal, n=n,
        arg=dict(id=k["id"], awal=awal, akhir=akhir, urut=urut))

@app.route("/export/<jenis>")
def export(jenis):
    _, kolom, baris = matriks()
    isi = [["No", "Komoditas", "Satuan"] + [f"{tgl(t)} {s}" for t in kolom for s in ("Harga", "Δ Rp", "Δ %")]]
    for no, k in enumerate(baris, 1):
        isi.append([no, k["nama"], k["satuan"]] + [v for s in k["sel"] for v in
                   (s["harga"], s["delta"], None if s["persen"] is None else round(s["persen"], 2))])
    buf = io.BytesIO()
    if jenis == "xlsx":
        wb = Workbook(); ws = wb.active; ws.title = "Data Harga"
        for r in isi: ws.append(r)
        ws.freeze_panes = "D2"; ws.column_dimensions["B"].width = 34
        for i in range(4, ws.max_column + 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = 22
        wb.save(buf)
    else:
        jenis = "csv"; s = io.StringIO(); csv.writer(s).writerows(isi)
        buf.write(s.getvalue().encode("utf-8-sig"))
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"prisma-harga.{jenis}")

if __name__ == "__main__":
    import sys
    from auth import siapkan_sandi
    siapkan_sandi(ganti="--ganti-sandi" in sys.argv)
    app.run(debug=False)
