"""Akses database dan seluruh perhitungan harga."""
import sqlite3
from bisect import bisect_left
from datetime import date, datetime, timedelta
from pathlib import Path

DB = Path(__file__).with_name("harga.db")
BULAN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()
_cache = {"kunci": None, "data": None}

def koneksi():
    db = sqlite3.connect(DB, timeout=30)
    db.executescript("""CREATE TABLE IF NOT EXISTS harga(variant_id INTEGER,nama TEXT,tanggal TEXT,harga REAL,PRIMARY KEY(variant_id,tanggal));
      CREATE TABLE IF NOT EXISTS varian(id INTEGER PRIMARY KEY,satuan TEXT);
      CREATE TABLE IF NOT EXISTS meta(kunci TEXT PRIMARY KEY,nilai TEXT);
      CREATE TABLE IF NOT EXISTS sinkron_log(id INTEGER PRIMARY KEY,mulai TEXT,selesai TEXT,status TEXT,
        hari INTEGER,varian INTEGER,baris INTEGER,gagal INTEGER,pesan TEXT);""")
    return db

def set_meta(db, **kv):
    db.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)", kv.items())
    db.commit()

def muat():
    """Kembalikan (komoditas, tanggal, meta). Disimpan di memori sampai file database berubah.
    Hasilnya dipakai bersama antar permintaan, jadi jangan diubah di tempat."""
    db = koneksi()
    try:
        s = DB.stat()
        kunci = (str(DB), s.st_mtime_ns, s.st_size)
        if _cache["kunci"] != kunci:
            satuan = dict(db.execute("SELECT id,satuan FROM varian"))
            meta = dict(db.execute("SELECT * FROM meta"))
            item, tanggal = {}, set()
            for i, n, t, h in db.execute("SELECT * FROM harga WHERE harga>0 ORDER BY nama,tanggal"):
                item.setdefault(i, {"id": i, "nama": n, "satuan": satuan.get(i) or "–", "harga": {}})["harga"][t] = h
                tanggal.add(t)
            for k in item.values():
                k["urut"] = sorted(k["harga"])
            _cache.update(kunci=kunci, data=(list(item.values()), sorted(tanggal), meta))
        return _cache["data"]
    finally:
        db.close()

def sedang_sinkron(meta):
    """Status 'berjalan' yang lebih tua dari 30 menit dianggap terputus."""
    batas = (datetime.now() - timedelta(minutes=30)).isoformat()
    return meta.get("status") == "berjalan" and meta.get("mulai", "") >= batas

def riwayat_sinkron(batas=20, lewati=0):
    db = koneksi()
    db.row_factory = sqlite3.Row
    try:
        jumlah = db.execute("SELECT COUNT(*) FROM sinkron_log").fetchone()[0]
        baris = [dict(r) for r in db.execute("SELECT * FROM sinkron_log ORDER BY id DESC LIMIT ? OFFSET ?", (batas, lewati))]
    finally:
        db.close()
    for r in baris:
        r["durasi"] = None
        if r["selesai"]:
            r["durasi"] = (datetime.fromisoformat(r["selesai"]) - datetime.fromisoformat(r["mulai"])).total_seconds()
    return jumlah, baris

def cari_harga(kid=None, awal="", akhir="", q="", batas=25, lewati=0):
    """Baris harga mentah untuk panel admin, difilter dan dipotong langsung di SQL."""
    syarat, nilai = ["harga>0"], []
    for teks, v in (("variant_id=?", kid), ("tanggal>=?", awal), ("tanggal<=?", akhir), ("nama LIKE ?", q and f"%{q}%")):
        if v:
            syarat.append(teks)
            nilai.append(v)
    di = " AND ".join(syarat)
    db = koneksi()
    try:
        jumlah = db.execute(f"SELECT COUNT(*) FROM harga WHERE {di}", nilai).fetchone()[0]
        baris = db.execute(f"""SELECT h.variant_id,h.nama,h.tanggal,h.harga,v.satuan FROM harga h LEFT JOIN varian v ON v.id=h.variant_id
            WHERE {di} ORDER BY h.tanggal DESC,h.nama LIMIT ? OFFSET ?""", nilai + [batas, lewati]).fetchall()
    finally:
        db.close()
    return jumlah, [dict(id=i, nama=n, tanggal=t, harga=h, satuan=s or "–") for i, n, t, h, s in baris]

def status(persen):
    if persen is None: return "Belum"
    p = abs(persen)
    return "Siaga" if p >= 3 else "Waspada" if p >= 1 else "Aman"

def banding(k, t):
    """Bandingkan harga tanggal t dengan pengamatan sebelumnya milik komoditas itu."""
    harga = k["harga"].get(t)
    i = bisect_left(k["urut"], t) if t else 0
    sebelum = k["harga"][k["urut"][i - 1]] if i else None
    delta = persen = None
    if harga is not None and sebelum:
        delta = harga - sebelum
        persen = delta / sebelum * 100
    return dict(id=k["id"], nama=k["nama"], satuan=k["satuan"], harga=harga,
                sebelum=sebelum, delta=delta, persen=persen, status=status(persen))

def tgl(t, pendek=False):
    if not t: return "–"
    d = date.fromisoformat(t[:10])
    b = BULAN[d.month - 1]
    return f"{d.day} {b[:3] if pendek else b} {d.year}"

def rupiah(x, tanda=False):
    if x is None: return "–"
    awal = "-" if x < 0 else "+" if tanda and x > 0 else ""
    return f"{awal}Rp{abs(x):,.0f}".replace(",", ".")

def persen(x):
    if x is None: return "–"
    return (f"{x:+.2f}%" if x else "0%").replace(".", ",")

def angka(x):
    return f"{x:,}".replace(",", ".")
