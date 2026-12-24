"""Olta, 3. aşama: şüpheli siteyi sıradan bir ziyaretçi gibi açar, kanıt toplar.

Yalnızca sayfayı açar: hiçbir şeye tıklamaz, form doldurmaz, dosya indirmez.

Tek başına deneme:  uv run ziyaret.py example.com
"""

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import Error, sync_playwright

import kayit
from benzerlik import MARKALAR
from bildirim import bildir
from siniflandir import IKON_DOSYASI, siniflandir

KLASOR = Path("kanit")
# Mac'te kurulu Chrome'u kullanırız; Linux sunucuda Playwright'ın kendi Chromium'unu.
KANAL = "chrome" if sys.platform == "darwin" else None
# Gerçek bir Chrome gibi görünmek için; bazı oltalama siteleri otomasyonu fark edince boş sayfa verir.
KIMLIK = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
)


def ikonlar(oturum, sayfa):
    """Sayfanın ikonlarının (favicon) parmak izleri. Oltalama kitleri gerçek sitenin ikonunu
    çoğu zaman bayt bayt kopyalar; ikon, yazısı resim olan sayfada bile markayı ele verir."""
    try:
        adresler = sayfa.evaluate("() => [...document.querySelectorAll('link[rel~=icon]')].map(l => l.href)")
    except Error:
        adresler = []
    izler = []
    for adres in [*adresler, urljoin(sayfa.url, "/favicon.ico")][:5]:
        try:
            yanit = oturum.request.get(adres, timeout=5000, max_redirects=3)
            govde = yanit.body() if yanit.ok else b""
        except Error:
            continue
        if 0 < len(govde) < 1_000_000:
            izler.append(hashlib.sha256(govde).hexdigest()[:16])
    return izler


def ziyaret_et(tarayici, alan):
    """Siteyi açar; ekran görüntüsü ve HTML'i kaydeder. Sonucu sözlük olarak döndürür."""
    KLASOR.mkdir(exist_ok=True)
    dosya = KLASOR / re.sub(r"[^a-z0-9.-]", "_", alan)  # alan adı dosya adı olacak, temizle
    # Her ziyaret temiz bir oturum: çerez, geçmiş, önbellek bir öncekinden taşınmaz.
    oturum = tarayici.new_context(
        user_agent=KIMLIK, locale="tr-TR", viewport={"width": 1280, "height": 800},
        accept_downloads=False,
    )
    try:
        sayfa = oturum.new_page()
        yanit = sayfa.goto(f"https://{alan}", timeout=15_000, wait_until="load")
        sayfa.wait_for_timeout(1500)  # sayfa kendini çizsin
        sayfa.screenshot(path=f"{dosya}.png")
        html = sayfa.content()
        for cerceve in sayfa.frames[1:]:  # iframe içleri: sahte sayfa asıl içeriği oraya gizleyebilir
            try:
                html += cerceve.content()
            except Error:
                pass  # çerçeve bu arada kapanmış olabilir; ana sayfa yeter
        Path(f"{dosya}.html").write_text(html, encoding="utf-8")
        return {
            "ikon": " ".join(ikonlar(oturum, sayfa)) or None,
            "http_durumu": yanit.status if yanit else None,
            "son_url": sayfa.url,
            "baslik": sayfa.title(),
            "ekran_goruntusu": f"{dosya}.png",
            "html": f"{dosya}.html",
            "hata": None,  # önceki başarısız denemenin hatası kalmasın
        }
    except Error as hata:
        if not tarayici.is_connected():
            raise  # sorun sitede değil, tarayıcı çökmüş; dongu() yeniden başlatsın
        return {"hata": str(hata).splitlines()[0]}  # alan adı çözülmedi, zaman aşımı vb.
    finally:
        oturum.close()


def dongu(nabiz=None):
    """Veritabanında ziyaret bekleyen oldukça sırayla ziyaret eder, yoksa bekler.

    nabiz verilirse her turda şimdiki zamanı yazar; olta.bekci() takıldığımızı buradan anlar.
    """
    if nabiz is not None:
        os.setsid()  # Chrome dahil bütün alt süreçler tek grupta olsun; bekçi hepsini birden öldürebilsin
    db = kayit.baglan()
    while True:
        # Günlerce çalışırken tarayıcı çökebilir. Çökerse ziyaretçi sessizce ölmesin,
        # 10 saniye bekleyip tarayıcıyı baştan açsın.
        try:
            with sync_playwright() as p:
                tarayici = p.chromium.launch(channel=KANAL, headless=True)
                while True:
                    ziyaret_sirasi(db, tarayici)
                    if nabiz is not None:
                        nabiz.value = time.time()
        except Exception as hata:
            print(f"[ziyaretçi yeniden başlıyor] {hata!r}", file=sys.stderr)
            time.sleep(10)


def ziyaret_sirasi(db, tarayici):
    """Kuyruktan bir site alıp ziyaret eder; kuyruk boşsa 2 saniye bekler."""
    satir = kayit.siradaki(db)
    if satir is None:
        time.sleep(2)
        return
    kayit.ziyarete_basla(db, satir["alan"])
    sonuc = ziyaret_et(tarayici, satir["alan"])
    html = Path(sonuc["html"]).read_text(encoding="utf-8") if "html" in sonuc else ""
    sonuc["sinif"], sonuc["gerekce"] = siniflandir(
        satir["marka"], sonuc.get("son_url", ""), html, sonuc.get("hata"), sonuc.get("ikon")
    )
    kayit.ziyaret_yaz(db, satir["alan"], sonuc)
    print(f"          {sonuc['sinif'].upper()}: {satir['alan']}  [{sonuc['gerekce']}]", flush=True)
    if sonuc["sinif"] == "oltalama":
        bildir("Olta: oltalama yakalandı", f"{satir['alan']} ({satir['marka']})")


def ikon_listesi_cikar(tarayici):
    """Markaların gerçek sitelerini açıp ikon parmak izlerini ikonlar.json'a ekler.
    Var olanı silmez: bir site o an açılmazsa önceki turdan gelen ikonu kalır."""
    liste = json.loads(IKON_DOSYASI.read_text(encoding="utf-8")) if IKON_DOSYASI.exists() else {}
    for marka, (_, gercekler) in MARKALAR.items():
        for gercek in gercekler:
            oturum = tarayici.new_context(user_agent=KIMLIK, locale="tr-TR", accept_downloads=False)
            try:
                sayfa = oturum.new_page()
                sayfa.goto(f"https://{gercek}", timeout=40_000, wait_until="domcontentloaded")  # banka sayfaları ağır
                for iz in ikonlar(oturum, sayfa):  # aynı ikonu iki marka kullanıyorsa ikisini de yaz
                    if marka not in liste.get(iz, "").split(" / "):
                        liste[iz] = f"{liste[iz]} / {marka}" if iz in liste else marka
                print(marka, gercek, "tamam", flush=True)
            except Error as hata:
                print(marka, gercek, "açılmadı:", str(hata).splitlines()[0], flush=True)
            finally:
                oturum.close()
    IKON_DOSYASI.write_text(json.dumps(liste, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(len(liste), "ikon ->", IKON_DOSYASI)


if __name__ == "__main__":
    if sys.argv[1:] == ["--ikonlar"]:  # uv run ziyaret.py --ikonlar
        with sync_playwright() as p:
            ikon_listesi_cikar(p.chromium.launch(channel=KANAL, headless=True))
    elif len(sys.argv) > 1:
        with sync_playwright() as p:
            tarayici = p.chromium.launch(channel=KANAL, headless=True)
            for alan in sys.argv[1:]:
                print(alan, ziyaret_et(tarayici, alan))
    else:
        dongu()
