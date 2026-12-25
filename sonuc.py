"""Olta'nın sonuçları: README'deki sayılar buradan çıkar.

Çalıştırma:  python3 sonuc.py
Ne kadar şüpheli görüldü, kaçı gerçek oltalama çıktı, Başkanlık listesiyle ne kadar örtüştü,
Olta listeden kaç saat önce ya da sonra gördü.
"""

import kayit
from siniflandir import ELLE
from takip import LISTE_NEDENI


def olcum(db):
    """Sonuçları sözlük olarak döndürür."""
    def tek(sql, *p):
        return db.execute(sql, p).fetchone()[0]

    ct = "neden != ?"  # Olta'nın CT kayıtlarından kendisi bulduğu satırlar
    o = {
        "baslangic": tek("SELECT min(gorulme) FROM supheliler"),
        "bitis": tek("SELECT max(gorulme) FROM supheliler"),
        "ct_supheli": tek(f"SELECT count(*) FROM supheliler WHERE {ct}", LISTE_NEDENI),
        "siniflar": db.execute(
            f"SELECT sinif, count(*) FROM supheliler WHERE {ct} AND sinif IS NOT NULL GROUP BY sinif ORDER BY 2 DESC",
            (LISTE_NEDENI,)).fetchall(),
        "elle_duzeltilen": tek("SELECT count(*) FROM supheliler WHERE gerekce LIKE ?", ELLE + "%"),
        "oltalama": db.execute(
            f"""SELECT alan, marka, gorulme, liste_zamani, kapanma FROM supheliler
                WHERE sinif = 'oltalama' AND {ct} ORDER BY gorulme""", (LISTE_NEDENI,)).fetchall(),
        "liste_toplam": tek("SELECT count(*) FROM supheliler WHERE liste_zamani IS NOT NULL"),
    }
    # Başkanlık listesine girmiş ve Olta'nın CT'den kendisi de gördüğü siteler: kim önce gördü?
    # Listeye Olta çalışmaya başlamadan girmiş olanlar karşılaştırmaya girmez.
    o["ortak"] = db.execute(
        f"""SELECT alan, round((julianday(liste_zamani) - julianday(gorulme)) * 24, 1) FROM supheliler
            WHERE liste_zamani IS NOT NULL AND {ct} AND liste_zamani >= ? ORDER BY 2 DESC""",
        (LISTE_NEDENI, o["baslangic"])).fetchall()
    return o


def kayit_saat(once, sonra):
    from datetime import datetime
    return round((datetime.fromisoformat(sonra) - datetime.fromisoformat(once)).total_seconds() / 3600, 1)


def yaz(o):
    print(f"Dönem: {o['baslangic'][:10]} – {o['bitis'][:10]}")
    print(f"Olta'nın CT kayıtlarından bulduğu şüpheli alan adı: {o['ct_supheli']}")
    print("Sınıflar: " + ", ".join(f"{s} {n}" for s, n in o["siniflar"]))
    print(f"Elle incelenip düzeltilen karar: {o['elle_duzeltilen']}")
    print(f"\nGerçek oltalama ({len(o['oltalama'])}):")
    for alan, marka, gorulme, liste, kapanma in o["oltalama"]:
        durum = f"kapandı {kapanma[:16]}" if kapanma else "açık"
        listede = f"Başkanlık listesinde {liste[:16]}" if liste else "Başkanlık listesinde yok"
        if liste and liste > gorulme:
            listede += f" (Olta {kayit_saat(gorulme, liste)} sa önce gördü)"
        print(f"  {alan} ({marka}) — görüldü {gorulme[:16]}, {listede}, {durum}")
    once = [s for _, s in o["ortak"] if s > 0]
    print(f"\nBaşkanlık listesine giren Türk markası sitesi: {o['liste_toplam']}")
    print(f"Bunlardan Olta'nın CT'de kendisi de gördüğü: {len(o['ortak'])}, "
          f"listeden önce gördüğü: {len(once)}"
          + (f" ({', '.join(f'{s} sa' for s in once)} önce)" if once else ""))


if __name__ == "__main__":
    yaz(olcum(kayit.baglan()))
