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
    kapanma_nedeni  TEXT
);
-- CT kaydında kaldığımız yer: program yeniden açılınca aradaki sertifikalar kaybolmasın.
CREATE TABLE IF NOT EXISTS konum (kayit TEXT PRIMARY KEY, karo INTEGER NOT NULL);
"""
# Sonradan eklenen sütunlar; eski veritabanında yoksa eklenir.
YENI_SUTUNLAR = {
    "deneme": "INTEGER NOT NULL DEFAULT 0",
    "liste_zamani": "TEXT", "son_kontrol": "TEXT", "kapanma": "TEXT", "kapanma_nedeni": "TEXT",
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
