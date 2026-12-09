"""Olta, 3. aşama: şüpheli alan adlarını ve toplanan kanıtı SQLite'ta tutar.

Veritabanı aynı zamanda iş kuyruğu: dinleyici satır ekler, ziyaretçi
ziyaret_zamani boş olanları sırayla alır. Program kapanıp açılsa da kuyruk kaybolmaz.
"""

import sqlite3
from datetime import datetime

DOSYA = "olta.db"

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
    gerekce         TEXT
)
"""


def simdi():
    return datetime.now().isoformat(timespec="seconds")


def baglan():
    """Her iş parçacığı kendi bağlantısını açmalı; SQLite bağlantısı paylaşılmaz."""
    db = sqlite3.connect(DOSYA, timeout=10)
    db.row_factory = sqlite3.Row  # sütunlara adıyla erişmek için
    db.execute(SEMA)
    return db


def ekle(db, alan, puan, marka, neden):
    """Yeni şüpheliyi yazar. Daha önce kayıtlıysa dokunmaz ve False döndürür."""
    imlec = db.execute(
        "INSERT OR IGNORE INTO supheliler (alan, puan, marka, neden, gorulme) VALUES (?, ?, ?, ?, ?)",
        (alan, puan, marka, neden, simdi()),
    )
    db.commit()
    return imlec.rowcount == 1


def siradaki(db):
    """Ziyaret bekleyenlerden en yüksek puanlıyı döndürür, yoksa None."""
    return db.execute(
        "SELECT * FROM supheliler WHERE ziyaret_zamani IS NULL ORDER BY puan DESC, gorulme LIMIT 1"
    ).fetchone()


def ziyaret_yaz(db, alan, sonuc):
    """Ziyaret sonucunu (sütun adı -> değer sözlüğü) satıra işler."""
    sonuc = {"ziyaret_zamani": simdi(), **sonuc}
    sutunlar = ", ".join(f"{ad} = ?" for ad in sonuc)
    db.execute(f"UPDATE supheliler SET {sutunlar} WHERE alan = ?", (*sonuc.values(), alan))
    db.commit()
