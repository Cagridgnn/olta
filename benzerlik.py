"""Olta, 2. aşama: bir alan adının Türk markalarına ne kadar benzediğini puanlar.

Deneme:  python3 benzerlik.py edevlet-giris.com akb4nk.net altisbank.com
"""

import sys
from functools import lru_cache

ESIK = 50  # bu puanın altı ekrana yazılmaz

# marka -> (alan adında aranacak kelimeler, markanın gerçek alan adları)
MARKALAR = {
    "e-Devlet": (["edevlet", "turkiyegov"], ["turkiye.gov.tr"]),
    "PTT": (["ptt", "pttkargo", "pttavm", "pttbank"], ["ptt.gov.tr", "pttavm.com"]),
    "Ziraat": (["ziraat", "ziraatbank"], ["ziraatbank.com.tr"]),
    "Garanti": (["garantibbva", "garantibank"], ["garantibbva.com.tr", "garantibank.eu"]),
    "İş Bankası": (["isbank", "isbankasi"], ["isbank.com.tr"]),
    "Akbank": (["akbank"], ["akbank.com"]),
    "Yapı Kredi": (["yapikredi"], ["yapikredi.com.tr"]),
    "Halkbank": (["halkbank"], ["halkbank.com.tr"]),
    "Vakıfbank": (["vakifbank"], ["vakifbank.com.tr"]),
    "Papara": (["papara"], ["papara.com"]),
    "Yurtiçi Kargo": (["yurtici", "yurticikargo"], ["yurticikargo.com"]),
    "Aras Kargo": (["araskargo"], ["araskargo.com.tr"]),
    "MNG Kargo": (["mngkargo"], ["mngkargo.com.tr"]),
    "Trendyol": (["trendyol"], ["trendyol.com"]),
    "Hepsiburada": (["hepsiburada"], ["hepsiburada.com"]),
    "Sahibinden": (["sahibinden"], ["sahibinden.com"]),
    "Turkcell": (["turkcell"], ["turkcell.com.tr"]),
    # Aralık 2026: Siber Güvenlik Başkanlığı listesinde son 30 günde sık görülenler.
    "QNB": (["qnb", "qnbfinansbank"], ["qnb.com.tr"]),
    "Enpara": (["enpara"], ["enpara.com"]),
    "DenizBank": (["denizbank"], ["denizbank.com"]),
    "TEB": (["cepteteb", "tebbank"], ["teb.com.tr", "cepteteb.com.tr"]),
    "ING": (["ingbank"], ["ing.com.tr"]),
    "Fibabanka": (["fibabanka"], ["fibabanka.com.tr"]),
    "Vakıf Katılım": (["vakifkatilim"], ["vakifkatilim.com.tr"]),
    "A101": (["a101"], ["a101.com.tr"]),
    "MHRS": (["mhrs"], ["mhrs.gov.tr"]),
    "e-Nabız": (["enabiz"], ["enabiz.gov.tr"]),
    # "hgs" tek başına olmaz: hgs.com büyük bir şirket. Oltalama adları bakiye/ödeme diye gelir.
    "HGS": (["hgsbakiye", "hgsbakiyeyukle", "hgsodeme", "hgsceza"], []),
    "Dolap": (["dolap"], ["dolap.com"]),
    "Yemeksepeti": (["yemeksepeti"], ["yemeksepeti.com"]),
    "n11": (["n11"], ["n11.com"]),
}

# Kısa ama başka kelimelerde neredeyse hiç geçmeyen markalar: kelimenin başındaysa sayarız
# (mhrsrandevu, a101kampanya). ptt, teb, bim, n11 gibi kısalar başka adlarda çok geçer.
AYIRT_EDICI = {"mhrs", "a101", "qnb"}

# Oltalama adlarında markanın yanına sık eklenen kelimeler.
YEM = {
    "giris", "login", "sifre", "dogrulama", "onay", "odeme", "basvuru", "destek",
    "online", "sube", "mobil", "guvenlik", "takip", "teslimat", "iade", "kampanya",
    "hediye", "bonus", "hesap", "kart", "aidat", "borc", "sorgu", "sorgulama",
    # Siber Güvenlik Başkanlığı listesinde (Aralık 2026) sık görülenler:
    "emekli", "firsat", "firsatlari", "promosyon", "kredi", "ilan", "sepet", "siparis",
    "get", "param", "guvende", "guvenli",
}

# Markaya benzeyen ya da marka adıyla başlayan ama kendi başına yaygın olan kelimeler.
YAYGIN = {"ibank", "ebank", "paparazzi", "olap", "enpar", "dolar"}

# Başka bir harfin yerine geçebilen karakterler: rakamlar, Türkçe harfler, Kiril ikizleri.
HOMOGLIF = str.maketrans({
    "0": "o", "1": "l", "3": "e", "4": "a", "5": "s",
    "ı": "i", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i",
})


def sadelestir(parca):
    """Göz aldatan karakterleri taklit ettikleri harfe çevirir: akb4nk -> akbank."""
    return parca.translate(HOMOGLIF).replace("rn", "m").replace("vv", "w")


def mesafe(a, b):
    """Levenshtein mesafesi: a'yı b'ye çevirmek için en az kaç harf eklenir,
    silinir ya da değiştirilir. Tabloyu satır satır dolduruyoruz."""
    onceki = list(range(len(b) + 1))
    for i, ha in enumerate(a, 1):
        simdiki = [i]
        for j, hb in enumerate(b, 1):
            simdiki.append(min(
                onceki[j] + 1,               # a'dan harf sil
                simdiki[j - 1] + 1,          # a'ya harf ekle
                onceki[j - 1] + (ha != hb),  # harfi değiştir (aynıysa bedava)
            ))
        onceki = simdiki
    return onceki[-1]


@lru_cache(maxsize=200_000)  # "www", "com" gibi parçalar sürekli tekrar eder, sonucu sakla
def parca_puani(parca):
    """Tek bir parçayı bütün marka kelimeleriyle karşılaştırır.
    En yüksek (puan, marka, neden) üçlüsünü ya da None döndürür."""
    sade = sadelestir(parca)
    # 1 hem l hem i yerine kullanılır (1sbank, z1raat); harf değiştirmede ikisini de dene.
    sadeler = {sade, sadelestir(parca.replace("1", "i"))}
    en_iyi = None
    for marka, (kelimeler, _) in MARKALAR.items():
        for k in kelimeler:
            sinir = 1 if len(k) < 10 else 2  # ancak uzun kelimede 2 harf hataya izin ver
            if parca == k:
                sonuc = (60, marka, "marka adı geçiyor")
            elif k in sadeler:
                sonuc = (90, marka, f"harf değiştirme ({parca} = {k})")
            elif k in AYIRT_EDICI and parca.startswith(k):  # a101, n11 rakamlı: sadeleştirmeden bak
                sonuc = (ESIK, marka, f"kelime marka adıyla başlıyor ({parca})")
            elif len(k) < 5:
                continue  # kısa kelimede (ptt) gevşek karşılaştırma çok yanlış alarm verir
            elif k in sade:
                artik = sade.replace(k, "", 1)
                if artik in YEM:
                    sonuc = (80, marka, f"marka + yem kelimesi ({artik})")
                elif len(artik) <= sinir:  # trendyoll: fazladan tek harf de yazım hatasıdır
                    sonuc = (60, marka, f"yanlış yazım ({parca} ~ {k})")
                elif len(k) >= 6 and sade.startswith(k) and sade not in YAYGIN:
                    # trendyolinc, paparaborsa, akbanknextintpre: hepsi listede oltalama çıktı.
                    # Sonda saymayız: axisbank, thisbank "isbank" ile biter.
                    sonuc = (ESIK, marka, f"kelime marka adıyla başlıyor ({parca})")
                else:
                    sonuc = (25, marka, "başka kelimenin içinde")
            elif sade not in YAYGIN and abs(len(sade) - len(k)) <= sinir and mesafe(sade, k) <= sinir:
                sonuc = (60, marka, f"yanlış yazım ({parca} ~ {k})")
            else:
                continue
            if en_iyi is None or sonuc[0] > en_iyi[0]:
                en_iyi = sonuc
    return en_iyi


def puanla(alan):
    """Alan adı için (puan, marka, neden) döndürür; hiçbir markayı çağrıştırmıyorsa None."""
    alan = alan.lower()
    for _, gercekler in MARKALAR.values():
        if any(alan == g or alan.endswith("." + g) for g in gercekler):
            return None  # markanın kendi sitesi

    kelimeler = []
    for etiket in alan.split("."):
        if etiket.startswith("xn--"):  # Türkçe/Kiril harfli adlar böyle kodlanır, çöz
            try:
                etiket = etiket[4:].encode("ascii").decode("punycode")
            except UnicodeError:
                pass
        kelimeler += etiket.split("-")
    # Yan yana iki kelimeyi birleşik de dene: e-devlet -> edevlet, turkiye.gov -> turkiyegov
    birlesikler = [a + b for a, b in zip(kelimeler, kelimeler[1:])]

    en_iyi = None
    for parca in kelimeler + birlesikler:
        sonuc = parca_puani(parca)
        # Birleştirilmiş parçada yazım hatası ya da baş eşleşmesi aramayız: turkiye+com turkiyegov'a,
        # paparazzi+pro "papara ile başlayan kelime"ye benzer çıkıyor.
        if sonuc and parca in birlesikler and sonuc[2].startswith(("yanlış yazım", "kelime marka")):
            continue
        if sonuc and (en_iyi is None or sonuc[0] > en_iyi[0]):
            en_iyi = sonuc
    if en_iyi is None:
        return None

    puan, marka, neden = en_iyi
    if puan >= ESIK and "yem" not in neden and any(k in YEM for k in kelimeler):
        puan, neden = min(puan + 25, 100), neden + " + yem kelimesi"
    return puan, marka, neden


if __name__ == "__main__":
    for alan in sys.argv[1:]:
        print(alan, "->", puanla(alan))
