# Olta

Türk markalarını (e-Devlet, bankalar, PTT, kargo firmaları) taklit eden yeni alan adlarını,
HTTPS sertifikası aldıkları anda yakalayan sistem.

Sahte bir site HTTPS açmak için sertifika almak zorunda, her sertifika da herkese açık
Sertifika Şeffaflığı (CT) kayıtlarına düşüyor. Olta bu kaydı canlı okur, alan adlarını
markalara benzerliğine göre puanlar, şüpheli siteyi bir ziyaretçi gibi açıp ekran
görüntüsünü alır, sayfayı sınıflandırır ve hepsini canlı bir panelde gösterir.

![Olta paneli: oltalama filtresi, garantibbva.app ve trendyol.org.tr ayrıntıları](docs/demo.gif)

## Bulgular

### Sonuçlar (9-25 Aralık 2026)

`python3 sonuc.py` bu sayıları veritabanından yeniden üretir.

- CT kayıtlarından **3034 şüpheli alan adı** yakalandı ve her biri ziyaret edildi.
- Bunlardan **4'ü gerçek, çalışan bir dolandırıcılık sayfası** çıktı; hepsi elle doğrulandı.
  `ptt.lopiy.com` dışındakiler barındırma firmasına, kayıt firmasına, Başkanlık'a ve Google
  Safe Browsing'e ihbar edildi:

  | Site | Taklit | Olta gördü | Başkanlık listesine girdi |
  |---|---|---|---|
  | `garantibbva.app` | Garanti BBVA internet şubesi | 20 Ara 06:54 | 2023'ten beri listede; 23 Ara'da kapandı |
  | `ptt.lopiy.com` | PTT Kargo girişi | 23 Ara 12:35 | listede yok |
  | `servis-yurtici-kargo.update-your-data.com` | Yurtiçi Kargo, sahte teslimat ücreti | 24 Ara 17:00 | 25 Ara 11:31 (**18,5 saat sonra**) |
  | `hepsiburada.wybot.vip` | Hepsiburada, sahte "görevli" iş ilanı | 24 Ara 17:18 | 25 Ara 11:30 (**18,2 saat sonra**) |

- Başkanlık listesine bu dönemde giren 77 Türk markası adresinden Olta'nın CT'de kendisi de
  gördüğü 8, listeden önce gördüğü 5 (0,4 ile 25,8 saat önce). Çoğunu göremiyor; nedenleri
  aşağıda. En büyüğü Mac'in uyuması: 24 Aralık akşamı kapak kapanınca Olta 18 saat durdu,
  CT kuyruğu 13 milyon sertifika geride kaldı. O arada çıkan `mhrsgovttr.sbs` (MHRS ve e-Devlet
  girişi taklidi) Olta'ya ancak Başkanlık listesinden geldi.
- Elle incelenip düzeltilen 14 karar var; her yanlış alarm türü bir teste dönüştü (aşağıda).

18-22 Aralık 2026 arasında bir MacBook'ta çalışarak 50 milyondan fazla sertifika taradı ve
1000'i aşkın şüpheli alan adı yakaladı. Öne çıkanlar:

**`garantibbva.app`: gerçek bir oltalama sayfası.** 20 Aralık 06:54'te, alan adına sertifika
çıkarıldığı anda yakalandı ve 4 saniye sonra ziyaret edildi. Sayfa Garanti BBVA internet
şubesini taklit edip müşteri numarası ve şifre istiyor; kaynak kodu girilenleri `akbank-state`
adlı bir Firebase veritabanına gönderiyor, yani aynı kit Akbank'a karşı da hazırlanmış.
22 Aralık'ta Siber Güvenlik Başkanlığı'na (eski USOM) ve Google Safe Browsing'e ihbar edildi.
23 Aralık'ta önce Cloudflare "Suspected Phishing" uyarısı koydu, aynı gün öğleden sonra alan
adının IP kaydı silindi ve site kapandı. Kapanmanın bizim ihbarımızdan mı geldiği bilinmiyor.
Alan adı 19 Aralık'ta Cloudflare üzerinden kaydedilmiş; ertesi sabah kit kuruldu, Olta
sertifikayı görüp 4 saniye sonra ziyaret etti. Aynı ad Başkanlık listesinde 2023'ten beri var:
büyük ihtimalle daha önce de oltalamada kullanılmış, süresi dolunca yeniden alınmış.

![garantibbva.app oltalama sayfası](docs/garantibbva-oltalama.png)

**`trendyol.org.tr`: marka adı korsanlığı.** Alan adı alınıp 600.000 TL'ye satışa çıkarılmış.

![trendyol.org.tr satış sayfası](docs/trendyol-org-tr.png)

Yanlış alarmlardan çıkan dersler, ikisi de koda test olarak girdi:

- `ptt.seguridadtexasltda.com` "oltalama" sayıldı; oysa İspanyolca bir telsiz konsoluydu,
  PTT burada *push-to-talk* demek. Artık sayfada kargo/gönderi gibi PTT'ye özgü bir kelime
  yoksa PTT marka sayılmıyor (Türkçe çeviri sunan `chat.ptt.live` yüzünden "Türkçe harf var mı"
  kontrolü yetmedi).
- `trendyol-...-kugu-kolye-...pages.dev` birebir bir Trendyol ürün sayfası kopyasıydı ama
  "zararsız" sayıldı: marka adı görünen yazıda değil, meta etiketinde ve iframe içindeydi.
  (Sonradan anlaşıldı ki sevgiliye sürpriz hazırlayan bir şakaymış.) Artık meta etiketleri,
  logo `alt` yazıları ve iframe içerikleri de okunuyor.

- "Marka adı + giriş formu = oltalama" kuralı, markayla meşru iş yapan siteleri de
  yakalıyordu: 22 Aralık'taki dört adayın dördü de elle bakınca yanlış alarm çıktı.
  `garantibank.eu` Garanti BBVA International'ın gerçek sitesi, `edevlet1.net` e-Devlet logolu
  bir rehber blogu (arama kutusu + yazıda "TC Kimlik" form sayılmıştı),
  `sahibinden.egehanteknoloji.com` bir mağazanın kendi paneli ("Sahibinden parolanı burada
  kullanma" diye uyarıyor), `trendyol.evomar.ro` Romanyalı bir satıcının sipariş paneli.
  Artık oltalama için sayfanın kendini marka olarak tanıtması (başlıkta, logoda), kendi alan
  adını söylememesi ve hassas bilginin form alanının kendisinde istenmesi gerekiyor. Sonuç:
  1500 sitede "oltalama" sayısı 15'ten 3'e indi (biri sonra elle zararsız işaretlendi),
  gerçek oltalama (garantibbva.app) hâlâ yakalanıyor. Elle verilen kararlar `python3 siniflandir.py elle <alan> <sınıf> "<neden>"`
  ile kaydediliyor ve yeniden sınıflandırmada korunuyor.

### Başkanlık listesiyle karşılaştırma

Olta işe yarıyor mu? Siber Güvenlik Başkanlığı'nın zararlı bağlantı listesi herkese açık bir
API'den okunabiliyor; 9-23 Aralık arasında listeye giren 75 Türk markası taklidini Olta'nın
kayıtlarıyla karşılaştırdık. Olta bunlardan yalnızca 2'sini görmüştü (ikisini de listeden
0,4 ve 1,9 saat önce). Kaçırmanın dört nedeni çıktı, hepsi düzeltildi ya da ölçülür hale geldi:

1. **Yeniden başlatınca kaldığı yeri unutuyordu.** Olta her açılışta "şu andan" başlıyordu;
   kapalı kaldığı saatlerin sertifikaları hiç okunmuyordu. Artık her CT kaydındaki konum
   veritabanına yazılıyor ve açılışta oradan devam ediliyor.
2. **Let's Encrypt sertifikaları iki kayda bölüştürüyor.** Sycamore ile Willow'un son
   karolarındaki adların ancak üçte ikisi ortaktı; artık Willow da dinleniyor. (Google'ın
   ParcelYard kaydı dinlenen PlumbersArms'ın %95 aynısı, ona gerek yok.)
3. **Puanlama boşlukları.** `trendyolinc.com`, `paparaborsa.com`, `sahibindenget...` gibi
   marka adıyla başlayan kelimeler 25 puanda kalıyordu. Marka adıyla başlayan kelime ve
   listede sık görülen yem kelimeleri (emekli, fırsat, kredi, ilan, sepet...) eklendi. 75
   adresten eşiği geçen sayısı 49'dan 59'a çıktı. 100 bin gerçek sertifikada yeni yanlış
   alarm çıkmadı.
4. **CT'nin göremediği adresler.** `sahibinden-get.mobilservis-35.sbs` gibi adresler
   `*.mobilservis-35.sbs` joker sertifikası kullanıyor: alt adres sertifikada hiç yazmıyor.
   `vercel.app`, `netlify.app`, `web.app` sitelerinin hepsi platformun tek ortak sertifikasını
   kullanıyor. Bunları CT ile yakalamanın yolu yok. Bu yüzden `takip.py` Başkanlık listesini
   saatte bir okuyup Türk markası geçen yeni adresleri kuyruğa ekliyor. Olta'nın zaten
   yakaladığı adreslere de listeye giriş zamanını yazıyor; panel "Olta X saat önce yakaladı"
   diye gösteriyor.

Hâlâ yakalanamayanlar: "garanti" kendi başına yaygın bir kelime (garantili, garanti servisi),
o yüzden `bireyselgarantifirsatlari.ph` gibi adlar puan almıyor.

### Ölçüp eklenenler ve ölçüp eklenmeyenler

- **Marka listesi** Başkanlık listesinde son 30 günde sık görülenlere göre genişletildi: QNB,
  Enpara, DenizBank, TEB, ING, Fibabanka, Vakıf Katılım, A101, MHRS, e-Nabız, HGS, Dolap,
  Yemeksepeti, n11. Her ekleme 100 bin gerçek sertifikada denendi; gürültü yapanlar ayıklandı
  (`hgs.com` başka bir şirket, "dolar" dolap'a bir harf uzak, "lego" letgo'ya; Letgo çıkarıldı).
- **Boş ve park sayfalarına bir gün sonra bir kez daha bakılıyor:** sertifika çoğu zaman kit
  kurulmadan alınıyor.
- **Mobil ziyaret eklenmedi.** Türk oltalama kitlerinin SMS ile yayıldığı, masaüstüne boş sayfa
  gösterdiği düşünülebilir. 60 "boş/zararsız" siteyi iPhone gibi yeniden açtık; hiçbiri farklı
  içerik göstermedi. Veri desteklemediği için eklemedik.
- **Site ikonu (favicon) karşılaştırması.** Kitler gerçek sitenin ikonunu çoğu zaman bayt bayt
  kopyalıyor; ikon, marka adı yalnızca resimde yazan sayfayı da ele veriyor. 28 markanın
  gerçek sitesinden 48 ikon parmak izi çıkarıldı (`ikonlar.json`, `uv run ziyaret.py --ikonlar`
  ile yenilenir). Papara, DenizBank, Dolap ve Yemeksepeti ikonlarını otomatik isteğe vermedi.
- **Kendi kendini izleme.** Hangi CT kaydının dinleneceği her 6 saatte Google'ın herkese açık
  kayıt listesinden seçiliyor; adresler elle yazılı olsaydı Nisan 2027'de yarıyıl değişince
  Olta hata vermeden körleşirdi. Bir CT okuyucusu 10 dakika sessiz kalır ya da 2 saatten fazla
  geride düşerse, ziyaretçi durursa ya da takip 3 saat çalışmazsa Mac bildirimi gelir ve
  panelin başlığı kırmızıya döner. Mac uyuyup uyanınca 10 dakika susar.

## Nasıl çalışır

```
CT kaydı ──> olta.py ──> benzerlik.py ──> olta.db ──> ziyaret.py ──> siniflandir.py
(Sycamore,       dinle       puanla         kuyruk       ekran görüntüsü    sınıf ver
Willow,                                       │ ▲
Plumbersarms)                                 │ └── takip.py: Başkanlık listesi, kapanma takibi
                                              └──> panel.py ──> tarayıcı
```

| Dosya | İşi |
|---|---|
| `olta.py` | CT kayıtlarını 256'lık karolar halinde okur, sertifikadan alan adlarını çıkarır; kaldığı yeri hatırlar, kendi sağlığını izler |
| `benzerlik.py` | Alan adına 0-100 puan verir: harf değiştirme, yem kelimesi, yanlış yazım |
| `kayit.py` | SQLite tablosu; hem kayıt hem ziyaret kuyruğu, açılmayan siteyi 1 saat sonra tekrar dener |
| `ziyaret.py` | Siteyi temiz bir tarayıcı oturumunda açar, ekran görüntüsü ve HTML'i saklar |
| `siniflandir.py` | Sayfayı kurallarla sınıflandırır: oltalama, park, gerçek site, zararsız... |
| `takip.py` | Oltalama sitelerinin ne zaman kapandığını izler, Başkanlık listesini okur |
| `gunluk.py` | Bir marka için günlük ya da haftalık taklit raporu (pilot raporu) |
| `sonuc.py` | README'deki sonuç sayılarını veritabanından çıkarır |
| `rapor.py` | İhbara hazır rapor: barındıran ağ, kayıt firması ve kötüye kullanım adresleri (RDAP) |
| `bildirim.py` | Oltalama yakalanınca, site kapanınca ya da bir parça durunca Mac bildirimi |
| `panel.py`, `panel.html` | Filtrelenebilen canlı panel |

## Çalıştırma

Gerekenler: Python 3.12+, [uv](https://docs.astral.sh/uv/), macOS'ta Google Chrome.

```bash
uv sync
uv run olta.py        # dinleyici ve ziyaretçi
python3 panel.py      # ayrı terminalde; http://localhost:8000
python3 -m unittest   # testler
uv run rapor.py alan.com                                   # ihbar raporu, kanit/ içine
uv run sonuc.py                                            # sonuç sayıları
uv run gunluk.py Akbank --gun 7                            # marka raporu, kanit/ içine
uv run siniflandir.py elle alan.com zararsiz "neden"       # elle karar
```

Sunucuya kurulum: [kurulum/KURULUM.md](kurulum/KURULUM.md).

## Sınırlar ve etik

- Yalnızca herkese açık kayıtları okur ve siteleri sıradan bir ziyaretçi gibi açar.
  Hiçbir şeye tıklamaz, form doldurmaz, giriş denemez, dosya indirmez.
- Üç CT kayıt ailesini dinler (Let's Encrypt Sycamore ve Willow, Google PlumbersArms; o an geçerli yarıyıllarıyla); bütün
  sertifikaları görmez. Joker sertifikalı alt adresleri ve ortak sertifikalı platformları
  (vercel.app, netlify.app) CT'den göremez; bunlar için Başkanlık listesine dayanır.
- Bilgisayar uyurken okuma durur; uyanınca geride kalanı okur, yani yakalama gecikir ama
  kaybolmaz.
- Kapanma takibi DNS'i Google'a sorar (okul/yurt ağları engelli sitelere sahte IP veriyor).
- Ziyaretler kendi IP adresinden yapılır; dolandırıcı ziyaretçinin IP'sini görür. Her ziyaret
  çerezsiz, ayrı bir tarayıcı oturumunda, indirmeler kapalı yapılır; kaydedilen HTML panelde
  hiç açılmaz, yalnızca ekran görüntüsü gösterilir. Daha temkinli kurulum için ziyaretçi ayrı
  bir makinede ya da VPN arkasında çalıştırılmalı.
- Sınıflandırma kural tabanlıdır ve yalnızca HTML'e bakar; logo benzerliğini görmez.
- "Oltalama" etiketi bir tahmindir, kesin hüküm değildir. Bir siteyi bildirmeden önce
  ekran görüntüsüne insan gözüyle bakılmalıdır.

## Bildirim

Doğrulanmış oltalama siteleri Siber Güvenlik Başkanlığı'na (eski USOM) ihbar edilebilir:
[siberguvenlik.gov.tr/ihbar](https://siberguvenlik.gov.tr/ihbar) ya da ekran görüntüsüyle
birlikte ihbar@siberguvenlik.gov.tr. Olta bunu otomatik yapmaz: yanlış bir ihbar masum bir
siteyi engelletebilir, bu yüzden bildirim insan onayından sonra elle yapılır.
Yakalanan sitelerin veritabanlarına ya da panellerine hiçbir zaman girilmez.
