"""Olta, 3. aşama: şüpheli alan adlarını ve toplanan kanıtı SQLite'ta tutar.

Veritabanı aynı zamanda iş kuyruğu: dinleyici satır ekler, ziyaretçi
ziyaret_zamani boş olanları sırayla alır. Program kapanıp açılsa da kuyruk kaybolmaz.
"""

import sqlite3
from datetime import datetime, timedelta

DOSYA = "olta.db"
# Sertifika çoğu zaman site yayına girmeden kesilir; açılmayan siteye bir süre sonra tekrar bakarız.
TEKRAR_ARALIGI = timedelta(hours=1)
EN_FAZLA_DENEME = 3
# Boş ya da park sayfası gösteren ad, sertifikası çıktıktan sonra kite kavuşabilir; bir gün sonra
# bir kez daha bakarız.
BEKLEYEN_ARALIGI = timedelta(hours=24)

SEMA = """
CREATE TABLE IF NOT EXISTS supheliler (
    alan            TEXT PRIMARY KEY,  -- aynı ad ikinci kez eklenemez
    puan            INTEGER NOT NULL,
    marka           TEXT NOT NULL,
    neden           TEXT NOT NULL,
    gorulme         TEXT NOT NULL,     -- CT kaydında ne zaman gördük
    ziyaret_zamani  TEXT,              -- boşsa henüz ziyaret edilmedi
    http_durumu     INTEGER,
    son_url         TEXT,              -- yönlendirmelerden sonra varılan adres
    baslik          TEXT,
    ekran_goruntusu TEXT,              -- dosya yolu
    html            TEXT,              -- dosya yolu
    hata            TEXT,              -- site açılamadıysa neden
    sinif           TEXT,              -- oltalama, park, zararsiz... (siniflandir.py)
    gerekce         TEXT,
    deneme          INTEGER NOT NULL DEFAULT 0,  -- kaç kez ziyaret edildi
    liste_zamani    TEXT,              -- Siber Güvenlik Başkanlığı listesine ne zaman girdi
    son_kontrol     TEXT,              -- oltalama sitesine en son ne zaman bakıldı (takip.py)
    kapanma         TEXT,              -- sitenin kapandığını ilk ne zaman gördük
    kapanma_nedeni  TEXT,
    ikon            TEXT               -- sayfa ikonlarının parmak izleri, boşlukla ayrılmış
);
-- CT kaydında kaldığımız yer: program yeniden açılınca aradaki sertifikalar kaybolmasın.
CREATE TABLE IF NOT EXISTS konum (kayit TEXT PRIMARY KEY, karo INTEGER NOT NULL);
-- Her parçanın (CT okuyucuları, takip) en son ne zaman çalıştığı; çökeni fark etmek için.
CREATE TABLE IF NOT EXISTS nabiz (parca TEXT PRIMARY KEY, zaman TEXT NOT NULL, geride INTEGER);
"""
SESSIZLIK = timedelta(minutes=10)  # CT okuyucusu ya da ziyaretçi bu kadar sessizse sorun var
TAKIP_SESSIZLIGI = timedelta(hours=3)  # takip saatte bir döner, bir turu uzun sürebilir
COK_GERIDE = 2_000_000  # sertifika; CT okuyucusu yaklaşık 2 saatten fazla geride
# Sonradan eklenen sütunlar; eski veritabanında yoksa eklenir.
YENI_SUTUNLAR = {
    "deneme": "INTEGER NOT NULL DEFAULT 0",
    "liste_zamani": "TEXT", "son_kontrol": "TEXT", "kapanma": "TEXT", "kapanma_nedeni": "TEXT",
    "ikon": "TEXT",
}


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def baglan():
    """Her iş parçacığı kendi bağlantısını açmalı; SQLite bağlantısı paylaşılmaz."""
    db = sqlite3.connect(DOSYA, timeout=10)
    db.row_factory = sqlite3.Row  # sütunlara adıyla erişmek için
    db.executescript(SEMA)
    var = {s["name"] for s in db.execute("PRAGMA table_info(supheliler)")}
    for ad, tur in YENI_SUTUNLAR.items():
        if ad not in var:
            db.execute(f"ALTER TABLE supheliler ADD COLUMN {ad} {tur}")
    return db


def konum_oku(db, kayit_adresi):
    satir = db.execute("SELECT karo FROM konum WHERE kayit = ?", (kayit_adresi,)).fetchone()
    return satir["karo"] if satir else None


def konum_yaz(db, kayit_adresi, karo):
    db.execute("INSERT OR REPLACE INTO konum (kayit, karo) VALUES (?, ?)", (kayit_adresi, karo))
    db.commit()


def nabiz_yaz(db, parca, geride=None):
    db.execute("INSERT OR REPLACE INTO nabiz (parca, zaman, geride) VALUES (?, ?, ?)", (parca, simdi(), geride))
    db.commit()


def saglik_sorunlari(db, simdi_=None):
    """(anahtar, açıklama) çiftleri; her şey yolundaysa boş liste. Anahtar sabit kalır,
    açıklamadaki dakika değişse de aynı sorun iki kez bildirilmez."""
    simdi_ = simdi_ or datetime.now()
    sorunlar = []
    for n in db.execute("SELECT * FROM nabiz ORDER BY parca"):
        sessiz = simdi_ - datetime.fromisoformat(n["zaman"])
        if n["parca"].startswith("ct:") and sessiz > SESSIZLIK:
            sorunlar.append((n["parca"], f"{n['parca'][3:]} {int(sessiz.total_seconds() // 60)} dakikadır sertifika okumuyor"))
        elif n["parca"].startswith("ct:") and (n["geride"] or 0) > COK_GERIDE:
            sorunlar.append((n["parca"] + ":geride", f"{n['parca'][3:]} {n['geride']:,} sertifika geride".replace(",", ".")))
        elif n["parca"] == "takip" and sessiz > TAKIP_SESSIZLIGI:
            sorunlar.append(("takip", f"takip {int(sessiz.total_seconds() // 3600)} saattir çalışmadı"))
    bekleyen = db.execute("SELECT COUNT(*) FROM supheliler WHERE ziyaret_zamani IS NULL").fetchone()[0]
    son = db.execute("SELECT MAX(ziyaret_zamani) FROM supheliler").fetchone()[0]
    if bekleyen and son and simdi_ - datetime.fromisoformat(son) > SESSIZLIK:
        sorunlar.append(("ziyaretci", f"ziyaretçi durmuş: {bekleyen} site sırada bekliyor"))
    return sorunlar


def ekle(db, alan, puan, marka, neden):
    """Yeni şüpheliyi yazar. Daha önce kayıtlıysa dokunmaz ve False döndürür."""
    imlec = db.execute(
        "INSERT OR IGNORE INTO supheliler (alan, puan, marka, neden, gorulme) VALUES (?, ?, ?, ?, ?)",
        (alan, puan, marka, neden, simdi()),
    )
    db.commit()
    return imlec.rowcount == 1


def siradaki(db):
    """Sıradaki ziyareti döndürür, yoksa None. Önce hiç ziyaret edilmemişler (yüksek puan önce),
    sonra açılmayıp tekrar denenme zamanı gelenler, sonra bir gün önce boş/park çıkanlar."""
    esik = (datetime.now() - TEKRAR_ARALIGI).isoformat(timespec="seconds")
    gun_once = (datetime.now() - BEKLEYEN_ARALIGI).isoformat(timespec="seconds")
    return db.execute(
        """SELECT * FROM supheliler
           WHERE ziyaret_zamani IS NULL
              OR (sinif = 'acilmadi' AND deneme < ? AND ziyaret_zamani < ?)
              OR (sinif IN ('bos', 'park') AND deneme < 2 AND ziyaret_zamani < ?)
           ORDER BY ziyaret_zamani IS NOT NULL, puan DESC, gorulme LIMIT 1""",
        (EN_FAZLA_DENEME, esik, gun_once),
    ).fetchone()


def ziyarete_basla(db, alan):
    """Ziyaretten ÖNCE çağrılır: denemeyi sayar ve satırı 'açılmadı' diye işaretler.
    Tarayıcı bu sitede takılıp ziyaret hiç bitmezse kuyruk aynı siteye takılı kalmaz;
    site 1 saat sonra yeniden denenir. Ziyaret biterse ziyaret_yaz() bunun üstüne yazar."""
    neden = "ziyaret yarıda kaldı (tarayıcı takıldı)"
    db.execute(
        """UPDATE supheliler SET ziyaret_zamani = ?, sinif = 'acilmadi', hata = ?, gerekce = ?,
           deneme = deneme + 1 WHERE alan = ?""",
        (simdi(), neden, neden, alan),
    )
    db.commit()


def ziyaret_yaz(db, alan, sonuc):
    """Ziyaret sonucunu (sütun adı -> değer sözlüğü) satıra işler."""
    sonuc = {"ziyaret_zamani": simdi(), **sonuc}
    sutunlar = ", ".join(f"{ad} = ?" for ad in sonuc)
    db.execute(f"UPDATE supheliler SET {sutunlar} WHERE alan = ?", (*sonuc.values(), alan))
    db.commit()
