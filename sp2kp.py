"""Ambil harga bahan pokok dari SP2KP Kemendag.  Jalankan: pip install requests; python sp2kp.py"""
from datetime import date, timedelta

import requests

BASE = "https://api-sp2kp.kemendag.go.id"
KODE_PROVINSI = "51"    # Bali
KODE_KAB_KOTA = "5104"  # Kabupaten Gianyar


def ambil_varian():
    r = requests.get(f"{BASE}/master/api/variant", timeout=30, params={
        "take": 9999, "tipe_komoditas_id": 1, "is_public": "true",
    })
    r.raise_for_status()
    return r.json()["data"]


def ambil_harga(variant_id, mulai, selesai):
    form = {
        "start_date": mulai, "end_date": selesai, "level": "3",
        "variant_id": variant_id, "kode_provinsi": KODE_PROVINSI,
        "kode_kab_kota": KODE_KAB_KOTA, "skip_sat_sun": "true",
        "tipe_komoditas": "1",
    }
    # (None, nilai) membuat requests mengirim multipart/form-data
    r = requests.post(f"{BASE}/report/api/average-price/export-variant-daily-json",
                      files={k: (None, str(v)) for k, v in form.items()}, timeout=60)
    r.raise_for_status()
    hasil = r.json()
    if hasil.get("status") != "success":
        raise RuntimeError(hasil.get("message", "Permintaan SP2KP gagal"))
    return [h for wilayah in (hasil.get("data") or [])
            for h in wilayah.get("daftarHarga", [])]


if __name__ == "__main__":
    selesai = date.today()
    mulai = selesai - timedelta(days=30)

    for v in ambil_varian():
        print(f"\n{v['nama']}")
        data = ambil_harga(v["id"], mulai.isoformat(), selesai.isoformat())
        if not data:
            print("  tidak ada data")
        for h in data:
            print(f"  {h.get('date')} : {h.get('harga')}")

