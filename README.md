# Olta

Türk markalarını (e-Devlet, bankalar, PTT, kargo firmaları) taklit eden yeni alan adlarını,
HTTPS sertifikası aldıkları anda yakalayan sistem.

Sahte bir site HTTPS açmak için sertifika almak zorunda, her sertifika da herkese açık
Sertifika Şeffaflığı (CT) kayıtlarına düşüyor. Olta bu kaydı canlı okur, alan adlarını
markalara benzerliğine göre puanlar, şüpheli siteyi bir ziyaretçi gibi açıp ekran
görüntüsünü alır, sayfayı sınıflandırır ve hepsini canlı bir panelde gösterir.

## Nasıl çalışır

```
CT kaydı ──> olta.py ──> benzerlik.py ──> olta.db ──> ziyaret.py ──> siniflandir.py
(Sycamore,       dinle       puanla         kuyruk       ekran görüntüsü    sınıf ver
Plumbersarms)                                 │
                                              └──> panel.py ──> tarayıcı
```

| Dosya | İşi |
|---|---|
| `olta.py` | İki CT kaydını 256'lık karolar halinde okur, sertifikadan alan adlarını çıkarır |
| `benzerlik.py` | Alan adına 0-100 puan verir: harf değiştirme, yem kelimesi, yanlış yazım |
| `kayit.py` | SQLite tablosu; hem kayıt hem ziyaret kuyruğu, açılmayan siteyi 1 saat sonra tekrar dener |
| `ziyaret.py` | Siteyi temiz bir tarayıcı oturumunda açar, ekran görüntüsü ve HTML'i saklar |
| `siniflandir.py` | Sayfayı kurallarla sınıflandırır: oltalama, park, gerçek site, zararsız... |
| `panel.py`, `panel.html` | Filtrelenebilen canlı panel |

## Çalıştırma

Gerekenler: Python 3.12+, [uv](https://docs.astral.sh/uv/), macOS'ta Google Chrome.

```bash
uv sync
uv run olta.py        # dinleyici ve ziyaretçi
python3 panel.py      # ayrı terminalde; http://localhost:8000
python3 -m unittest   # testler
```

Sunucuya kurulum: [kurulum/KURULUM.md](kurulum/KURULUM.md).

## Sınırlar ve etik

- Yalnızca herkese açık kayıtları okur ve siteleri sıradan bir ziyaretçi gibi açar.
  Hiçbir şeye tıklamaz, form doldurmaz, giriş denemez, dosya indirmez.
- İki CT kaydını dinler (Let's Encrypt Sycamore, Google Plumbersarms); bütün sertifikaları görmez.
- Sınıflandırma kural tabanlıdır ve yalnızca HTML'e bakar; logo benzerliğini görmez.
- "Oltalama" etiketi bir tahmindir, kesin hüküm değildir. Bir siteyi bildirmeden önce
  ekran görüntüsüne insan gözüyle bakılmalıdır.

## Bildirim

Doğrulanmış oltalama siteleri USOM'a (Ulusal Siber Olaylara Müdahale Merkezi) ihbar
edilebilir. Olta bunu otomatik yapmaz: yanlış bir ihbar masum bir siteyi engelletebilir,
bu yüzden bildirim insan onayından sonra elle yapılır.
