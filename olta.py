"""Olta: CT kaydını canlı dinle, Türk markalarına benzeyen alan adlarını puanla,
veritabanına yaz ve siteyi ziyaret edip kanıt topla.

Çalıştırma:  uv run olta.py          (şu andan itibaren dinler)
             uv run olta.py 20000    (son 20000 kayıttan başlar, deneme için)
Kapatıp açınca kaldığı yerden devam eder; aradaki sertifikaları da okur.

Bu dosya yalnızca herkese açık CT kaydını okur. Siteleri ziyaret eden kısım ziyaret.py.
"""

import gzip
import http.client
import json
import multiprocessing
import os
import signal
import sqlite3
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from urllib.request import urlopen

import kayit
from benzerlik import ESIK, puanla
from bildirim import bildir

# Dinlenen CT kayıtları. Bunlar "tiled" (Static CT) kayıtlar: sertifikalar 256'lık
# hazır dosyalar ("karo") halinde sunulur, tek istekte 256 sertifika gelir.
# İkisi Let's Encrypt'in, biri Google'ın. Let's Encrypt sertifikaları kendi iki kaydına
# bölüştürüyor (Aralık 2026 ölçümü: Sycamore ile Willow'un son karolarında adların ancak üçte
# ikisi ortak), o yüzden ikisini de dinliyoruz. Google'ın ParcelYard kaydı PlumbersArms'ın
# neredeyse aynısı (%95 ortak), onu dinlemiyoruz.
AILELER = ("Let's Encrypt Sycamore", "Let's Encrypt Willow", "Google PlumbersArms")
# Sertifikalar bitiş tarihine göre altı aylık kayıtlara dağıtılır (2027h1, 2027h2...). Hangi
# kaydın dinleneceğini Google'ın herkese açık kayıt listesinden kendimiz seçeriz; adresler elle
# yazılı olsaydı yarıyıl değişince Olta hata vermeden körleşirdi.
KAYIT_LISTESI = "https://www.gstatic.com/ct/log_list/v3/log_list.json"
ILERI = timedelta(days=100)  # bugün kesilen sertifikaların çoğu bu süre içinde biter
LISTE_ARALIGI = 6 * 3600  # kayıt listesine kaç saniyede bir yeniden bakılır
# Liste alınamazsa bunlarla başlarız (Aralık 2026'da geçerli olanlar).
YEDEK_KAYITLAR = {
    "sycamore2027h1": "https://mon.sycamore.ct.letsencrypt.org/2027h1",
    "willow2027h1": "https://mon.willow.ct.letsencrypt.org/2027h1",
    "plumbersarms2027h1": "https://storage.googleapis.com/plumbersarms2027h1.prod.certificate.transparency.goog",
}
KARO = 256    # bir karodaki sertifika sayısı
PARALEL = 4   # aynı anda indirilen karo sayısı
NABIZ_SURESI = 120  # ziyaretçi bu kadar saniye ses vermezse takılmış sayılır (en uzun ziyaret ~50 sn)

# Sertifikanın içinde alan adlarının durduğu bölümün (Subject Alternative Name)
# kimliği: OID 2.5.29.17'nin DER ile yazılmış hali.
SAN_OID = bytes.fromhex("0603551d11")

# python.org'dan kurulan Python, Mac'te kök sertifikaları kendiliğinden bulamıyor.
# Doğrulamayı kapatmak yerine macOS'un kendi sertifika dosyasını gösteriyoruz.
TLS = ssl.create_default_context()
if not TLS.get_ca_certs():
    TLS.load_verify_locations("/etc/ssl/cert.pem")

# Her istekte yeni bağlantı açarsak (TLS el sıkışması) hem yavaş olur hem Google kısar.
# Bu yüzden her iş parçacığı kendi bağlantısını açık tutup tekrar tekrar kullanır.
yerel = threading.local()


def istek(adres):
    """Adresi getirir, gövdeyi bayt olarak döndürür."""
    url = urlsplit(adres)
    if not hasattr(yerel, "baglanti"):  # her iş parçacığı tek bir sunucuyla konuşur
        yerel.baglanti = http.client.HTTPSConnection(url.hostname, timeout=20, context=TLS)
    try:
        yerel.baglanti.request("GET", url.path)
        yanit = yerel.baglanti.getresponse()
        govde = yanit.read()
    except (OSError, http.client.HTTPException) as hata:
        yerel.baglanti.close()  # bozulan bağlantıyı at, sonraki istek yenisini açar
        del yerel.baglanti
        raise OSError(f"bağlantı koptu: {hata!r}")
    if yanit.status != 200:
        raise OSError(f"HTTP {yanit.status} {url.path}")
    return gzip.decompress(govde) if govde[:2] == b"\x1f\x8b" else govde  # bazı sunucular sıkıştırır


def agac_boyu(kayit_adresi):
    """Kayıtta şu an kaç sertifika var. checkpoint dosyasının 2. satırı."""
    return int(istek(f"{kayit_adresi}/checkpoint").split(b"\n")[1])


def karo_yolu(n):
    """Karo numarasını adrese çevirir: 1234067 -> x001/x234/067 (C2SP tlog-tiles)."""
    parcalar = []
    while True:
        parcalar.append(f"{n % 1000:03d}")
        n //= 1000
        if n == 0:
            break
    return "/".join(["x" + p for p in reversed(parcalar[1:])] + [parcalar[0]])


def karo_sertifikalari(veri):
    """Bir karonun baytlarını sertifikalara böler. Her girdi (Static CT TileLeaf):
    zaman(8) tür(2), sonra türe göre sertifika ya da ön sertifika, uzantılar ve zincir."""
    i = 0
    sertifikalar = []

    def oku(boy_bayt):  # başında uzunluğu yazan bir alanı okur
        nonlocal i
        boy = int.from_bytes(veri[i : i + boy_bayt], "big")
        alan = veri[i + boy_bayt : i + boy_bayt + boy]
        i += boy_bayt + boy
        return alan

    while i < len(veri):
        tur = int.from_bytes(veri[i + 8 : i + 10], "big")
        i += 10
        if tur == 0:  # normal sertifika
            sertifikalar.append(oku(3))
            oku(2)  # uzantılar
        else:  # ön sertifika: alan adları TBS kısmında
            i += 32  # yayıncının anahtar özeti
            sertifikalar.append(oku(3))
            oku(2)  # uzantılar
            oku(3)  # ön sertifikanın tamamı; alan adları zaten TBS'den alındı
        oku(2)  # zincir parmak izleri
    return sertifikalar


def tlv(veri, i):
    """DER'de her şey etiket-uzunluk-değer üçlüsüdür. i'deki üçlüyü okur,
    (etiket, değerin başı, değerin sonu) döndürür."""
    etiket, uzunluk = veri[i], veri[i + 1]
    i += 2
    if uzunluk & 0x80:  # uzunluk 127'yi aşıyorsa, kaç baytla yazıldığı burada
        bayt_sayisi = uzunluk & 0x7F
        uzunluk = int.from_bytes(veri[i : i + bayt_sayisi], "big")
        i += bayt_sayisi
    return etiket, i, i + uzunluk


def alan_adlari(yaprak):
    """Bir kayıt girdisinin ham baytlarından sertifikadaki alan adlarını çıkarır."""
    i = yaprak.find(SAN_OID)
    if i < 0:
        return []
    etiket, bas, son = tlv(yaprak, i + len(SAN_OID))
    if etiket == 0x01:  # isteğe bağlı "kritik" bayrağı, atla
        etiket, bas, son = tlv(yaprak, son)
    etiket, bas, son = tlv(yaprak, bas)  # OCTET STRING'in içindeki liste
    adlar = []
    i = bas
    while i < son:
        etiket, d_bas, d_son = tlv(yaprak, i)
        if etiket == 0x82:  # 0x82 = dNSName, yani alan adı
            adlar.append(yaprak[d_bas:d_son].decode("ascii", "replace").lower())
        i = d_son
    return adlar


def kayitlari_sec(liste, simdi):
    """Dinlenecek kayıtlar: bizim ailelerden, kullanılabilir durumda ve zaman aralığı
    [bugün, bugün + 100 gün] ile kesişenler. Yarıyıl geçişlerinde eski ve yeni kayıt birlikte
    dinlenir, Olta hiçbir an kör kalmaz."""
    bas, son = simdi.strftime("%Y-%m-%dT%H:%M:%S"), (simdi + ILERI).strftime("%Y-%m-%dT%H:%M:%S")
    secilen = {}
    for operator in liste["operators"]:
        for kayit_ in operator.get("tiled_logs", []):
            aralik = kayit_.get("temporal_interval", {})
            if (kayit_["description"].startswith(AILELER) and "usable" in kayit_.get("state", {})
                    and aralik.get("start_inclusive", "") < son and aralik.get("end_exclusive", "") > bas):
                secilen[kayit_["description"].split()[-1].lower()] = kayit_["monitoring_url"].rstrip("/")
    return secilen


def guncel_kayitlar():
    try:
        with urlopen(KAYIT_LISTESI, timeout=30, context=TLS) as yanit:
            secilen = kayitlari_sec(json.load(yanit), datetime.now(timezone.utc))
        if secilen:
            return secilen
    except (OSError, ValueError, KeyError) as hata:
        print(f"[kayıt listesi alınamadı, yedek liste kullanılıyor] {hata!r}", file=sys.stderr)
    return YEDEK_KAYITLAR


def dinle(ad, kayit_adresi, geri):
    """Tek bir CT kaydını sonsuza kadar okur. Her kayıt kendi iş parçacığında çalışır."""
    son = agac_boyu(kayit_adresi)
    db = kayit.baglan()
    kalinan = kayit.konum_oku(db, kayit_adresi)
    # geri verilmediyse kaldığımız yerden; ilk açılışta şu andan başlarız.
    karo = max(son - geri, 0) // KARO if geri or kalinan is None else kalinan  # sıradaki okunacak karo
    taranan = 0
    havuz = ThreadPoolExecutor(PARALEL)
    print(f"Dinleniyor: {kayit_adresi}  (başlangıç: {karo * KARO}, geride: {son - karo * KARO})", flush=True)

    boy_zamani = time.monotonic()
    while True:
        try:
            # Geride kalırken de ağaç büyür: boyu dakikada bir yenile, "geride" sayısı doğru kalsın.
            if time.monotonic() - boy_zamani > 60:
                son, boy_zamani = agac_boyu(kayit_adresi), time.monotonic()
            # Yalnızca dolmuş karoları okuruz; yarım karo birkaç saniyede dolar.
            hazir = son // KARO
            if karo >= hazir:
                time.sleep(3)
                son = agac_boyu(kayit_adresi)
                continue
            kayit.konum_yaz(db, kayit_adresi, karo)  # buraya kadarki karolar işlendi
            kayit.nabiz_yaz(db, f"ct:{ad}", son - karo * KARO)
            sira = range(karo, min(hazir, karo + PARALEL))
            karolar = list(havuz.map(lambda n: istek(f"{kayit_adresi}/tile/data/{karo_yolu(n)}"), sira))
        except (OSError, ValueError, sqlite3.Error) as hata:  # veritabanı kilitliyse de bekleyip dene
            print(f"[{ad}: bağlantı sorunu, 5 sn sonra tekrar] {hata}", file=sys.stderr)
            time.sleep(5)
            continue

        karo += len(karolar)
        for veri in karolar:
            for sertifika in karo_sertifikalari(veri):
                taranan += 1
                for alan in alan_adlari(sertifika):
                    alan = alan.removeprefix("*.")
                    sonuc = puanla(alan)
                    # ekle() adı daha önce gördüysek False döner; böylece her ad bir kez yazılır.
                    if sonuc and sonuc[0] >= ESIK and kayit.ekle(db, alan, *sonuc):
                        puan, marka, neden = sonuc
                        print(f"{datetime.now():%H:%M:%S}  {puan:>3}  {marka:<14} {alan}  [{neden}]", flush=True)
                if taranan % 20000 == 0:
                    print(f"[{ad}: {taranan} sertifika tarandı, kuyrukta {son - karo * KARO}]", file=sys.stderr)


class SaglikBekcisi:
    """Dakikada bir kayit.saglik_sorunlari()'na bakar; yeni çıkan sorunu bir kez bildirir.
    Açılışta ve Mac uyuyup uyandıktan sonra 10 dakika susar: o sırada herkes geride kalmıştır."""

    SUSMA = 600  # saniye

    def __init__(self):
        self.bildirilen = set()
        self.duvar, self.monoton = time.time(), time.monotonic()
        self.sus_kadar = self.duvar + self.SUSMA

    def kontrol(self, db):
        duvar, monoton = time.time(), time.monotonic()
        # Uyku sırasında duvar saati ilerler, monotonic saat (macOS) ilerlemez.
        if (duvar - self.duvar) - (monoton - self.monoton) > 120:
            self.sus_kadar = duvar + self.SUSMA
        self.duvar, self.monoton = duvar, monoton
        if duvar < self.sus_kadar:
            return []
        sorunlar = dict(kayit.saglik_sorunlari(db))
        yeni = [aciklama for anahtar, aciklama in sorunlar.items() if anahtar not in self.bildirilen]
        for aciklama in yeni:
            print(f"[SAĞLIK] {aciklama}", file=sys.stderr, flush=True)
            bildir("Olta: bir şeyler ters gidiyor", aciklama)
        self.bildirilen = set(sorunlar)
        return yeni


def bekci(hedef, sure, kez=None):
    """hedef(nabiz)'ı ayrı süreçte çalıştırır. Süreç ölürse ya da `sure` saniye nabız
    vermezse öldürüp yeniden başlatır. kez: kaç tur dönsün (yalnızca testler için).

    Playwright'ın bazı çağrıları (sayfa içeriğini okumak gibi) zaman aşımı tanımıyor;
    21 Aralık 2026'da ziyaretçi böyle sessizce takıldı, 700'den fazla site ziyaretsiz kaldı.
    """
    while kez is None or kez > 0:
        nabiz = multiprocessing.Value("d", time.time())
        surec = multiprocessing.Process(target=hedef, args=(nabiz,), daemon=True)
        surec.start()
        while surec.is_alive() and time.time() - nabiz.value < sure:
            time.sleep(1)
        if surec.is_alive():
            print(f"[ziyaretçi {sure} sn ses vermedi, yeniden başlıyor]", file=sys.stderr, flush=True)
            try:
                os.killpg(surec.pid, signal.SIGKILL)  # hedef kendi süreç grubunu açar; Chrome da ölsün
            except ProcessLookupError:
                pass  # tam o anda kendiliğinden bitmiş
        surec.join()
        if kez is not None:
            kez -= 1


def main():
    import takip
    import ziyaret  # playwright yalnızca ziyaret için gerekli; testler onsuz çalışsın

    geri = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    # Ziyaretçi ayrı süreçte çalışır: yavaş bir site dinlemeyi durdurmasın, takılırsa bekçi kurtarsın.
    threading.Thread(target=bekci, args=(ziyaret.dongu, NABIZ_SURESI), daemon=True).start()
    threading.Thread(target=takip.dongu, daemon=True).start()  # kapanma ve Başkanlık listesi
    dinlenen = set()
    db = kayit.baglan()
    saglik = SaglikBekcisi()
    liste_zamani = 0
    while True:  # iş parçacıkları arka planda; ana program kayıt listesine ve sağlığa bakar
        if time.time() - liste_zamani > LISTE_ARALIGI:
            liste_zamani = time.time()
            for ad, kayit_adresi in guncel_kayitlar().items():
                if kayit_adresi not in dinlenen:  # süresi geçen eski kayıt da açık kalır; zararı yok
                    dinlenen.add(kayit_adresi)
                    threading.Thread(target=dinle, args=(ad, kayit_adresi, geri), daemon=True).start()
        saglik.kontrol(db)
        time.sleep(60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
