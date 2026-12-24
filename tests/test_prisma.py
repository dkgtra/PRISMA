"""Uji fungsional PRISMA. Jalankan dari folder proyek:  python -m unittest discover tests
Memakai SALINAN database di folder sementara, dan API SP2KP digantikan tiruan, jadi harga.db asli tidak disentuh."""
import os, re, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
os.environ["PRISMA_ADMIN_PASSWORD"] = "sandi-uji-123"
import auth, services, sync                       # noqa: E402
from app import app                               # noqa: E402

SEMENTARA = Path(tempfile.mkdtemp())

def pakai_salinan():
    shutil.copy(AKAR / "harga.db", SEMENTARA / "harga.db")
    services.DB = SEMENTARA / "harga.db"
    services._cache.update(kunci=None, data=None)
    db = services.koneksi(); db.execute("DELETE FROM sinkron_log"); db.commit(); db.close()

class Dasar(unittest.TestCase):
    def setUp(self):
        pakai_salinan(); auth.gagal.clear()
        app.config["TESTING"] = True
        self.c = app.test_client()
        self.item, self.tanggal, _ = services.muat()

    def teks(self, url, kode=200):
        r = self.c.get(url)
        self.assertEqual(r.status_code, kode, url)
        return r.get_data(as_text=True)

    def csrf(self, url="/masuk"):
        return re.search(r'name="csrf" value="([0-9a-f]+)"', self.teks(url)).group(1)

    def masuk(self):
        return self.c.post("/masuk", data={"sandi": "sandi-uji-123", "csrf": self.csrf()})

class Publik(Dasar):
    def test_semua_halaman_terbuka(self):
        kid = self.item[0]["id"]
        for u in ("/", "/dashboard", "/data", "/histori", f"/histori?id={kid}", "/analisis", "/perubahan", f"/komoditas/{kid}", "/masuk"):
            self.teks(u)

    def test_tidak_memakai_aset_luar(self):
        for u in ("/", "/dashboard", "/masuk"):
            self.assertNotRegex(self.teks(u), r'(src|href)="https?://')

    def test_semua_aset_tersedia(self):
        for u in ("/", "/dashboard", "/data"):
            for aset in set(re.findall(r'(?:src|href)="(/static/[^"#]+)', self.teks(u))):
                r = self.c.get(aset.replace("&amp;", "&"))
                self.assertEqual(r.status_code, 200, aset); r.close()

    def test_cari_filter_urut_halaman(self):
        h = self.teks("/data?q=beras")
        self.assertIn("Beras Premium", h); self.assertNotIn("Bawang Merah</span>", h)
        self.assertIn("Filter tidak menghasilkan data", self.teks("/data?q=zzzz"))
        self.assertIn("Halaman 2 dari", self.teks("/data?hal=2"))
        self.assertIn("Halaman 1 dari", self.teks("/data?hal=abc"))
        siaga = self.teks("/data?status=Siaga")
        self.assertNotIn('lencana Aman', siaga)
        harga = [int(x.replace(".", "")) for x in re.findall(r'data-l="Harga terbaru">Rp([\d.]+)', self.teks("/data?urut=mahal"))]
        self.assertEqual(harga, sorted(harga, reverse=True))

    def test_klasifikasi_peringatan(self):
        for p, s in ((0, "Aman"), (0.99, "Aman"), (-0.99, "Aman"), (1, "Waspada"), (-2.99, "Waspada"), (3, "Siaga"), (-16, "Siaga"), (None, "Belum")):
            self.assertEqual(services.status(p), s, p)

    def test_pembanding_adalah_pengamatan_sebelumnya(self):
        for k in self.item:
            for i in (0, 1, len(k["urut"]) // 2, len(k["urut"]) - 1):
                t = k["urut"][i]
                lama = max((x for x in k["harga"] if x < t), default=None)
                self.assertEqual(services.banding(k, t)["sebelum"], k["harga"].get(lama))

    def test_jumlah_status_dashboard_sama_dengan_data(self):
        t = self.tanggal[-1]
        baris = [services.banding(k, t) for k in self.item if t in k["harga"]]
        h = self.teks("/dashboard")
        for s in ("Aman", "Waspada", "Siaga"):
            n = sum(b["status"] == s for b in baris)
            self.assertRegex(h, rf'<span>{s}</span><strong class="\w+" data-hitung="{n}">')

    def test_ekspor(self):
        for jenis, awalan in (("csv", b"\xef\xbb\xbfNo"), ("xlsx", b"PK")):
            r = self.c.get(f"/export/{jenis}?q=beras")
            self.assertEqual(r.status_code, 200); self.assertTrue(r.data.startswith(awalan))

    def test_galat_ramah(self):
        self.assertIn("Halaman tidak ditemukan", self.teks("/tidak-ada", 404))
        self.assertIn("Halaman tidak ditemukan", self.teks("/komoditas/999999", 404))
        for u in ("/analisis?akhir=salah", "/analisis?akhir=0001-01-01", "/histori?awal=salah", "/histori?akhir=0001-01-05&id=1"):
            self.teks(u, 400)

    def test_kompresi(self):
        r = self.c.get("/dashboard", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(r.headers.get("Content-Encoding"), "gzip")

class Admin(Dasar):
    URL = ("/admin", "/admin/komoditas", "/admin/harga", "/admin/sinkron", "/admin/sinkron/status", "/admin/riwayat")

    def test_tertutup_tanpa_login(self):
        for u in self.URL:
            r = self.c.get(u)
            self.assertEqual(r.status_code, 302, u); self.assertIn("/masuk", r.location)
        self.assertEqual(self.c.post("/sinkron").status_code, 302)

    def test_masuk_keluar(self):
        token = self.csrf()
        self.assertIn("Kata sandi salah", self.c.post("/masuk", data={"sandi": "x", "csrf": token}).get_data(as_text=True))
        self.assertEqual(self.c.post("/masuk", data={"sandi": "sandi-uji-123", "csrf": "palsu"}).status_code, 400)
        r = self.masuk(); self.assertTrue(r.location.endswith("/admin"))
        for u in self.URL:
            self.teks(u)
        self.assertEqual(self.c.post("/keluar").status_code, 400)          # tanpa CSRF ditolak
        self.c.post("/keluar", data={"csrf": self.csrf("/admin/sinkron")})
        self.assertEqual(self.c.get("/admin").status_code, 302)

    def test_batas_percobaan(self):
        token = self.csrf()
        for _ in range(5):
            self.c.post("/masuk", data={"sandi": "x", "csrf": token})
        self.assertIn("Terlalu banyak percobaan", self.c.post("/masuk", data={"sandi": "sandi-uji-123", "csrf": token}).get_data(as_text=True))

    def test_data_komoditas_dan_harga(self):
        self.masuk()
        self.assertIn(f"{len(self.item)} komoditas", self.teks("/admin/komoditas"))
        self.assertIn("Filter tidak menghasilkan data", self.teks("/admin/komoditas?q=zzzz"))
        self.assertIn("Halaman 2 dari", self.teks("/admin/komoditas?hal=2"))
        jumlah = sum(len(k["harga"]) for k in self.item)
        self.assertIn(f"{services.angka(jumlah)} baris", self.teks("/admin/harga"))
        k = self.item[0]
        self.assertIn(f"{services.angka(len(k['harga']))} baris", self.teks(f"/admin/harga?id={k['id']}"))
        self.assertIn("Tidak ada data pada filter ini", self.teks("/admin/harga?awal=2000-01-01&akhir=2000-01-02"))
        self.teks("/admin/harga?q=%27%3B+DROP+TABLE+harga%3B--")
        self.assertEqual(services.cari_harga()[0], jumlah)

    def test_tombol_sinkron_memanggil_sync(self):
        self.masuk()
        token = self.csrf("/admin/sinkron")
        with mock.patch("admin.subprocess.Popen") as jalan:
            self.c.post("/sinkron", data={"csrf": token, "hari": "90"})
            self.assertEqual(jalan.call_args[0][0][-1], "90")
            h = self.teks("/admin/sinkron")
            self.assertIn("Sinkronisasi sedang berjalan", h)
            self.assertTrue(self.c.get("/admin/sinkron/status").get_json()["berjalan"])
            self.c.post("/sinkron", data={"csrf": token})
            self.assertEqual(jalan.call_count, 1, "tidak boleh menjalankan dua proses")

    def test_rentang_tidak_dikenal_jadi_30(self):
        self.masuk(); token = self.csrf("/admin/sinkron")
        with mock.patch("admin.subprocess.Popen") as jalan:
            self.c.post("/sinkron", data={"csrf": token, "hari": "999999"})
            self.assertEqual(jalan.call_args[0][0][-1], "30")

@mock.patch("sync.time.sleep", lambda s: None)
class Sinkronisasi(Dasar):
    VARIAN = [{"id": 9001, "nama": "Komoditas Uji", "satuan": {"display": "kg"}}, {"id": 9002, "nama": "Komoditas Gagal", "satuan": None}]

    def jalankan(self, varian, harga):
        with mock.patch("sync.ambil_varian", **varian), mock.patch("sync.ambil_harga", **harga):
            sync.main(30)
        return services.muat()[2], services.riwayat_sinkron()[1][0]

    def test_berhasil_tercatat(self):
        meta, log = self.jalankan({"return_value": self.VARIAN[:1]}, {"return_value": [{"date": "2030-01-02", "harga": 1000}]})
        self.assertEqual((meta["status"], log["status"], log["baris"], log["gagal"]), ("Berhasil", "Berhasil", 1, 0))
        self.assertIsNotNone(log["durasi"])

    def test_sebagian_gagal(self):
        meta, log = self.jalankan({"return_value": self.VARIAN},
                                  {"side_effect": [[{"date": "2030-01-02", "harga": 1000}], TimeoutError("x")]})
        self.assertTrue(meta["status"].startswith("Sebagian"))
        self.assertIn("Komoditas Gagal", log["pesan"])

    def test_api_mati(self):
        sebelum = services.cari_harga()[0]
        meta, log = self.jalankan({"side_effect": ConnectionError("x")}, {})
        self.assertEqual(log["status"], "Gagal terhubung ke API SP2KP")
        self.assertEqual(services.cari_harga()[0], sebelum)
        self.masuk()
        self.assertIn("Koneksi ke sumber data belum tersedia.", self.teks("/admin/sinkron"))
        self.assertIn("Gagal terhubung", self.teks("/admin/riwayat"))

if __name__ == "__main__":
    unittest.main()
