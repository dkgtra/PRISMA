"""Unduh foto komoditas dari Wikipedia satu kali ke static/img/komoditas/.
Ingin memakai foto sendiri? Simpan sebagai mis. cabai-rawit-merah.jpg di folder itu."""
import json, re, time
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from urllib.request import Request, urlopen

FOLDER = Path(__file__).parent / "static" / "img" / "komoditas"
# kata pada nama komoditas -> judul artikel; urutan penting, yang khusus lebih dulu
ARTIKEL = (("telur", "Egg as food"), ("ayam", "Chicken as food"), ("sapi", "Beef"), ("bandeng", "Milkfish"),
    ("tepung", "Flour"), ("ikan teri", "Anchovy"), ("tongkol", "Kawakawa"), ("udang", "Shrimp and prawn as food"),
    ("beras", "White rice"), ("rawit", "Bird's eye chili"), ("keriting", "Cayenne pepper"), ("cabai", "Chili pepper"),
    ("bombai", "Onion"), ("bawang putih", "Garlic"), ("bawang", "Shallot"), ("minyak", "Cooking oil"),
    ("gula", "White sugar"), ("garam", "Salt"), ("kental", "Condensed milk"), ("susu", "Powdered milk"),
    ("kacang panjang", "Yardlong bean"), ("kacang hijau", "Mung bean"), ("kacang tanah", "Peanut"),
    ("kedelai", "Soybean"), ("kangkung", "Ipomoea aquatica"), ("sawi", "Brassica juncea"), ("ketimun", "Cucumber"),
    ("kentang", "Potato"), ("ketela", "Cassava"), ("jeruk", "Orange (fruit)"), ("pisang", "Banana"),
    ("tomat", "Tomato"), ("mie", "Instant noodle"), ("tahu", "Tofu"), ("tempe", "Tempeh"))
UA = {"User-Agent": "PRISMA-Gianyar/2.0 (pemantauan harga bahan pokok)"}

def slug(teks):
    return re.sub(r"[^a-z0-9]+", "-", teks.lower()).strip("-")

def artikel(nama):
    return next((judul for kata, judul in ARTIKEL if kata in nama.lower()), "")

def cari(nama):
    return next((f for f in (FOLDER / f"{nama}.{e}" for e in ("webp", "jpg", "png")) if nama and f.exists()), None)

def _ambil(url):
    with urlopen(Request(url, headers=UA), timeout=20) as r:
        return r.read()

def unduh():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for judul in dict.fromkeys(j for _, j in ARTIKEL):
        if cari(slug(judul)):
            continue
        try:
            halaman = quote(judul.replace(" ", "_"), safe="")
            url = json.loads(_ambil("https://en.wikipedia.org/api/rest_v1/page/summary/" + halaman))["thumbnail"]["source"]
            akhiran = Path(urlparse(url).path).suffix.lower().replace("jpeg", "jpg")
            if akhiran not in (".jpg", ".png", ".webp"):
                continue
            sementara = FOLDER / (slug(judul) + ".tmp")
            sementara.write_bytes(_ambil(url))
            sementara.replace(FOLDER / (slug(judul) + akhiran))
            with open(FOLDER / "SUMBER.txt", "a", encoding="utf-8") as s:
                s.write(f"{slug(judul)}{akhiran} | https://en.wikipedia.org/wiki/{halaman} | {unquote(url)}\n")
            print("Foto diunduh:", judul)
        except Exception as e:
            print("Foto gagal:", judul, e)
        time.sleep(0.5)

if __name__ == "__main__":
    unduh()
