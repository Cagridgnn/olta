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

- Çalıştırma: `uv run olta.py` (dinleyici + ziyaretçi), `python3 panel.py` (http://localhost:8000).
- Testler: `python3 -m unittest`.
- Hız: 12 paralel bağlantıyla saniyede ~350-400 sertifika; kayıt saniyede ~230 büyüyor.
- Ağ notu: okul ağındaki FortiGuard yeni alan adlarını engelliyor, ziyaretler `engellendi`
  ya da `acilmadi` düşüyor. Ekran görüntüsü için filtresiz ağ gerekir.
- Henüz gerçek bir oltalama sayfası yakalanmadı; `oltalama` sınıfı yalnızca örnek HTML ile test edildi.
- Linux kurulumu (`kurulum/`) hiçbir sunucuda denenmedi.

Çağrı'nın yapacakları:
1. Evde birkaç saat çalıştırıp gerçek veri toplamak.
2. GitHub'da depo açıp kodu göndermek.
3. Sunucu kiralayıp `kurulum/KURULUM.md`'yi izlemek.

Sonraki geliştirme fikirleri: birden fazla CT kaydı dinlemek, açılmayan siteyi sonra tekrar
denemek, `1` rakamını `i` olarak da saymak.
