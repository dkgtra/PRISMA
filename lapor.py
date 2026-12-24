"""Laporan bug dari pengunjung: disimpan di database, dibaca di panel admin."""
import sqlite3, time
from contextlib import closing
from datetime import datetime
from flask import flash, redirect, render_template, request, url_for
from auth import cek_csrf
from services import koneksi

kirim = {}  # alamat IP -> waktu laporan terkirim

def buka():
    db = koneksi()
    db.execute("CREATE TABLE IF NOT EXISTS laporan(id INTEGER PRIMARY KEY,waktu TEXT,isi TEXT,kontak TEXT)")
    return db

def daftar_laporan(n=20, lewati=0):
    try:
        with closing(buka()) as db:
            return db.execute("SELECT waktu,isi,kontak FROM laporan ORDER BY id DESC LIMIT ? OFFSET ?", (n, lewati)).fetchall()
    except sqlite3.OperationalError:
        return []

def jumlah_laporan():
    try:
        with closing(buka()) as db:
            return db.execute("SELECT COUNT(*) FROM laporan").fetchone()[0]
    except sqlite3.OperationalError:
        return 0

def pasang_lapor(app):
    @app.route("/lapor", methods=["GET", "POST"])
    def lapor():
        isi = request.form.get("isi", "").strip()[:1000]
        kontak = request.form.get("kontak", "").strip()[:100]
        if request.method == "POST":
            cek_csrf()
            ip = request.remote_addr
            lama = [w for w in kirim.get(ip, []) if time.time() - w < 600]
            if len(isi) < 10:
                flash("Jelaskan masalahnya minimal 10 karakter.", "info")
            elif len(lama) >= 5:
                flash("Terlalu banyak laporan. Coba lagi dalam 10 menit.", "info")
            else:
                try:
                    with closing(buka()) as db, db:
                        db.execute("INSERT INTO laporan(waktu,isi,kontak) VALUES (?,?,?)",
                                   (datetime.now().isoformat(timespec="seconds"), isi, kontak))
                except sqlite3.OperationalError:
                    flash("Laporan belum bisa disimpan. Kirim lewat email bps5104@bps.go.id.", "info")
                else:
                    kirim[ip] = lama + [time.time()]
                    flash("Laporan terkirim. Terima kasih.", "sukses")
                    return redirect(url_for("lapor"))
        return render_template("lapor.html", isi=isi, kontak=kontak)
