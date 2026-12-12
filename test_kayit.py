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

    def eskit(self, alan, saat):
        zaman = (datetime.now() - timedelta(hours=saat)).isoformat(timespec="seconds")
        self.db.execute("UPDATE supheliler SET ziyaret_zamani = ? WHERE alan = ?", (zaman, alan))

    def test_yeni_once_sonra_tekrar(self):
        kayit.ekle(self.db, "acilmayan.com", 90, "Akbank", "x")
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
            kayit.ziyaret_yaz(self.db, "hep-kapali.com", {"sinif": "acilmadi", "hata": "kapalı"})
        self.eskit("hep-kapali.com", 2)
        self.assertIsNone(kayit.siradaki(self.db))

    def test_zararsiz_tekrar_denenmez(self):
        kayit.ekle(self.db, "acik.com", 90, "Akbank", "x")
        kayit.ziyaret_yaz(self.db, "acik.com", {"sinif": "zararsiz"})
        self.eskit("acik.com", 5)
        self.assertIsNone(kayit.siradaki(self.db))


if __name__ == "__main__":
    unittest.main()
