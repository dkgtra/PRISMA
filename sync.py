"""Sinkronisasi SP2KP -> harga.db. Jalankan: python sync.py [jumlah_hari]"""
import sys, time
from datetime import date, datetime, timedelta
from services import koneksi, set_meta
from sp2kp import ambil_harga, ambil_varian

def main(hari=30):
    akhir, gagal, masuk, jumlah = date.today(), 0, 0, 0
    db = koneksi()
    mulai = datetime.now().isoformat()
    set_meta(db, status="berjalan", mulai=mulai)
    nomor = db.execute("INSERT INTO sinkron_log(mulai,status,hari) VALUES (?,?,?)", (mulai, "berjalan", hari)).lastrowid
    db.commit()
    catatan = []
    try:
        for v in ambil_varian():
            jumlah += 1
            satuan = (v.get("satuan") or {}).get("display")
            db.execute("INSERT OR REPLACE INTO varian VALUES (?,?)", (v["id"], satuan))
            try:
                data = ambil_harga(v["id"], str(akhir - timedelta(days=hari)), str(akhir))
                baris = [(v["id"], v["nama"], h["date"], float(h["harga"]))
                         for h in data if float(h.get("harga") or 0) > 0]
                db.executemany("INSERT OR REPLACE INTO harga VALUES (?,?,?,?)", baris)
                masuk += len(baris)
            except Exception as e:
                gagal += 1
                catatan.append(f"{v['nama']}: {type(e).__name__}")
                print(v["nama"], "gagal:", e)
            db.commit()
            time.sleep(0.5)
        if not masuk:
            hasil = "Gagal: tidak ada data diterima"
            set_meta(db, status=hasil)
        else:
            hasil = f"Sebagian gagal ({gagal} komoditas)" if gagal else "Berhasil"
            set_meta(db, status=hasil, terakhir=datetime.now().isoformat())
    except Exception as e:
        print(e)
        hasil = "Gagal terhubung ke API SP2KP"
        catatan.append(type(e).__name__)
        set_meta(db, status=hasil)
    db.execute("UPDATE sinkron_log SET selesai=?,status=?,varian=?,baris=?,gagal=?,pesan=? WHERE id=?",
               (datetime.now().isoformat(), hasil, jumlah, masuk, gagal, "; ".join(catatan)[:500], nomor))
    db.commit()
    db.close()

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
