"""Olta, 4. aşama: ziyaret edilen sayfaya sınıf verir (oltalama mı, zararsız mı).

Kurallar bilerek basit ve okunur: her sınıfın nedeni tek cümleyle söylenebilmeli.

Veritabanındaki bütün kayıtları yeniden sınıflandırmak için:  python3 siniflandir.py
Elle karar vermek için:  python3 siniflandir.py elle <alan> <sınıf> "<neden>"
(Elle verilen kararlar yeniden sınıflandırmada korunur.)
"""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import kayit
from benzerlik import MARKALAR

# Sayfanın ham HTML'inde aranır.
ENGEL_IZLERI = ["fortiguard", "web filter violation", "web page blocked", "erişim engellenmiştir"]
# Cloudflare'in kendi sayfaları: sitenin içeriği değil, sonra yeniden denenir.
CLOUDFLARE_HATA = re.compile(r"<title>[^<]*\| 5\d\d: ")
CLOUDFLARE_DOGRULAMA = "/cdn-cgi/challenge-platform/h/"
PARK_IZLERI = [
    "parklogic", "sedoparking", "parkingcrew", "bodis.com", "domain is for sale",
    "buy this domain", "this domain is parked", "bu alan adı satılık", "afternic",
]
# Bir form alanının adında, ipucunda ya da etiketinde geçerse "hassas bilgi istiyor" sayarız.
HASSAS = re.compile(
    r"sifre|parola|password|tc ?kimlik|tckn|kimlik no|kart ?no|kart numara|cvv|cvc|"
    r"son kullanma|musteri no|iban"
)
META_ADLARI = {"og:site_name", "og:title", "application-name", "description", "og:description"}
# "PTT" başka dillerde de geçer (push-to-talk; Türkçe çeviri sunan sohbet uygulamaları bile var).
# PTT'yi ancak sayfada kargo/gönderi gibi PTT'ye özgü bir kelime de geçiyorsa marka sayarız.
PTT_IZ = re.compile(r"\b(kargo|gonderi|teslimat|pttavm|pttbank)")
# Yurt dışında aynı adı taşıyan şirketler var: N11 (Almanya), QNB (Katar). Bu markaları ancak
# sayfa Türkçeyse sayarız; ğ, ş, ı Türkçeye özgü (ç, ü, ö Almanca ve Fransızcada da var).
TURKCE_SART = {"n11", "QNB"}
TURKCE_HARF = re.compile(r"[ğşı]")
# Markaların gerçek sitelerinin ikon (favicon) parmak izleri -> marka. ziyaret.py --ikonlar üretir.
IKON_DOSYASI = Path(__file__).with_name("ikonlar.json")
IKONLAR = json.loads(IKON_DOSYASI.read_text(encoding="utf-8")) if IKON_DOSYASI.exists() else {}
# Sayfanın kendini tanıttığı yerler: başlık, büyük başlıklar (meta ve logo yazısı ayrıca eklenir).
KIMLIK_ETIKETLERI = {"title", "h1", "h2", "h3"}
# Bu platformlarda sitenin kendi adı, platformun adı değil bir önceki etikettir (x.pages.dev -> x).
PLATFORMLAR = ("pages.dev", "vercel.app", "netlify.app", "web.app", "firebaseapp.com", "github.io")
# Bu adreslerdeki giriş sayfası platformun kendisinin: parola platforma gider, site sahibine değil.
PLATFORM_GIRISI = (("zendesk.com", "/auth/"),)


def duzlestir(metin):
    """Küçük harfe çevirir ve Türkçe harfleri sadeleştirir: 'Şifre' -> 'sifre'."""
    return metin.replace("İ", "i").lower().translate(str.maketrans("ışçğöü", "iscgou"))


class Sayfa(HTMLParser):
    """HTML'den üç şey toplar: görünen yazı, sayfanın kendini tanıttığı yazı ve form alanları."""

    def __init__(self):
        super().__init__()
        self.yazi = []
        self.kimlik = []
        self.alanlar = []
        self.gizli = 0  # script/style içindeyken yazıyı sayma
        self.kimlikte = 0  # title/h1-h3 içinde
        self.etikette = 0  # <label> içinde: yazısı form alanının açıklamasıdır

    def handle_starttag(self, etiket, ozellikler):
        o = dict(ozellikler)
        if etiket in ("script", "style"):
            self.gizli += 1
        elif etiket == "meta" and (o.get("property") or o.get("name") or "") in META_ADLARI:
            self.yazi.append(o.get("content") or "")  # marka adı görünen yazıda değil burada olabilir
            self.kimlik.append(o.get("content") or "")
        elif etiket == "img":
            self.yazi.append(o.get("alt") or "")  # logo resmi
            self.kimlik.append(o.get("alt") or "")
        elif etiket == "input":
            self.alanlar.append(" ".join(o.get(k) or "" for k in ("type", "name", "id", "placeholder", "aria-label")))
        elif etiket in KIMLIK_ETIKETLERI:
            self.kimlikte += 1
        elif etiket == "label":
            self.etikette += 1

    def handle_endtag(self, etiket):
        if etiket in ("script", "style") and self.gizli:
            self.gizli -= 1
        elif etiket in KIMLIK_ETIKETLERI and self.kimlikte:
            self.kimlikte -= 1
        elif etiket == "label" and self.etikette:
            self.etikette -= 1

    def handle_data(self, veri):
        if self.gizli:
            return
        self.yazi.append(veri)
        if self.kimlikte:
            self.kimlik.append(veri)
        if self.etikette:
            self.alanlar.append(veri)


def marka_geciyor(marka, yazi):
    """Sayfa yazısında markanın adı, kelimeleri ya da gerçek adresi geçiyor mu?"""
    kelimeler, gercekler = MARKALAR[marka]
    for terim in [duzlestir(marka), *kelimeler, *gercekler]:
        if re.search(rf"\b{re.escape(terim)}\b", yazi):  # \b: 'ptt' 'chatgptteam' içinde sayılmasın
            return True
    return False


def kayitli_ad(sunucu):
    """Satın alınan alan adı: ptt.lopiy.com -> lopiy.com, x.garantihan.com.tr -> garantihan.com.tr."""
    etiketler = sunucu.split(".")
    # shortcut: com.tr gibi iki parçalı uzantıları kaba kuralla tanır; tam liste gerekirse Public Suffix List.
    if len(etiketler) >= 3 and len(etiketler[-1]) == 2 and etiketler[-2] in ("com", "net", "org", "gov", "edu", "co", "gen", "web"):
        return ".".join(etiketler[-3:])
    return ".".join(etiketler[-2:])


def kendi_adi(sunucu):
    """Sitenin kendi adı: trendyol.evomar.ro -> evomar, x.com.tr -> x, proje.pages.dev -> proje."""
    for p in PLATFORMLAR:
        if sunucu.endswith("." + p):
            return sunucu.split(".")[-p.count(".") - 2]
    return kayitli_ad(sunucu).split(".")[0]


def kendini_tanitiyor(marka, sunucu, yazi):
    """Sayfa kendi alan adını (marka kelimesi içermeyen kısmını) söylüyor mu? Oltalama sayfası
    markanın kılığına girer, kendi adresini söylemez; markayla iş yapan meşru panel söyler."""
    ad = duzlestir(kendi_adi(sunucu))
    if len(ad) < 4 or any(k in ad for k in MARKALAR[marka][0]):
        return None  # ad markanın kendisi ya da çok kısa (yanlış eşleşir)
    return ad if re.search(rf"\b{re.escape(ad)}\b", yazi) else None


def siniflandir(marka, son_url, html, hata=None, ikon=None):
    """(sınıf, gerekçe) döndürür. Kurallar yukarıdan aşağı; ilk tutan kazanır.
    ikon: sayfanın ikon parmak izleri, boşlukla ayrılmış (ziyaret.ikonlar)."""
    if hata:
        return "acilmadi", hata
    ham = html.lower()
    if any(iz in ham for iz in ENGEL_IZLERI):
        return "engellendi", "ağ filtresinin engel sayfası"

    # Marka, benzer adları kendisi alıp gerçek sitesine yönlendirmiş olabilir.
    sunucu = urlsplit(son_url).hostname or ""
    for g in MARKALAR[marka][1]:
        if sunucu == g or sunucu.endswith("." + g):
            return "gercek_site", f"markanın kendi sitesine yönleniyor ({g})"

    if CLOUDFLARE_HATA.search(ham):
        return "acilmadi", "Cloudflare hata sayfası: sitenin sunucusu yanıt vermiyor"
    if CLOUDFLARE_DOGRULAMA in ham and "chl_page" in ham:
        return "acilmadi", "Cloudflare bot doğrulaması açıldı, site içeriği görülemedi"
    if any(iz in ham for iz in PARK_IZLERI):
        return "park", "park sayfası (ad alınmış, site kurulmamış)"

    sayfa = Sayfa()
    sayfa.feed(html)
    yazi = duzlestir(" ".join(sayfa.yazi))
    kimlik = duzlestir(" ".join(sayfa.kimlik))
    alanlar = duzlestir(" ".join(sayfa.alanlar))
    marka_var = (marka_geciyor(marka, yazi) and (marka != "PTT" or bool(PTT_IZ.search(yazi)))
                 and (marka not in TURKCE_SART or bool(TURKCE_HARF.search(" ".join(sayfa.yazi).lower()))))
    # Şifre kutusu ya da adı/ipucu/etiketi hassas bilgi çağrıştıran bir form alanı.
    # Sayfanın geri kalanına bakmayız: "TC kimlik" geçen bir yazı + arama kutusu form sayılmasın.
    form_var = bool(HASSAS.search(alanlar))

    ikon_markasi = next((IKONLAR[iz] for iz in (ikon or "").split() if iz in IKONLAR), None)
    if ikon_markasi and form_var:
        return "oltalama", f"sayfa {ikon_markasi} gerçek sitesinin ikonunu kullanıyor ve hassas bilgi istiyor"

    if marka_var and form_var:
        if not marka_geciyor(marka, kimlik):
            return "giris_formu", "form ve marka adı var ama sayfa başlığı kendini marka olarak tanıtmıyor"
        if any(sunucu.endswith("." + p) and urlsplit(son_url).path.startswith(yol) for p, yol in PLATFORM_GIRISI):
            return "giris_formu", "form platformun kendi giriş sayfası, parola site sahibine gitmiyor"
        ad = kendini_tanitiyor(marka, sunucu, yazi)
        if ad:
            return "giris_formu", f"form ve marka adı var ama sayfa kendi adını söylüyor ({ad})"
        return "oltalama", "sayfa kendini marka olarak tanıtıyor ve hassas bilgi isteyen form var"
    if ikon_markasi:
        return "marka_taklidi", f"sayfa {ikon_markasi} gerçek sitesinin ikonunu kullanıyor"
    if marka_var:
        return "marka_taklidi", "sayfada marka adı geçiyor ama bilgi isteyen form yok"
    if form_var:
        return "giris_formu", "bilgi isteyen form var ama marka adı geçmiyor"
    if len(yazi.strip()) < 100:
        return "bos", "sayfada neredeyse hiç yazı yok"
    return "zararsiz", "marka adı da bilgi isteyen form da yok"


ELLE = "elle incelendi: "


if __name__ == "__main__":
    import sys

    db = kayit.baglan()
    if sys.argv[1:2] == ["elle"]:
        _, _, alan, sinif, neden = sys.argv
        n = db.execute("UPDATE supheliler SET sinif = ?, gerekce = ? WHERE alan = ?", (sinif, ELLE + neden, alan)).rowcount
        db.commit()
        sys.exit(print(f"{alan} -> {sinif}") if n else f"{alan} veritabanında yok")
    for satir in db.execute(
        "SELECT * FROM supheliler WHERE ziyaret_zamani IS NOT NULL AND coalesce(gerekce, '') NOT LIKE ?", (ELLE + "%",)
    ).fetchall():
        html = Path(satir["html"]).read_text(encoding="utf-8") if satir["html"] else ""
        sinif, gerekce = siniflandir(satir["marka"], satir["son_url"] or "", html, satir["hata"], satir["ikon"])
        db.execute("UPDATE supheliler SET sinif = ?, gerekce = ? WHERE alan = ?", (sinif, gerekce, satir["alan"]))
        print(f"{sinif:<14} {satir['alan']}  [{gerekce}]")
    db.commit()
