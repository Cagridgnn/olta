"""Çalıştırma:  python3 -m unittest -v"""

import unittest

from benzerlik import ESIK, mesafe, puanla

YAKALANMALI = [
    "edevlet-giris.com",          # marka + yem kelimesi
    "e-devlet.basvuru-onay.xyz",  # tireyle bölünmüş marka
    "turkiye.gov.tr.sorgu.info",  # gerçek adresi başa koyma hilesi
    "akb4nk.net",                 # rakamla harf değiştirme
    "1sbank-giris.com",           # 1 rakamı i yerine
    "z1raat.net",
    "xn--akbnk-6ve.com",          # Kiril а ile yazılmış akbаnk
    "trendyoll.shop",             # yanlış yazım
    "pttkargotakip.com",          # bitişik yem kelimesi
    "ptt-web.com",                # kısa marka tek başına
    "oauth.trenyol.com",          # canlı akıştan: eksik harf
    "trendyolinc.com",            # Başkanlık listesinden: marka adıyla başlayan kelime
    "paparaborsa.com",
    "sahibindenget.ilanislemleri.com",  # marka + yeni yem kelimesi (get)
    "garantibbva-kredi.cloud",
]

YAKALANMAMALI = [
    "turkiye.gov.tr",             # gerçek site
    "giris.turkiye.gov.tr",       # gerçek sitenin alt alanı
    "altisbank.com",              # isbank başka kelimenin içinde
    "paparazzi-pro.ru",
    "chatgpt-team.site",          # ptt tesadüfen geçiyor
    "example.com",
    "vda-turkiye.com",            # canlı akıştan çıkan yanlış alarmlar
    "azadkargo.az",
    "ibank.server24x24.com",      # ibank yaygın bir kelime, isbank yazım hatası değil
    "trendy-terra-trends.chatgpt.site",
    "axisbank.co.in",             # isbank ile biter ama başlamaz
    "garantibank.eu",             # Garanti BBVA International'ın gerçek sitesi
]


class BenzerlikTesti(unittest.TestCase):
    def test_mesafe(self):
        self.assertEqual(mesafe("akbank", "akbank"), 0)
        self.assertEqual(mesafe("trendyoll", "trendyol"), 1)
        self.assertEqual(mesafe("kitten", "sitting"), 3)

    def test_yakalanmali(self):
        for alan in YAKALANMALI:
            sonuc = puanla(alan)
            self.assertTrue(sonuc and sonuc[0] >= ESIK, f"{alan} -> {sonuc}")

    def test_yakalanmamali(self):
        for alan in YAKALANMAMALI:
            sonuc = puanla(alan)
            self.assertFalse(sonuc and sonuc[0] >= ESIK, f"{alan} -> {sonuc}")


if __name__ == "__main__":
    unittest.main()
