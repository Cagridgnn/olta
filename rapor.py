"""Olta, 7. aşama: bir oltalama sitesi için ihbara hazır rapor çıkarır.

Siteyi kim barındırıyor, alan adını kim satmış, ikisinin kötüye kullanım (abuse) adresleri ne?
İhbarı doğrudan barındırma firmasına ve kayıt firmasına yapmak en hızlı kapatma yoludur;
cevaplarındaki takip numarası da "bizim ihbarımızla kapandı" demenin tek kanıtıdır.

Çalıştırma:  python3 rapor.py garantibbva.app      -> kanit/rapor-garantibbva.app.md
Rapor yalnızca yazılır; hiçbir yere gönderilmez. İhbarı insan okuyup kendisi yapar.
"""

import json
import sys
from pathlib import Path
from urllib.parse import quote

import kayit
from siniflandir import kayitli_ad
from takip import getir


def rdap(yol):
    """rdap.org, sorguyu doğru kayıt kurumuna (Verisign, RIPE, ARIN...) yönlendirir."""
    try:
        return json.loads(getir(f"https://rdap.org/{yol}", en_fazla=1_000_000))
    except (OSError, ValueError):
        return {}


def vcard(varlik, alan):
    for oge in (varlik.get("vcardArray") or [None, []])[1]:
        if oge[0] == alan:
            return oge[3]
    return None


def rol(veri, aranan):
    """RDAP'ta istenen roldeki varlığı (registrar, abuse...) iç içe varlıklar dahil bulur."""
    for varlik in veri.get("entities", []):
        if aranan in varlik.get("roles", []):
            return varlik
        ic = rol(varlik, aranan)
        if ic:
            return ic
    return None


def ozet(veri):
    """RDAP cevabından (ad, kötüye kullanım e-postası, kayıt tarihi) çıkarır."""
    sahip = rol(veri, "registrar") or rol(veri, "registrant") or {}
    ad = vcard(sahip, "fn") or veri.get("name") or veri.get("handle")
    abuse = rol(veri, "abuse") or {}
    eposta = vcard(abuse, "email")
    tarih = next((o["eventDate"][:10] for o in veri.get("events", []) if o.get("eventAction") == "registration"), None)
    return ad, eposta, tarih


def rapor(alan):
    db = kayit.baglan()
    satir = db.execute("SELECT * FROM supheliler WHERE alan = ?", (alan,)).fetchone()
    if satir is None:
        sys.exit(f"{alan} veritabanında yok")
    try:
        dns = json.loads(getir(f"https://dns.google/resolve?name={quote(alan)}&type=A"))
        ipler = [c["data"] for c in dns.get("Answer", []) if c.get("type") == 1]
    except (OSError, ValueError):
        ipler = []
    kayitci, kayitci_abuse, kayit_tarihi = ozet(rdap(f"domain/{quote(kayitli_ad(alan))}"))
    ag, ag_abuse = (ozet(rdap(f"ip/{ipler[0]}"))[:2] if ipler else (None, None))

    def yaz(deger):
        return deger or "bulunamadı"

    satirlar = [
        f"# Oltalama raporu: {alan}",
        "",
        f"- Olta'nın gördüğü an (sertifika): {satir['gorulme'].replace('T', ' ')}",
        f"- Ziyaret: {(satir['ziyaret_zamani'] or '-').replace('T', ' ')}, HTTP {satir['http_durumu']}",
        f"- Sayfa başlığı: {satir['baslik']}",
        f"- Sınıf: {satir['sinif']} ({satir['gerekce']})",
        f"- Ekran görüntüsü: {satir['ekran_goruntusu']}",
        f"- Kapanma: {(satir['kapanma'] or 'hâlâ açık').replace('T', ' ')} {satir['kapanma_nedeni'] or ''}".rstrip(),
        "",
        "## Kim sorumlu",
        "",
        f"- IP: {', '.join(ipler) or 'yok (alan adı çözülmüyor)'}",
        f"- Barındıran ağ: {yaz(ag)}, kötüye kullanım: {yaz(ag_abuse)}",
        f"- Kayıt firması: {yaz(kayitci)}, kötüye kullanım: {yaz(kayitci_abuse)}",
        f"- Alan adının kayıt tarihi: {yaz(kayit_tarihi)}",
        "",
        "## Nereye ihbar edilir",
        "",
        "1. Barındıran ağın ve kayıt firmasının kötüye kullanım adresleri (yukarıda). Cloudflare ise:"
        " https://abuse.cloudflare.com/phishing",
        "2. Siber Güvenlik Başkanlığı: https://siberguvenlik.gov.tr/ihbar ya da ihbar@siberguvenlik.gov.tr",
        "3. Google Safe Browsing: https://safebrowsing.google.com/safebrowsing/report_phish/",
        f"4. Taklit edilen marka ({satir['marka']}) kendi güvenlik ekibine.",
        "",
        "## İhbar metni (İngilizce, barındırma/kayıt firması için)",
        "",
        f"The domain {alan} hosts a phishing page impersonating {satir['marka']} (Turkey)."
        f" It was observed on {satir['gorulme'][:10]} via Certificate Transparency and visited once as a"
        " regular visitor; the page asks for login credentials. A screenshot is attached."
        " No data was submitted to the page. Please take the content down.",
    ]
    hedef = Path("kanit") / f"rapor-{alan}.md"
    hedef.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    print("\n".join(satirlar))
    print(f"\n-> {hedef}")


if __name__ == "__main__":
    for ad in sys.argv[1:]:
        rapor(ad)
