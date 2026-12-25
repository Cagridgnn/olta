"""Çalıştırma:  python3 -m unittest -v"""

import unittest

from takip import karar, liste_adi

ACIK = {"Status": 0, "Answer": [{"type": 1, "data": "104.21.1.1"}]}


class TakipTesti(unittest.TestCase):
    def test_kapanma_karari(self):
        self.assertEqual(karar({"Status": 3}, b""), "alan adı artık yok (NXDOMAIN)")
        # garantibbva.app, 23 Aralık 2026: alan adı duruyor ama IP kaydı silinmiş
        self.assertEqual(karar({"Status": 0, "Authority": [{"type": 6}]}, b""), "alan adının IP kaydı silinmiş")
        self.assertEqual(karar({"Status": 0, "Answer": [{"type": 5}]}, b""), "alan adının IP kaydı silinmiş")
        self.assertEqual(karar(ACIK, b"<title>Suspected Phishing | Cloudflare</title>"),
                         "Cloudflare oltalama uyarısı koymuş")
        self.assertIsNone(karar(ACIK, b"<title>Garanti BBVA</title>"))
        self.assertIsNone(karar(ACIK, b""))  # bağlanamadık: kapandı demeyiz

    def test_liste_adi(self):
        self.assertEqual(liste_adi({"url": "Get-Sahibinden.online"}), "get-sahibinden.online")
        self.assertEqual(liste_adi({"url": "https://x.pages.dev/giris?a=1"}), "x.pages.dev")
        self.assertIsNone(liste_adi({"url": "82.29.53.133"}))


class RaporTesti(unittest.TestCase):
    def test_rdap_ozeti(self):
        from rapor import ozet
        veri = {  # rdap.org'un garantibbva.app için döndürdüğünün kısaltılmışı
            "events": [{"eventAction": "registration", "eventDate": "2026-12-19T10:00:00Z"}],
            "entities": [{
                "roles": ["registrar"],
                "vcardArray": ["vcard", [["fn", {}, "text", "CloudFlare, Inc."]]],
                "entities": [{"roles": ["abuse"],
                              "vcardArray": ["vcard", [["email", {}, "text", "registrar-abuse@cloudflare.com"]]]}],
            }],
        }
        self.assertEqual(ozet(veri), ("CloudFlare, Inc.", "registrar-abuse@cloudflare.com", "2026-12-19"))
        self.assertEqual(ozet({}), (None, None, None))


if __name__ == "__main__":
    unittest.main()


class ListedeTesti(unittest.TestCase):
    def test_alt_alan_adi_ana_adla_bulunur(self):
        # 25 Aralık: liste "update-your-data.com" yazdı, bizdeki satır servis-yurtici-kargo.update-your-data.com
        import json, os, tempfile
        from unittest import mock
        import kayit, takip
        klasor = tempfile.TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        with mock.patch.object(kayit, "DOSYA", os.path.join(klasor.name, "t.db")):
            db = kayit.baglan()
        kayit.ekle(db, "servis-x.update-your-data.com", 60, "Yurtiçi Kargo", "marka adı geçiyor")
        db.execute("UPDATE supheliler SET sinif = 'oltalama'")
        cevap = json.dumps({"models": [{"url": "update-your-data.com", "date": "2026-12-25 11:31:00"}]})
        with mock.patch.object(takip, "getir", return_value=cevap), mock.patch.object(takip.time, "sleep"):
            takip.oltalama_listede(db)
        self.assertEqual(db.execute("SELECT liste_zamani FROM supheliler").fetchone()[0], "2026-12-25T11:31:00")
