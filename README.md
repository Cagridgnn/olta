# Olta

Türk markalarını (e-Devlet, bankalar, PTT, kargo firmaları) taklit eden yeni alan adlarını,
HTTPS sertifikası aldıkları anda yakalayan sistem.

Sahte bir site HTTPS açmak için sertifika almak zorunda, her sertifika da herkese açık
Sertifika Şeffaflığı (CT) kayıtlarına düşüyor. Olta bu kaydı canlı okur, alan adlarını
markalara benzerliğine göre puanlar, şüpheli siteyi bir ziyaretçi gibi açıp ekran
görüntüsünü alır, sayfayı sınıflandırır ve hepsini canlı bir panelde gösterir.

![Olta paneli: oltalama filtresi, garantibbva.app ve trendyol.org.tr ayrıntıları](docs/demo.gif)

## Bulgular

18-22 Aralık 2026 arasında bir MacBook'ta çalışarak 50 milyondan fazla sertifika taradı ve
1000'i aşkın şüpheli alan adı yakaladı. Öne çıkanlar:

**`garantibbva.app`: gerçek bir oltalama sayfası.** 20 Aralık 06:54'te, alan adına sertifika
çıkarıldığı anda yakalandı ve 4 saniye sonra ziyaret edildi. Sayfa Garanti BBVA internet
şubesini taklit edip müşteri numarası ve şifre istiyor; kaynak kodu girilenleri `akbank-state`
adlı bir Firebase veritabanına gönderiyor, yani aynı kit Akbank'a karşı da hazırlanmış.
22 Aralık'ta Siber Güvenlik Başkanlığı'na (eski USOM) ihbar edildi.

![garantibbva.app oltalama sayfası](docs/garantibbva-oltalama.png)

**`trendyol.org.tr`: marka adı korsanlığı.** Alan adı alınıp 600.000 TL'ye satışa çıkarılmış.

![trendyol.org.tr satış sayfası](docs/trendyol-org-tr.png)

Yanlış alarmlardan çıkan dersler, ikisi de koda test olarak girdi:

- `ptt.seguridadtexasltda.com` "oltalama" sayıldı; oysa İspanyolca bir telsiz konsoluydu,
  PTT burada *push-to-talk* demek. Artık Türkçe işaret olmayan sayfada PTT marka sayılmıyor.
- `trendyol-...-kugu-kolye-...pages.dev` birebir bir Trendyol ürün sayfası kopyasıydı ama
  "zararsız" sayıldı: marka adı görünen yazıda değil, meta etiketinde ve iframe içindeydi.
  (Sonradan anlaşıldı ki sevgiliye sürpriz hazırlayan bir şakaymış.) Artık meta etiketleri,
  logo `alt` yazıları ve iframe içerikleri de okunuyor.

Hâlâ açık kalan zayıflık: "marka adı + giriş formu = oltalama" kuralı, markayla meşru iş
yapan siteleri de yakalıyor. 22 Aralık'taki dört "oltalama" adayının dördü de elle
bakınca yanlış alarm çıktı: `garantibank.eu` Garanti BBVA International'ın gerçek sitesi,
`edevlet1.net` e-Devlet logolu bir rehber blogu, `sahibinden.egehanteknoloji.com` bir
mağazanın kendi paneli ("Sahibinden parolanı burada kullanma" diye uyarıyor),
`trendyol.evomar.ro` Romanyalı bir satıcının sipariş paneli. Kural bu yüzden
"oltalama" sınıfını yalnızca elle bakılacak aday listesi olarak görmeli; kesin karar
için alan adının sahibine (WHOIS, gerçek markanın alan adları listesi) bakmak gerekir.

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

Doğrulanmış oltalama siteleri Siber Güvenlik Başkanlığı'na (eski USOM) ihbar edilebilir:
[siberguvenlik.gov.tr/ihbar](https://siberguvenlik.gov.tr/ihbar) ya da ekran görüntüsüyle
birlikte ihbar@siberguvenlik.gov.tr. Olta bunu otomatik yapmaz: yanlış bir ihbar masum bir
siteyi engelletebilir, bu yüzden bildirim insan onayından sonra elle yapılır.
Yakalanan sitelerin veritabanlarına ya da panellerine hiçbir zaman girilmez.
