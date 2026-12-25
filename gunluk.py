"""Bir marka için günlük rapor: son N günde o markayı taklit eden yeni alan adları.

Çalıştırma:  python3 gunluk.py Akbank          -> kanit/gunluk-akbank-2026-12-25.md (son 1 gün)
             python3 gunluk.py Akbank --gun 7  -> son 7 gün
Rapor yalnızca alan adlarını, Olta'nın kararını ve sitenin durumunu içerir; sayfa içeriği ya da
kurbanlara ait hiçbir veri yoktur.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

import kayit
from benzerlik import MARKALAR
from takip import LISTE_NEDENI

ONCELIKLI = ("oltalama", "marka_taklidi", "giris_formu")
ACIKLAMA = {
    "oltalama": "Kendini marka olarak tanıtıyor ve parola/kart gibi bilgi istiyor",
    "marka_taklidi": "Marka adı ya da logosu var, henüz bilgi isteyen form yok",
    "giris_formu": "Giriş formu var, marka adı geçiyor ama kendini marka olarak tanıtmıyor",
}


def satirlar(db, marka, gun):
    sinir = (datetime.now() - timedelta(days=gun)).isoformat(timespec="seconds")
    return db.execute(
        """SELECT alan, puan, neden, gorulme, sinif, gerekce, liste_zamani, kapanma FROM supheliler
           WHERE marka = ? AND gorulme >= ? AND neden != ? ORDER BY puan DESC, gorulme""",
        (marka, sinir, LISTE_NEDENI)).fetchall()


def rapor(marka, rows, gun, bugun):
    # Tek harf farklı adlar (abank, aybank) çoğu zaman başka bir kurumun gerçek sitesi:
    # oltalama değilse ayrı listeye, yoksa rapor gürültüye boğulur.
    # Yem kelimesi (kart, şube, ödeme) olan yanlış yazımlar kalır: sube-akbnk.click gibi.
    benzer = [r for r in rows if r["sinif"] not in ("oltalama", "zararsiz", "gercek_site")
              and r["neden"].startswith("yanlış yazım") and "yem kelimesi" not in r["neden"]]
    oncelikli = [r for r in rows if r["sinif"] in ONCELIKLI and r not in benzer]
    oncelikli.sort(key=lambda r: ONCELIKLI.index(r["sinif"]))
    izlenen = [r for r in rows if r["sinif"] not in (*ONCELIKLI, "zararsiz", "gercek_site") and r not in benzer]
    elenen = len(rows) - len(oncelikli) - len(izlenen) - len(benzer)
    donem = "son 24 saat" if gun == 1 else f"son {gun} gün"

    y = [f"# {marka}: marka taklidi raporu ({bugun}, {donem})", "",
         "Kaynak: Sertifika Şeffaflığı (CT) kayıtları. Her alan adı HTTPS sertifikası aldığı anda",
         "görüldü ve bir ziyaretçi gibi bir kez açılıp sınıflandırıldı. Rapor yalnızca alan adlarını",
         "içerir; hiçbir forma bilgi girilmedi.", "",
         f"- Yeni şüpheli alan adı: **{len(rows)}**",
         f"- Önce bakılması gereken: **{len(oncelikli)}**",
         f"- İzlenen (henüz açılmadı, boş ya da park): {len(izlenen)}",
         f"- Benzer adlı başka kurum (düşük güven): {len(benzer)}",
         f"- Elenen (zararsız ya da {marka}'ın kendi sitesi): {elenen}", ""]

    y += ["## Önce bakılması gerekenler", ""]
    if oncelikli:
        y += ["| Alan adı | Görüldü | Olta'nın kararı | Durum |", "|---|---|---|---|"]
        for r in oncelikli:
            durum = f"kapandı {r['kapanma'][:16].replace('T', ' ')}" if r["kapanma"] else "açık"
            if r["liste_zamani"]:
                durum += ", Başkanlık listesinde"
            y.append(f"| `{r['alan']}` | {r['gorulme'][:16].replace('T', ' ')} | "
                     f"{ACIKLAMA[r['sinif']]} | {durum} |")
    else:
        y.append("Bu dönemde yok.")

    y += ["", "## İzlenenler", "",
          "Bu adresler henüz içerik göstermiyor; oltalama kitleri çoğu zaman alan adı alındıktan",
          "saatler ya da günler sonra kuruluyor. Olta bunları yeniden ziyaret ediyor.", ""]
    y += [f"- `{r['alan']}` ({r['sinif']}, {r['gorulme'][:10]}): {r['neden']}" for r in izlenen[:30]] or ["Yok."]
    if len(izlenen) > 30:
        y.append(f"- ... ve {len(izlenen) - 30} adres daha")
    if benzer:
        y += ["", "## Benzer adlı başka kurumlar (düşük güven)", "",
              f"Adı {marka}'tan bir-iki harf farklı siteler. Çoğu başka bir kurumun kendi sitesi;",
              "listede yalnızca bilgi için duruyor.", "",
              ", ".join(f"`{r['alan']}`" for r in benzer)]
    return "\n".join(y) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in MARKALAR:
        sys.exit("Kullanım: python3 gunluk.py <marka> [--gun N]\nMarkalar: " + ", ".join(MARKALAR))
    marka = sys.argv[1]
    gun = int(sys.argv[sys.argv.index("--gun") + 1]) if "--gun" in sys.argv else 1
    bugun = datetime.now().strftime("%Y-%m-%d")
    dosya = Path("kanit") / f"gunluk-{marka.lower().replace(' ', '-')}-{bugun}.md"
    dosya.write_text(rapor(marka, satirlar(kayit.baglan(), marka, gun), gun, bugun), encoding="utf-8")
    print(f"-> {dosya}")
