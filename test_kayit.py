"""Çalıştırma:  python3 -m unittest -v"""

import os
import tempfile
import unittest
from datetime import datetime, timedelta

import kayit


class KuyrukTesti(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        kayit.DOSYA = os.path.join(self.klasor.name, "test.db")
        self.db = kayit.baglan()

    def tearDown(self):
        self.db.close()
        self.klasor.cleanup()

    def test_bos_sayfaya_bir_gun_sonra_bir_kez_daha_bakilir(self):
        kayit.ekle(self.db, "bos.com", 80, "Akbank", "x")
        kayit.ziyarete_basla(self.db, "bos.com")
        kayit.ziyaret_yaz(self.db, "bos.com", {"sinif": "bos"})
        self.eskit("bos.com", 2)
        self.assertIsNone(kayit.siradaki(self.db))  # bir gün geçmedi
        self.eskit("bos.com", 25)
        self.assertEqual(kayit.siradaki(self.db)["alan"], "bos.com")
        kayit.ziyarete_basla(self.db, "bos.com")
        kayit.ziyaret_yaz(self.db, "bos.com", {"sinif": "bos"})
        self.eskit("bos.com", 50)
        self.assertIsNone(kayit.siradaki(self.db))  # ikinci kez de boşsa bırakırız

    def test_saglik(self):
        simdi = datetime.now()
        self.assertEqual(kayit.saglik_sorunlari(self.db, simdi), [])
        kayit.nabiz_yaz(self.db, "ct:willow", 100)
        kayit.nabiz_yaz(self.db, "ct:sycamore", 3_000_000)
        kayit.nabiz_yaz(self.db, "takip")
        self.assertEqual([a for a, _ in kayit.saglik_sorunlari(self.db, simdi)], ["ct:sycamore:geride"])
        sonra = simdi + timedelta(minutes=30)
        self.assertEqual([a for a, _ in kayit.saglik_sorunlari(self.db, sonra)], ["ct:sycamore", "ct:willow"])
        # sırada site var ama 30 dakikadır ziyaret yok
        kayit.ekle(self.db, "eski.com", 60, "PTT", "x")
        kayit.ziyaret_yaz(self.db, "eski.com", {"sinif": "bos"})
        kayit.ekle(self.db, "bekleyen.com", 60, "PTT", "x")
        self.assertIn("ziyaretci", [a for a, _ in kayit.saglik_sorunlari(self.db, sonra)])

    def test_ct_konumu_saklanir(self):
        self.assertIsNone(kayit.konum_oku(self.db, "https://log"))
        kayit.konum_yaz(self.db, "https://log", 41)
        kayit.konum_yaz(self.db, "https://log", 42)
        self.assertEqual(kayit.konum_oku(self.db, "https://log"), 42)

    def eskit(self, alan, saat):
        zaman = (datetime.now() - timedelta(hours=saat)).isoformat(timespec="seconds")
        self.db.execute("UPDATE supheliler SET ziyaret_zamani = ? WHERE alan = ?", (zaman, alan))

    def test_yeni_once_sonra_tekrar(self):
        kayit.ekle(self.db, "acilmayan.com", 90, "Akbank", "x")
        kayit.ziyarete_basla(self.db, "acilmayan.com")
        kayit.ziyaret_yaz(self.db, "acilmayan.com", {"sinif": "acilmadi", "hata": "zaman aşımı"})
        self.assertIsNone(kayit.siradaki(self.db))  # henüz bir saat geçmedi

        self.eskit("acilmayan.com", 2)
        kayit.ekle(self.db, "yeni.com", 60, "PTT", "x")
        self.assertEqual(kayit.siradaki(self.db)["alan"], "yeni.com")  # yeni olan önce

        kayit.ziyaret_yaz(self.db, "yeni.com", {"sinif": "park"})
        self.assertEqual(kayit.siradaki(self.db)["alan"], "acilmayan.com")

    def test_deneme_siniri(self):
        kayit.ekle(self.db, "hep-kapali.com", 90, "Akbank", "x")
        for _ in range(kayit.EN_FAZLA_DENEME):
            kayit.ziyarete_basla(self.db, "hep-kapali.com")
            kayit.ziyaret_yaz(self.db, "hep-kapali.com", {"sinif": "acilmadi", "hata": "kapalı"})
        self.eskit("hep-kapali.com", 2)
        self.assertIsNone(kayit.siradaki(self.db))

    def test_takilan_ziyaret_kuyrugu_kilitlemez(self):
        # 21 Aralık 2026: tarayıcı bir sitede dondu, her yeniden başlatmada yine onu seçti.
        kayit.ekle(self.db, "zehirli.com", 90, "Ziraat", "x")
        kayit.ekle(self.db, "sonraki.com", 60, "PTT", "x")
        kayit.ziyarete_basla(self.db, "zehirli.com")  # ziyaret_yaz hiç gelmedi: takıldı
        self.assertEqual(kayit.siradaki(self.db)["alan"], "sonraki.com")
        self.eskit("zehirli.com", 2)
        kayit.ziyarete_basla(self.db, "sonraki.com")
        kayit.ziyaret_yaz(self.db, "sonraki.com", {"sinif": "park"})
        self.assertEqual(kayit.siradaki(self.db)["alan"], "zehirli.com")  # 1 saat sonra yeniden

    def test_zararsiz_tekrar_denenmez(self):
        kayit.ekle(self.db, "acik.com", 90, "Akbank", "x")
        kayit.ziyaret_yaz(self.db, "acik.com", {"sinif": "zararsiz"})
        self.eskit("acik.com", 5)
        self.assertIsNone(kayit.siradaki(self.db))


if __name__ == "__main__":
    unittest.main()
