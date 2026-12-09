"""Olta: CT kaydını canlı dinle, Türk markalarına benzeyen alan adlarını puanla,
veritabanına yaz ve siteyi ziyaret edip kanıt topla.

Çalıştırma:  uv run olta.py          (şu andan itibaren dinler)
             uv run olta.py 20000    (son 20000 kayıttan başlar, deneme için)

Bu dosya yalnızca herkese açık CT kaydını okur. Siteleri ziyaret eden kısım ziyaret.py.
"""

import base64
import http.client
import json
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import kayit
import ziyaret
from benzerlik import ESIK, puanla

# Google'ın Argon kaydı. Sertifikalar bitiş tarihine göre kayıtlara dağıtılır;
# bugün kesilen 90 günlük sertifikalar 2027'nin ilk yarısında biter, o yüzden 2027h1.
SUNUCU = "ct.googleapis.com"
YOL = "/logs/us1/argon2027h1/ct/v1"

# Bu kayıt istek başına en fazla 32 girdi veriyor ve saniyede ~230 sertifika büyüyor.
# Sırayla istek atarak yetişemeyiz, o yüzden aynı anda birkaç parça isteriz.
PARCA = 32
PARALEL = 12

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


def istek(yol):
    if not hasattr(yerel, "baglanti"):
        yerel.baglanti = http.client.HTTPSConnection(SUNUCU, timeout=20, context=TLS)
    try:
        yerel.baglanti.request("GET", f"{YOL}/{yol}")
        yanit = yerel.baglanti.getresponse()
        govde = yanit.read()
    except (OSError, http.client.HTTPException) as hata:
        yerel.baglanti.close()  # bozulan bağlantıyı at, sonraki istek yenisini açar
        del yerel.baglanti
        raise OSError(f"bağlantı koptu: {hata!r}")
    if yanit.status != 200:
        raise OSError(f"HTTP {yanit.status}")
    return json.loads(govde)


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


def parca_getir(bas, son):
    """bas'tan başlayıp bir sonraki 32'lik sınıra kadar olan girdileri getirir."""
    bitis = min(bas - bas % PARCA + PARCA - 1, son - 1)
    return istek(f"get-entries?start={bas}&end={bitis}")["entries"]


def main():
    geri = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    son = istek("get-sth")["tree_size"]  # kayıtta şu an kaç sertifika var
    konum = son - geri
    db = kayit.baglan()
    # Ziyaretçi ayrı iş parçacığında çalışır; yavaş bir site dinlemeyi durdurmasın.
    threading.Thread(target=ziyaret.dongu, daemon=True).start()
    taranan = 0
    havuz = ThreadPoolExecutor(PARALEL)
    print(f"Dinleniyor: https://{SUNUCU}{YOL}  (başlangıç: {konum})", flush=True)

    while True:
        try:
            if konum >= son:  # hepsini okuduk, yenileri gelsin diye bekle
                time.sleep(3)
                son = istek("get-sth")["tree_size"]
                continue
            # İlk parça konum'dan, sonrakiler 32'nin katlarından başlar.
            ilk_sinir = konum - konum % PARCA + PARCA
            baslar = [konum, *range(ilk_sinir, min(son, ilk_sinir + PARCA * (PARALEL - 1)), PARCA)]
            girdiler = []
            for bas, parca in zip(baslar, havuz.map(lambda b: parca_getir(b, son), baslar)):
                girdiler += parca
                if bas + len(parca) < min(bas - bas % PARCA + PARCA, son):
                    break  # sunucu eksik verdi; arada boşluk kalmasın diye burada dur
        except (OSError, ValueError) as hata:
            print(f"[bağlantı sorunu, 5 sn sonra tekrar] {hata}", file=sys.stderr)
            time.sleep(5)
            continue

        konum += len(girdiler)  # sunucu istediğimizden azını verebilir
        for girdi in girdiler:
            taranan += 1
            for alan in alan_adlari(base64.b64decode(girdi["leaf_input"])):
                alan = alan.removeprefix("*.")
                sonuc = puanla(alan)
                # ekle() adı daha önce gördüysek False döner; böylece her ad bir kez yazılır.
                if sonuc and sonuc[0] >= ESIK and kayit.ekle(db, alan, *sonuc):
                    puan, marka, neden = sonuc
                    print(f"{datetime.now():%H:%M:%S}  {puan:>3}  {marka:<14} {alan}  [{neden}]", flush=True)
            if taranan % 5000 == 0:
                print(f"[{taranan} sertifika tarandı, kuyrukta {son - konum}]", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
