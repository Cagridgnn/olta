"""Olta, 5. aşama: yakalananları gösteren canlı panel.

Çalıştırma:  python3 panel.py   sonra tarayıcıda http://127.0.0.1:8000

olta.py ile ayrı programdır; ikisi yalnızca veritabanı (olta.db) üzerinden konuşur.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import kayit

# Varsayılan: yalnızca bu bilgisayardan erişilir. Sunucuda dışarı açmak için
# OLTA_PANEL_ADRES=0.0.0.0 verilir (bkz. kurulum/olta-panel.service).
ADRES = (os.environ.get("OLTA_PANEL_ADRES", "127.0.0.1"), 8000)
KLASOR = Path("kanit")


def sorgula(filtre):
    """Filtreye uyan son 200 kaydı ve sınıf başına sayıları döndürür."""
    kosullar, degerler = [], []
    # Değerleri SQL metnine yapıştırmıyoruz, ? ile veriyoruz: SQL enjeksiyonuna karşı.
    if filtre.get("sinif"):
        kosullar.append("sinif = ?")
        degerler.append(filtre["sinif"][0])
    if filtre.get("marka"):
        kosullar.append("marka = ?")
        degerler.append(filtre["marka"][0])
    if filtre.get("min_puan", [""])[0].isdigit():
        kosullar.append("puan >= ?")
        degerler.append(int(filtre["min_puan"][0]))
    if filtre.get("ara"):
        kosullar.append("alan LIKE ?")
        degerler.append(f"%{filtre['ara'][0]}%")
    nerede = "WHERE " + " AND ".join(kosullar) if kosullar else ""

    db = kayit.baglan()
    try:
        satirlar = db.execute(
            f"SELECT * FROM supheliler {nerede} ORDER BY gorulme DESC LIMIT 200", degerler
        ).fetchall()
        sayilar = db.execute(
            "SELECT COALESCE(sinif, 'bekliyor') AS sinif, COUNT(*) AS adet FROM supheliler GROUP BY 1"
        ).fetchall()
        markalar = db.execute("SELECT DISTINCT marka FROM supheliler ORDER BY marka").fetchall()
        saglik = [aciklama for _, aciklama in kayit.saglik_sorunlari(db)]
        okuyucu = db.execute("SELECT COUNT(*) FROM nabiz WHERE parca LIKE 'ct:%'").fetchone()[0]
    finally:
        db.close()
    return {
        "satirlar": [dict(s) for s in satirlar],
        "sayilar": {s["sinif"]: s["adet"] for s in sayilar},
        "markalar": [m["marka"] for m in markalar],
        "saglik": saglik,
        "okuyucu": okuyucu,
    }


class Panel(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            self.gonder("text/html; charset=utf-8", Path("panel.html").read_bytes())
        elif url.path == "/api/supheliler":
            govde = json.dumps(sorgula(parse_qs(url.query)), ensure_ascii=False)
            self.gonder("application/json; charset=utf-8", govde.encode("utf-8"))
        elif url.path.startswith("/kanit/"):
            # .name yalnızca dosya adını alır; /kanit/../../gizli gibi yollar klasörden çıkamaz.
            # Yalnızca ekran görüntüsü veririz: kayıtlı HTML oltalama sayfasının kendisi,
            # onu tarayıcıya geri sunmak kodunu burada çalıştırmak olur.
            dosya = KLASOR / Path(url.path).name
            if dosya.suffix == ".png" and dosya.is_file():
                self.gonder("image/png", dosya.read_bytes())
            else:
                self.send_error(404)
        else:
            self.send_error(404)

    def gonder(self, tur, govde):
        self.send_response(200)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def log_message(self, *_):  # her isteği terminale yazmasın
        pass


if __name__ == "__main__":
    print(f"Panel: http://{ADRES[0]}:{ADRES[1]}")
    try:
        ThreadingHTTPServer(ADRES, Panel).serve_forever()
    except KeyboardInterrupt:
        pass
