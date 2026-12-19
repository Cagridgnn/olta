"""Olta, 4. aşama: ziyaret edilen sayfaya sınıf verir (oltalama mı, zararsız mı).

Kurallar bilerek basit ve okunur: her sınıfın nedeni tek cümleyle söylenebilmeli.

Veritabanındaki bütün kayıtları yeniden sınıflandırmak için:  python3 siniflandir.py
"""

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import kayit
from benzerlik import MARKALAR

# Sayfanın ham HTML'inde aranır.
ENGEL_IZLERI = ["fortiguard", "web filter violation", "web page blocked", "erişim engellenmiştir"]
PARK_IZLERI = [
    "parklogic", "sedoparking", "parkingcrew", "bodis.com", "domain is for sale",
    "buy this domain", "this domain is parked", "bu alan adı satılık", "afternic",
]
# Bir form alanının adında ya da çevresindeki yazıda geçerse "hassas bilgi istiyor" sayarız.
HASSAS = re.compile(
    r"sifre|parola|password|tc ?kimlik|tckn|kimlik no|kart ?no|kart numara|cvv|cvc|"
    r"son kullanma|musteri no|iban"
)
META_ADLARI = {"og:site_name", "og:title", "application-name", "description", "og:description"}
# "PTT" başka dillerde de geçer (push-to-talk). Türkçe sayfa işareti yoksa PTT'yi marka saymayız.
# shortcut: Türkçe harf ya da lang="tr" arar; Türkçe harfsiz bir PTT taklidi gelirse kelime listesine geçilmeli.
TURKCE_IZ = re.compile(r'[ğşıçüö]|lang="tr')


def duzlestir(metin):
    """Küçük harfe çevirir ve Türkçe harfleri sadeleştirir: 'Şifre' -> 'sifre'."""
    return metin.replace("İ", "i").lower().translate(str.maketrans("ışçğöü", "iscgou"))


class Sayfa(HTMLParser):
    """HTML'den iki şey toplar: görünen yazı ve form alanları."""

    def __init__(self):
        super().__init__()
        self.yazi = []
        self.alanlar = []
        self.gizli = 0  # script/style içindeyken yazıyı sayma

    def handle_starttag(self, etiket, ozellikler):
        o = dict(ozellikler)
        if etiket in ("script", "style"):
            self.gizli += 1
        elif etiket == "meta" and (o.get("property") or o.get("name") or "") in META_ADLARI:
            self.yazi.append(o.get("content") or "")  # marka adı görünen yazıda değil burada olabilir
        elif etiket == "img":
            self.yazi.append(o.get("alt") or "")  # logo resmi
        elif etiket == "input":
            self.alanlar.append(" ".join(o.get(k) or "" for k in ("type", "name", "id", "placeholder")))

    def handle_endtag(self, etiket):
        if etiket in ("script", "style") and self.gizli:
            self.gizli -= 1

    def handle_data(self, veri):
        if not self.gizli:
            self.yazi.append(veri)


def marka_geciyor(marka, yazi):
    """Sayfa yazısında markanın adı, kelimeleri ya da gerçek adresi geçiyor mu?"""
    kelimeler, gercekler = MARKALAR[marka]
    for terim in [duzlestir(marka), *kelimeler, *gercekler]:
        if re.search(rf"\b{re.escape(terim)}\b", yazi):  # \b: 'ptt' 'chatgptteam' içinde sayılmasın
            return True
    return False


def siniflandir(marka, son_url, html, hata=None):
    """(sınıf, gerekçe) döndürür. Kurallar yukarıdan aşağı; ilk tutan kazanır."""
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

    if any(iz in ham for iz in PARK_IZLERI):
        return "park", "park sayfası (ad alınmış, site kurulmamış)"

    sayfa = Sayfa()
    sayfa.feed(html)
    yazi = duzlestir(" ".join(sayfa.yazi))
    alanlar = duzlestir(" ".join(sayfa.alanlar))
    marka_var = marka_geciyor(marka, yazi) and (marka != "PTT" or bool(TURKCE_IZ.search(ham)))
    # Şifre kutusu ya da adı/etiketi hassas bilgi çağrıştıran bir form alanı
    form_var = bool(sayfa.alanlar) and bool(HASSAS.search(alanlar) or HASSAS.search(yazi))

    if marka_var and form_var:
        return "oltalama", "sayfada marka adı var ve hassas bilgi isteyen form var"
    if marka_var:
        return "marka_taklidi", "sayfada marka adı geçiyor ama bilgi isteyen form yok"
    if form_var:
        return "giris_formu", "bilgi isteyen form var ama marka adı geçmiyor"
    if len(yazi.strip()) < 100:
        return "bos", "sayfada neredeyse hiç yazı yok"
    return "zararsiz", "marka adı da bilgi isteyen form da yok"


if __name__ == "__main__":
    db = kayit.baglan()
    for satir in db.execute("SELECT * FROM supheliler WHERE ziyaret_zamani IS NOT NULL").fetchall():
        html = Path(satir["html"]).read_text(encoding="utf-8") if satir["html"] else ""
        sinif, gerekce = siniflandir(satir["marka"], satir["son_url"] or "", html, satir["hata"])
        db.execute("UPDATE supheliler SET sinif = ?, gerekce = ? WHERE alan = ?", (sinif, gerekce, satir["alan"]))
        print(f"{sinif:<14} {satir['alan']}  [{gerekce}]")
    db.commit()
