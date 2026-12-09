# Olta'yı sunucuya kurma

Bu adımlar Ubuntu 24.04 kurulu, en az 2 GB RAM'li bir sanal sunucu içindir
(Chromium 1 GB'lık makinede bellek yetmezliğinden çökebilir).
Bu kılavuz yazıldı ama gerçek bir sunucuda henüz denenmedi; ilk kurulumda takılan adımı not al.

## 1. Sunucuya bağlan ve kullanıcı aç

```bash
ssh root@SUNUCU_IP
adduser --disabled-password --gecos "" olta
```

Programı root olarak çalıştırmıyoruz: oltalama sitelerini açan bir tarayıcının
sunucunun tamamına yetkisi olmasın.

## 2. Kodu ve bağımlılıkları kur

```bash
su - olta
curl -LsSf https://astral.sh/uv/install.sh | sh
git clone https://github.com/KULLANICI_ADIN/olta.git
cd olta
uv sync
exit
```

Chromium ve ihtiyaç duyduğu sistem kütüphaneleri (root olarak):

```bash
cd /home/olta/olta
/home/olta/.local/bin/uv run playwright install-deps chromium
su - olta -c "cd olta && uv run playwright install chromium"
```

## 3. Elle bir kez dene

```bash
su - olta -c "cd olta && uv run ziyaret.py example.com"
```

`http_durumu: 200` ve `kanit/example.com.png` görmelisin.

## 4. Servisleri kur

```bash
cp /home/olta/olta/kurulum/olta.service /home/olta/olta/kurulum/olta-panel.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now olta olta-panel
```

Durum ve canlı çıktı:

```bash
systemctl status olta olta-panel
journalctl -u olta -f
```

## 5. Paneli aç

Sunucu sağlayıcının güvenlik duvarında 8000 portuna izin ver, sonra tarayıcıda
`http://SUNUCU_IP:8000`.

Panel yalnızca okuma yapar ama şifresiz ve HTTP'dir. Kalıcı yayın için önüne Caddy
koyup HTTPS vermek ve paneli yine `127.0.0.1`'de bırakmak daha doğru.

## Güncelleme

```bash
su - olta -c "cd olta && git pull && uv sync"
systemctl restart olta olta-panel
```

## Bilinen sınırlar

- Dinleyici yeniden başlayınca kaydın o anki ucundan devam eder; kapalı kaldığı
  süredeki sertifikalar taranmaz.
- `kanit/` klasörü sürekli büyür; disk dolmasın diye eski dosyaları ara sıra sil.
