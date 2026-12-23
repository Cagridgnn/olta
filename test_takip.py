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


if __name__ == "__main__":
    unittest.main()
