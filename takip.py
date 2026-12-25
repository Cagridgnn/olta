"""Olta, 6. aşama: yakaladıklarımızın sonrasını izler.

1. Kapanma: "oltalama" sayılan sitelere birkaç saatte bir bakar, kapandığı anı yazar.
   Böylece "yakalandı -> ihbar edildi -> X saat sonra kapandı" çizelgesi kendiliğinden çıkar.
2. Başkanlık listesi: Siber Güvenlik Başkanlığı'nın zararlı bağlantı listesinde Türk markası
   geçen yeni adresleri saatte bir okur.
   - Olta'nın zaten yakaladıklarına listeye giriş zamanını yazar: Olta'nın ne kadar erken
     davrandığı buradan ölçülür.
   - Yakalayamadıklarını kuyruğa ekler. CT bazı oltalama sitelerini hiç göstermez:
     *.alan.com joker sertifikası alt adresleri gizler, vercel.app gibi platformlar tek ortak
     sertifika kullanır. Bu adresler Türkiye'de erişime kapalı olduğundan ziyaret çoğu zaman
     "engellendi" çıkar; ama kayıt ve kapanma takibi yine de işe yarar.

Bu dosya da yalnızca herkese açık kayıtları okur ve siteye sıradan bir ziyaretçi gibi bakar.
"""

import json
import sys
import time
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

import kayit
from bildirim import bildir
from benzerlik import MARKALAR, puanla
from olta import TLS
from siniflandir import kayitli_ad

LISTE_API = "https://siberguvenlik.gov.tr/api/address/index?page=1&q="
LISTE_NEDENI = "Siber Güvenlik Başkanlığı listesinde"
LISTE_GUN = 7  # listede bundan eski kayıtları kuyruğa eklemeyiz
KONTROL_ARALIGI = timedelta(hours=3)
TUR_ARALIGI = 3600  # saniye
TARAYICI = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"


def getir(adres, en_fazla=300_000, sure=30):
    istek = Request(adres, headers={"User-Agent": TARAYICI})
    try:
        with urlopen(istek, timeout=sure, context=TLS) as yanit:
            return yanit.read(en_fazla)
    except HTTPError as hata:  # 403/404 sayfası da bilgi taşır (Cloudflare uyarısı 403 döner)
        return hata.read(en_fazla)


def karar(dns, govde):
    """Google DNS cevabına ve sayfanın gövdesine bakıp kapanma nedenini ya da None döndürür."""
    if dns.get("Status") == 3:
        return "alan adı artık yok (NXDOMAIN)"
    if not any(cevap.get("type") == 1 for cevap in dns.get("Answer", [])):
        return "alan adının IP kaydı silinmiş"
    if govde and b"Suspected Phishing" in govde:
        return "Cloudflare oltalama uyarısı koymuş"
    return None


def kapanma_nedeni(alan):
    """Site kapandıysa nedenini, açıksa ya da anlaşılamıyorsa None döndürür.
    DNS'i Google'a soruyoruz: okul/yurt ağı engelli sitelere sahte IP döndürüyor."""
    try:
        dns = json.loads(getir(f"https://dns.google/resolve?name={quote(alan)}&type=A"))
    except (OSError, ValueError):
        return None  # soramadık; karar verme, sonraki turda tekrar bak
    try:
        govde = getir(f"https://{alan}/") if dns.get("Answer") else b""
    except OSError:
        govde = b""  # bağlanamamak tek başına kapandı demek değil (ağ filtresi, geçici kesinti)
    return karar(dns, govde)


def kapananlari_bul(db):
    esik = (datetime.now() - KONTROL_ARALIGI).isoformat(timespec="seconds")
    satirlar = db.execute(
        """SELECT alan FROM supheliler WHERE sinif = 'oltalama' AND kapanma IS NULL
           AND (son_kontrol IS NULL OR son_kontrol < ?)""",
        (esik,),
    ).fetchall()
    for satir in satirlar:
        neden = kapanma_nedeni(satir["alan"])
        db.execute(
            "UPDATE supheliler SET son_kontrol = ?, kapanma = ?, kapanma_nedeni = ? WHERE alan = ?",
            (kayit.simdi(), kayit.simdi() if neden else None, neden, satir["alan"]),
        )
        db.commit()
        if neden:
            print(f"{datetime.now():%H:%M:%S}  KAPANDI  {satir['alan']}  [{neden}]", flush=True)
            bildir("Olta: oltalama sitesi kapandı", f"{satir['alan']}: {neden}")


def liste_adi(model):
    """Liste kaydından alan adını çıkarır; IP adresiyse None."""
    adres = model["url"].strip().lower()
    alan = urlsplit(adres if "://" in adres else "//" + adres).hostname or ""
    if not alan or alan.replace(".", "").isdigit():
        return None
    return alan


def liste_tara(db):
    """Her marka kelimesi için listenin en yeni kayıtlarını okur."""
    sinir = (datetime.now() - timedelta(days=LISTE_GUN)).isoformat(sep=" ")
    for kelimeler, _ in MARKALAR.values():
        for kelime in kelimeler:
            try:  # arama bazen bir dakikayı aşıyor; o kelimeyi sonraki tura bırak
                modeller = json.loads(getir(LISTE_API + quote(kelime), en_fazla=2_000_000, sure=90))["models"]
            except (OSError, ValueError) as hata:
                print(f"[takip: '{kelime}' araması olmadı: {hata!r}]", file=sys.stderr, flush=True)
                continue
            for model in modeller:
                alan = liste_adi(model)
                sonuc = puanla(alan) if alan else None
                if not sonuc:  # "ptt" araması alakasız adresleri de getirir
                    continue
                zaman = model["date"][:19].replace(" ", "T")
                if db.execute("UPDATE supheliler SET liste_zamani = ? WHERE alan = ? AND liste_zamani IS NULL",
                              (zaman, alan)).rowcount:
                    print(f"{datetime.now():%H:%M:%S}  LİSTEDE  {alan}", flush=True)
                elif model["date"] >= sinir and kayit.ekle(db, alan, sonuc[0], sonuc[1], LISTE_NEDENI):
                    db.execute("UPDATE supheliler SET liste_zamani = ? WHERE alan = ?", (zaman, alan))
                    print(f"{datetime.now():%H:%M:%S}  LİSTEDEN  {alan}", flush=True)
                db.commit()
            time.sleep(1)  # devletin sunucusunu yormayalım


def oltalama_listede(db):
    """Liste çoğu zaman alt alan adını değil ana alan adını yazar (servis-x.update-your-data.com ->
    update-your-data.com) ve marka araması bu satırları getirmez; oltalama satırlarını adıyla ararız."""
    for (alan,) in db.execute(
        "SELECT alan FROM supheliler WHERE sinif = 'oltalama' AND liste_zamani IS NULL").fetchall():
        ana = kayitli_ad(alan)
        try:
            modeller = json.loads(getir(LISTE_API + quote(ana), en_fazla=2_000_000, sure=90))["models"]
        except (OSError, ValueError):
            continue
        zaman = min((m["date"][:19].replace(" ", "T") for m in modeller if liste_adi(m) in (alan, ana)), default=None)
        if zaman:
            db.execute("UPDATE supheliler SET liste_zamani = ? WHERE alan = ?", (zaman, alan))
            db.commit()
            print(f"{datetime.now():%H:%M:%S}  LİSTEDE  {alan} ({ana})", flush=True)
        time.sleep(1)


def dongu():
    db = kayit.baglan()
    while True:
        try:
            liste_tara(db)
            oltalama_listede(db)
            kapananlari_bul(db)
            kayit.nabiz_yaz(db, "takip")
        except Exception as hata:  # ağ ya da sunucu sorunu bir turu bozsun, takibi öldürmesin
            print(f"[takip: {hata!r}]", file=sys.stderr, flush=True)
        time.sleep(TUR_ARALIGI)


if __name__ == "__main__":
    # Tek tur çalıştırıp çıkar:  python3 takip.py
    db = kayit.baglan()
    liste_tara(db)
    oltalama_listede(db)
    kapananlari_bul(db)
