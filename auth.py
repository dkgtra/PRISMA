"""Login admin. Kata sandi dibuat sekali; yang disimpan hanya hash-nya (berkas .sandi_admin)."""
import hmac, os, secrets, sys, time
from datetime import timedelta
from functools import wraps
from getpass import getpass
from pathlib import Path
from flask import abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from services import banding, muat

gagal = {}  # alamat IP -> waktu percobaan yang salah

BERKAS_SANDI = Path(__file__).with_name(".sandi_admin")

def hash_tersimpan():
    try:
        return BERKAS_SANDI.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""

def siapkan_sandi(ganti=False):
    """Dipanggil saat aplikasi dijalankan: minta kata sandi hanya jika belum ada."""
    if not ganti and (os.environ.get("PRISMA_ADMIN_PASSWORD") or hash_tersimpan()):
        return
    if not sys.stdin or not sys.stdin.isatty():
        return
    print("Buat kata sandi admin (minimal 8 karakter, ketikan tidak terlihat). Enter kosong untuk lewati.")
    while True:
        sandi = getpass("Kata sandi: ")
        if not sandi:
            return
        if len(sandi) < 8:
            print("Terlalu pendek.")
        elif sandi != getpass("Ulangi    : "):
            print("Tidak sama, coba lagi.")
        else:
            BERKAS_SANDI.write_text(generate_password_hash(sandi), encoding="utf-8")
            print("Kata sandi tersimpan.")
            return

def token():
    return session.setdefault("csrf", secrets.token_hex(16))

def cek_csrf():
    if not hmac.compare_digest(request.form.get("csrf", "").encode(), session.get("csrf", "-").encode()):
        abort(400, "Sesi formulir sudah berakhir. Muat ulang halaman lalu coba lagi.")

def wajib_admin(f):
    @wraps(f)
    def bungkus(*a, **k):
        if not session.get("admin"):
            flash("Silakan masuk untuk membuka area admin.", "info")
            return redirect(url_for("masuk"))
        if request.method == "POST":
            cek_csrf()
        return f(*a, **k)
    return bungkus

def ringkasan_publik():
    """Angka nyata untuk panel visual di halaman login."""
    item, tanggal, _ = muat()
    if not tanggal:
        return None
    t = tanggal[-1]
    baris = [banding(k, t) for k in item if t in k["harga"]]
    return dict(t=t, total=len(baris), hitung={s: sum(b["status"] == s for b in baris) for s in ("Aman", "Waspada", "Siaga")})

def pasang(app):
    app.secret_key = os.environ.get("PRISMA_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=1))
    app.context_processor(lambda: dict(admin=session.get("admin"), csrf=token))

    @app.route("/masuk", methods=["GET", "POST"])
    def masuk():
        if session.get("admin"):
            return redirect(url_for("admin_dashboard"))
        sandi = os.environ.get("PRISMA_ADMIN_PASSWORD", "")
        simpanan = hash_tersimpan()
        aktif = bool(sandi or simpanan)
        galat = None if aktif else "Login belum aktif. Jalankan ulang python app.py lalu buat kata sandi di terminal."
        if request.method == "POST" and aktif:
            cek_csrf()
            ip = request.remote_addr
            coba = [w for w in gagal.get(ip, []) if time.time() - w < 300]
            if len(coba) >= 5:
                galat = "Terlalu banyak percobaan. Tunggu 5 menit."
            elif (hmac.compare_digest(request.form.get("sandi", "").encode(), sandi.encode()) if sandi
                  else check_password_hash(simpanan, request.form.get("sandi", ""))):
                gagal.pop(ip, None)
                session.clear()
                session.permanent = True
                session["admin"] = True
                flash("Berhasil masuk.", "sukses")
                return redirect(url_for("admin_dashboard"))
            else:
                gagal[ip] = coba + [time.time()]
                galat = "Kata sandi salah."
        return render_template("masuk.html", galat=galat, aktif=aktif, ringkas=ringkasan_publik())

    @app.post("/keluar")
    @wajib_admin
    def keluar():
        session.clear()
        flash("Anda sudah keluar.", "sukses")
        return redirect(url_for("masuk"))
