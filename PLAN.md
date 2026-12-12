# Olta — sahte site avcısı

Çağrı'nın portfolyo projesi. Amaç: sertifika şeffaflık (CT) kayıtlarını canlı dinleyip
e-Devlet, bankalar, PTT, kargo firmaları gibi Türk markalarını taklit eden yeni alan adlarını
yayına girdikleri anda yakalamak, kanıtını toplamak ve canlı bir panelde göstermek.

## Kararlar (10 Kasım 2026)
- Dil: Python.
- Mülakat hedefi yok (11 Kasım 2026'da kaldırıldı). Kod doğrudan yazılıp teslim edilir.
- Sınır: yalnızca herkese açık kayıtları oku ve siteleri bir ziyaretçi gibi aç.
  Saldırı, form doldurma, içeri girme denemesi yok.
- İlk beş aşama Mac'te ücretsiz gelişir; sunucu (ayda 4-5 dolar) en sonda.
- USOM'a otomatik bildirim yok; ekran görüntüsüne bakılıp doğrulanan kayıtlar elle ihbar edilir.

## Aşamalar
1. Akışı dinle: CT kayıtlarına bağlan, hedef markalara benzeyen alan adlarını terminale düşür.
2. Benzerlik motoru: harf değiştirme (homoglif), ekleme (edevlet-giris), yanlış yazım puanlaması.
3. Kayıt ve kanıt: şüphelileri veritabanına yaz, siteyi otomatik ziyaret edip ekran görüntüsü al.
4. Sınıflandırma: sayfa gerçekten oltalama mı, zararsız mı.
5. Canlı panel: yakalananların aktığı, filtrelenebilen site.
6. Yayına alma: sunucuda kesintisiz çalıştır. Bulguları USOM'a bildirmeyi değerlendir.

## Durum
1-5. aşamalar bitti, 6. aşama hazır ama sunucu kiralanmadı.

9 Aralık 2026: `~/Desktop/olta` diskte kaybolmuştu (ne çöpte ne GitHub'da). Kod konuşma
geçmişinden `~/Olta` içine aynen yeniden yazıldı. Eski `olta.db` ve ekran görüntüleri yok.
Kod artık özel depoda: https://github.com/Cagridgnn/olta

13 Aralık 2026:
- Google Argon/Xenon 2027h1 "salt okunur" olmuştu, sistem fiilen hiçbir şey yakalamıyordu.
  Okuyucu yeni "tiled" (Static CT) biçime geçirildi; artık Let's Encrypt Sycamore (~317/sn) ve
  Google Plumbersarms (~216/sn) dinleniyor, tek istekte 256 sertifika. 3 dakikalık denemede
  ~160.000 sertifika tarandı, iki kayıt da akışa yetişti, 4 şüpheli yakalanıp ziyaret edildi.
- Açılmayan site 1 saat sonra tekrar deneniyor (en fazla 3 kez).
- `1` rakamı hem `l` hem `i` sayılıyor (`1sbank`, `z1raat`).
- Panel `design-md-library` Warp x Sentry sistemiyle yeniden tasarlandı.

- Çalıştırma: `uv run olta.py` (dinleyici + ziyaretçi), `python3 panel.py` (http://localhost:8000).
- Testler: `python3 -m unittest`.
- Ağ notu: okul ağındaki FortiGuard yeni alan adlarını engelliyor. Ekran görüntüsü için filtresiz ağ gerekir.
- Henüz gerçek bir oltalama sayfası yakalanmadı; `oltalama` sınıfı yalnızca örnek HTML ile test edildi.
- Linux kurulumu (`kurulum/`) hiçbir sunucuda denenmedi.
- Nisan 2027 civarında `olta.py` içindeki kayıt adresleri 2027h2'ye güncellenmeli.

Çağrı'nın yapacakları:
1. Evde birkaç saat çalıştırıp gerçek veri toplamak.
2. Sunucu kiralayıp `kurulum/KURULUM.md`'yi izlemek.

