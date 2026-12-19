"""Çalıştırma:  python3 -m unittest -v"""

import unittest

from siniflandir import siniflandir

SAHTE_BANKA = """<html><head><title>Ziraat Bankası İnternet Şubesi</title></head><body>
<h1>Ziraat Bankası</h1><form action="gonder.php">
<input name="tckn" placeholder="T.C. Kimlik No"><input type="password" name="sifre">
</form></body></html>"""

SAHTE_KARGO = """<html><body><h2>PTT Kargo teslimat ücreti</h2>
<form><input name="kart" placeholder="Kart Numarası"><input name="cvv" placeholder="CVV"></form>
</body></html>"""

PARK = """<html><body><h1>ornek-isbank.ph</h1><p>You'll be redirected to our sponsor.</p>
<footer>© 2026 ParkLogic.com</footer></body></html>"""

ENGEL = "<html><body><h1>FortiGuard Intrusion Prevention - Access Blocked</h1></body></html>"

BLOG = "<html><body><h1>Gezi notlarım</h1><p>" + "Bugün sahilde yürüdüm. " * 20 + "</p></body></html>"

HABER = """<html><body><p>Akbank yeni kampanyasını duyurdu. Ayrıntılar yakında burada
yayınlanacak, takipte kalın. Banka bu yıl şube sayısını artırmayı planlıyor.</p></body></html>"""

ALAKASIZ_GIRIS = """<html><body><h1>Forum girişi</h1><form><input name="kullanici">
<input type="password" name="parola"></form></body></html>"""


# Gerçek yanlış alarm (19 Aralık 2026): İspanyolca telsiz konsolu, PTT = push-to-talk.
TELSIZ = """<html><head><title>PTT Movilidad · Central</title></head><body><h1>PTT Movilidad</h1>
<p>Consola de la central</p><form><input name="usuario" placeholder="Código de usuario">
<input type="password" name="clave"></form></body></html>"""

# Marka adı yalnızca meta etiketinde ve logo resminde, görünen yazıda yok (Trendyol kopyası böyleydi).
GIZLI_MARKA = """<html><head><meta property="og:site_name" content="Trendyol"></head><body>
<img src="logo.svg" alt="trendyol"><h1>Kadın Kolye</h1><p>Sepette 1.581 TL</p></body></html>"""


class SiniflandirTesti(unittest.TestCase):
    def sinif(self, marka, html, son_url="https://ornek.com/", hata=None):
        return siniflandir(marka, son_url, html, hata)[0]

    def test_oltalama(self):
        self.assertEqual(self.sinif("Ziraat", SAHTE_BANKA), "oltalama")
        self.assertEqual(self.sinif("PTT", SAHTE_KARGO), "oltalama")

    def test_zararsiz_siniflar(self):
        self.assertEqual(self.sinif("İş Bankası", PARK), "park")
        self.assertEqual(self.sinif("İş Bankası", ENGEL), "engellendi")
        self.assertEqual(self.sinif("Akbank", BLOG), "zararsiz")
        self.assertEqual(self.sinif("Akbank", "<html><body></body></html>"), "bos")
        self.assertEqual(self.sinif("Akbank", "", hata="zaman aşımı"), "acilmadi")

    def test_ara_siniflar(self):
        self.assertEqual(self.sinif("Akbank", HABER), "marka_taklidi")
        self.assertEqual(self.sinif("Akbank", ALAKASIZ_GIRIS), "giris_formu")

    def test_turkce_olmayan_ptt_marka_sayilmaz(self):
        self.assertEqual(self.sinif("PTT", TELSIZ), "giris_formu")

    def test_meta_ve_resimdeki_marka(self):
        self.assertEqual(self.sinif("Trendyol", GIZLI_MARKA), "marka_taklidi")

    def test_gercek_siteye_yonlendirme(self):
        # Gerçek sitede giriş formu olması oltalama değildir.
        self.assertEqual(self.sinif("Ziraat", SAHTE_BANKA, "https://bireysel.ziraatbank.com.tr/"), "gercek_site")


if __name__ == "__main__":
    unittest.main()
