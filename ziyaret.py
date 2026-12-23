"""Olta, 3. aşama: şüpheli siteyi sıradan bir ziyaretçi gibi açar, kanıt toplar.

Yalnızca sayfayı açar: hiçbir şeye tıklamaz, form doldurmaz, dosya indirmez.

Tek başına deneme:  uv run ziyaret.py example.com
"""

import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

import kayit
from bildirim import bildir
from siniflandir import siniflandir

KLASOR = Path("kanit")
# Mac'te kurulu Chrome'u kullanırız; Linux sunucuda Playwright'ın kendi Chromium'unu.
KANAL = "chrome" if sys.platform == "darwin" else None
# Gerçek bir Chrome gibi görünmek için; bazı oltalama siteleri otomasyonu fark edince boş sayfa verir.
KIMLIK = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
)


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
        satir["marka"], sonuc.get("son_url", ""), html, sonuc.get("hata")
    )
    kayit.ziyaret_yaz(db, satir["alan"], sonuc)
    print(f"          {sonuc['sinif'].upper()}: {satir['alan']}  [{sonuc['gerekce']}]", flush=True)
    if sonuc["sinif"] == "oltalama":
        bildir("Olta: oltalama yakalandı", f"{satir['alan']} ({satir['marka']})")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with sync_playwright() as p:
            tarayici = p.chromium.launch(channel=KANAL, headless=True)
            for alan in sys.argv[1:]:
                print(alan, ziyaret_et(tarayici, alan))
    else:
        dongu()
