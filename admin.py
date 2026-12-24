"""Panel admin. Data harga hanya dibaca: satu-satunya sumber perubahan adalah sinkronisasi SP2KP."""
import subprocess, sys
from datetime import datetime
from pathlib import Path
from flask import flash, jsonify, redirect, render_template, request, url_for
from auth import wajib_admin
from lapor import daftar_laporan, jumlah_laporan
from services import cari_harga, koneksi, muat, riwayat_sinkron, sedang_sinkron, set_meta

RENTANG = (30, 90, 365)

def halaman(jumlah, per):
    """(halaman aktif, jumlah halaman) dari parameter ?hal= yang sudah dibatasi."""
    n = max(1, -(-jumlah // per))
    return min(max(request.args.get("hal", 1, type=int), 1), n), n

def ringkas_komoditas():
    item, tanggal, _ = muat()
    terbaru = tanggal[-1] if tanggal else None
    return [dict(id=k["id"], nama=k["nama"], satuan=k["satuan"], banyak=len(k["urut"]), pertama=k["urut"][0],
                 akhir=k["urut"][-1], harga=k["harga"][k["urut"][-1]], tertinggal=k["urut"][-1] != terbaru) for k in item]

def pasang_admin(app):
    @app.route("/admin")
    @wajib_admin
    def admin_dashboard():
        _, tanggal, meta = muat()
        daftar = ringkas_komoditas()
        _, log = riwayat_sinkron(5)
        return render_template("admin/dashboard.html", komoditas=len(daftar), jumlah_harga=sum(k["banyak"] for k in daftar),
                               tanggal=tanggal, tertinggal=[k for k in daftar if k["tertinggal"]], log=log,
                               berjalan=sedang_sinkron(meta), laporan=daftar_laporan(3))

    @app.route("/admin/komoditas")
    @wajib_admin
    def admin_komoditas():
        a = request.args
        q, kondisi, satuan = a.get("q", "").strip(), a.get("kondisi", ""), a.get("satuan", "")
        urut = a.get("urut", "nama")
        semua = ringkas_komoditas()
        daftar = [k for k in semua if q.lower() in k["nama"].lower() and (not satuan or k["satuan"] == satuan)
                  and (kondisi != "tertinggal" or k["tertinggal"]) and (kondisi != "lengkap" or not k["tertinggal"])]
        kunci = dict(nama=lambda k: k["nama"].lower(), banyak=lambda k: -k["banyak"], akhir=lambda k: k["akhir"])
        daftar.sort(key=kunci.get(urut, kunci["nama"]))
        hal, n = halaman(len(daftar), 15)
        return render_template("admin/komoditas.html", daftar=daftar[(hal - 1) * 15:hal * 15], jumlah=len(daftar), hal=hal, n=n,
                               satuan_ada=sorted({k["satuan"] for k in semua}), arg=dict(q=q, kondisi=kondisi, satuan=satuan, urut=urut))

    @app.route("/admin/harga")
    @wajib_admin
    def admin_harga():
        a = request.args
        kid, awal, akhir = a.get("id", type=int), a.get("awal", ""), a.get("akhir", "")
        q = a.get("q", "").strip()
        jumlah, _ = cari_harga(kid, awal, akhir, q, 0)
        hal, n = halaman(jumlah, 25)
        _, baris = cari_harga(kid, awal, akhir, q, 25, (hal - 1) * 25)
        item = muat()[0]
        return render_template("admin/harga.html", baris=baris, jumlah=jumlah, hal=hal, n=n, item=item,
                               arg=dict(id=kid or "", awal=awal, akhir=akhir, q=q))

    @app.route("/admin/sinkron")
    @wajib_admin
    def admin_sinkron():
        meta = muat()[2]
        _, log = riwayat_sinkron(1)
        return render_template("admin/sinkron.html", terakhir_log=log[0] if log else None,
                               berjalan=sedang_sinkron(meta), rentang=RENTANG)

    @app.route("/admin/sinkron/status")
    @wajib_admin
    def admin_status():
        meta = muat()[2]
        _, log = riwayat_sinkron(1)
        return jsonify(berjalan=sedang_sinkron(meta), status=meta.get("status"), log=log[0] if log else None)

    @app.route("/admin/laporan")
    @wajib_admin
    def admin_laporan():
        jumlah = jumlah_laporan()
        hal, n = halaman(jumlah, 15)
        return render_template("admin/laporan.html", laporan=daftar_laporan(15, (hal - 1) * 15), jumlah=jumlah, hal=hal, n=n, arg={})

    @app.route("/admin/riwayat")
    @wajib_admin
    def admin_riwayat():
        jumlah, _ = riwayat_sinkron(0)
        hal, n = halaman(jumlah, 15)
        _, log = riwayat_sinkron(15, (hal - 1) * 15)
        return render_template("admin/riwayat.html", log=log, jumlah=jumlah, hal=hal, n=n, arg={})

    @app.post("/sinkron")
    @wajib_admin
    def sinkron():
        if sedang_sinkron(muat()[2]):
            flash("Sinkronisasi masih berjalan. Tunggu sampai selesai.", "waspada")
            return redirect(url_for("admin_sinkron"))
        hari = request.form.get("hari", 30, type=int)
        hari = hari if hari in RENTANG else 30
        db = koneksi()
        set_meta(db, status="berjalan", mulai=datetime.now().isoformat())  # agar halaman langsung menunjukkan proses
        try:
            subprocess.Popen([sys.executable, str(Path(__file__).with_name("sync.py")), str(hari)])
            flash(f"Sinkronisasi {hari} hari terakhir dimulai.", "info")
        except OSError:
            set_meta(db, status="Gagal menjalankan proses sinkronisasi")
            flash("Sinkronisasi gagal dijalankan. Silakan coba kembali.", "bahaya")
        db.close()
        return redirect(url_for("admin_sinkron"))
