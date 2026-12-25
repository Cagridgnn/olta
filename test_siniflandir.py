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

# 22 Aralık 2026 yanlış alarmları: markayla iş yapan meşru paneller ve bir blog.
SATICI_PANELI = """<html><head><title>Login - Trendyol Manager</title></head><body>
<h1>Trendyol Manager</h1><p>evomar.ro - Gestionare comenzi</p>
<form><input name="email"><input type="password" name="parola"></form></body></html>"""

MAGAZA_PANELI = """<html><head><title>İlan takibi · Egeupp</title></head><body><h1>Egeupp'a giriş yap</h1>
<form><input name="kullanici"><input type="password"></form>
<p>Sahibinden parolanı burada kullanma.</p></body></html>"""

REHBER_BLOGU = """<html><head><title>edevlet.net - Rehber</title></head><body><h1>e-Devlet Rehberi</h1>
<form><input name="s" placeholder="Ara"></form><p>TC Kimlik sorgulama nasıl yapılır?</p></body></html>"""

CEVIRI_SOHBETI = """<html><head><title>PTT Chat</title></head><body><h1>PTT Chat</h1>
<p>Gerçek zamanlı çeviri</p><form><input type="password" name="password"></form></body></html>"""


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

    def test_markayla_is_yapan_paneller_oltalama_degil(self):
        self.assertEqual(self.sinif("Trendyol", SATICI_PANELI, "https://trendyol.evomar.ro/login"), "giris_formu")
        self.assertEqual(self.sinif("Sahibinden", MAGAZA_PANELI, "https://sahibinden.egehanteknoloji.com/"), "giris_formu")
        self.assertEqual(self.sinif("PTT", CEVIRI_SOHBETI, "https://chat.ptt.live/"), "giris_formu")

    def test_yurt_disindaki_adas_marka(self):
        # 24 Aralık 2026: Almanca "N11 Employee Experience" girişi oltalama sayılmıştı
        alman = """<html><head><title>Anmelden bei N11 Employee Experience</title></head><body>
<h1>Anmelden bei N11 Employee Experience</h1><form><input name="email"><input type="password"></form></body></html>"""
        self.assertEqual(self.sinif("n11", alman, "https://n11-hr.zendesk.com/"), "giris_formu")
        turk = alman.replace("Anmelden bei", "Giriş yapın:").replace("Employee Experience", "Hesabınız")
        self.assertEqual(self.sinif("n11", turk, "https://n11-giris.com/"), "oltalama")
        # 25 Aralık: aynı Zendesk girişi Türkçe açıldı; parola Zendesk'e gidiyor
        self.assertEqual(self.sinif("n11", turk, "https://n11-hr17.zendesk.com/auth/v3/signin"), "giris_formu")

    def test_cloudflare_sayfasi_acilmadi_sayilir(self):
        # 25 Aralık: Cloudflare 521 ve bot doğrulama sayfası "marka taklidi" sayılmıştı
        hata = "<html><head><title>dolap-siparis.sbs | 521: Web server is down</title></head><body>Dolap</body></html>"
        self.assertEqual(self.sinif("Dolap", hata, "https://dolap-siparis.sbs/"), "acilmadi")
        dogrulama = '<title>Bir dakika lütfen...</title><script src="/cdn-cgi/challenge-platform/h/g/orchestrate/chl_page/v1"></script>sahibinden'
        self.assertEqual(self.sinif("Sahibinden", dogrulama, "https://sahibinden-get.sbs/"), "acilmadi")

    def test_arama_kutusu_form_sayilmaz(self):
        self.assertEqual(self.sinif("e-Devlet", REHBER_BLOGU, "https://edevlet1.net/"), "marka_taklidi")

    def test_kendi_adi(self):
        from siniflandir import kendi_adi
        self.assertEqual(kendi_adi("trendyol.evomar.ro"), "evomar")
        self.assertEqual(kendi_adi("x.garantihan.com.tr"), "garantihan")
        self.assertEqual(kendi_adi("trendyol-kolye.pages.dev"), "trendyol-kolye")
        from siniflandir import kayitli_ad
        self.assertEqual(kayitli_ad("ptt.lopiy.com"), "lopiy.com")
        self.assertEqual(kayitli_ad("x.garantihan.com.tr"), "garantihan.com.tr")

    def test_ikon_markayi_ele_verir(self):
        import siniflandir as s
        resimli = """<html><head><title>Giriş</title></head><body><img src="logo.png">
<form><input type="password" name="p"></form></body></html>"""  # marka adı hiç yazmıyor
        eski = dict(s.IKONLAR)
        s.IKONLAR.clear(); s.IKONLAR["abc123"] = "Garanti"
        try:
            self.assertEqual(self.sinif("Garanti", resimli), "giris_formu")
            self.assertEqual(siniflandir("Garanti", "https://x.com/", resimli, ikon="ff00 abc123")[0], "oltalama")
            self.assertEqual(siniflandir("Garanti", "https://x.com/", BLOG, ikon="abc123")[0], "marka_taklidi")
        finally:
            s.IKONLAR.clear(); s.IKONLAR.update(eski)

    def test_gercek_siteye_yonlendirme(self):
        # Gerçek sitede giriş formu olması oltalama değildir.
        self.assertEqual(self.sinif("Ziraat", SAHTE_BANKA, "https://bireysel.ziraatbank.com.tr/"), "gercek_site")


if __name__ == "__main__":
    unittest.main()
