"""Çalıştırma:  python3 -m unittest -v"""

import os
import time
import unittest

from olta import alan_adlari, bekci, karo_sertifikalari, karo_yolu


def boylu(veri, boy_bayt):
    return len(veri).to_bytes(boy_bayt, "big") + veri


def sahte_sertifika(*adlar):
    """İçinde yalnızca SAN uzantısı olan, alan_adlari'nin okuyabileceği en küçük DER parçası."""
    liste = b"".join(b"\x82" + bytes([len(a)]) + a.encode() for a in adlar)
    dizi = b"\x30" + bytes([len(liste)]) + liste
    return b"\x06\x03\x55\x1d\x11" + b"\x04" + bytes([len(dizi)]) + dizi


class KaroTesti(unittest.TestCase):
    def test_karo_yolu(self):
        self.assertEqual(karo_yolu(0), "000")
        self.assertEqual(karo_yolu(67), "067")
        self.assertEqual(karo_yolu(1234067), "x001/x234/067")
        self.assertEqual(karo_yolu(5000), "x005/000")

    def test_karo_sertifikalari(self):
        zaman = (0).to_bytes(8, "big")
        normal = zaman + b"\x00\x00" + boylu(sahte_sertifika("a.com"), 3) + boylu(b"", 2) + boylu(b"\x01" * 32, 2)
        on = (zaman + b"\x00\x01" + b"\x02" * 32 + boylu(sahte_sertifika("b.com", "www.b.com"), 3)
              + boylu(b"", 2) + boylu(b"tam on sertifika", 3) + boylu(b"", 2))
        sertifikalar = karo_sertifikalari(normal + on)
        self.assertEqual([alan_adlari(s) for s in sertifikalar], [["a.com"], ["b.com", "www.b.com"]])


if __name__ == "__main__":
    unittest.main()


def _takilan(nabiz):
    """Hiç nabız vermeden donan sahte ziyaretçi; ayrı süreçte çalışacağı için modül düzeyinde."""
    os.setsid()
    time.sleep(60)


def _calisan(nabiz):
    """Hemen biten sahte ziyaretçi (çöküş gibi)."""


class BekciTesti(unittest.TestCase):
    def test_takilan_ziyaretci_oldurulur(self):
        bas = time.time()
        bekci(_takilan, sure=1, kez=2)  # 60 sn uyusa da her tur ~1 sn'de bitmeli
        self.assertLess(time.time() - bas, 10)

    def test_olen_ziyaretci_yeniden_baslar(self):
        bekci(_calisan, sure=60, kez=3)  # 3 kez başlatıp bitmeli, beklemeden


class KayitSecimiTesti(unittest.TestCase):
    LISTE = {"operators": [{"tiled_logs": [
        {"description": "Let's Encrypt Sycamore2027h1", "state": {"usable": {}},
         "temporal_interval": {"start_inclusive": "2026-12-17T00:00:00Z", "end_exclusive": "2027-06-18T00:00:00Z"},
         "monitoring_url": "https://mon.sycamore.ct.letsencrypt.org/2027h1/"},
        {"description": "Let's Encrypt Sycamore2027h2", "state": {"usable": {}},
         "temporal_interval": {"start_inclusive": "2027-06-18T00:00:00Z", "end_exclusive": "2027-12-16T00:00:00Z"},
         "monitoring_url": "https://mon.sycamore.ct.letsencrypt.org/2027h2/"},
        {"description": "Google ParcelYard2027h1", "state": {"usable": {}},
         "temporal_interval": {"start_inclusive": "2027-01-01T00:00:00Z", "end_exclusive": "2027-07-01T00:00:00Z"},
         "monitoring_url": "https://x"},
    ]}]}

    def test_yariyil_gecisinde_ikisi_birden(self):
        from datetime import datetime, timezone
        from olta import kayitlari_sec
        aralik = kayitlari_sec(self.LISTE, datetime(2026, 12, 23, tzinfo=timezone.utc))
        self.assertEqual(aralik, {"sycamore2027h1": "https://mon.sycamore.ct.letsencrypt.org/2027h1"})
        nisan = kayitlari_sec(self.LISTE, datetime(2027, 4, 15, tzinfo=timezone.utc))
        self.assertEqual(sorted(nisan), ["sycamore2027h1", "sycamore2027h2"])


class SaglikBekcisiTesti(unittest.TestCase):
    def test_bir_kez_bildirir_uykudan_sonra_susar(self):
        from unittest import mock
        import olta
        sorun = [("ct:willow", "willow 12 dakikadır sertifika okumuyor")]
        with mock.patch.object(olta, "bildir"), mock.patch.object(olta.kayit, "saglik_sorunlari", return_value=sorun):
            b = olta.SaglikBekcisi()
            self.assertEqual(b.kontrol(None), [])  # açılışta susar
            b.sus_kadar = 0
            self.assertEqual(len(b.kontrol(None)), 1)
            self.assertEqual(b.kontrol(None), [])  # aynı sorun ikinci kez bildirilmez
            b.duvar -= 3600  # duvar saati 1 saat ilerlemiş, monotonic değil: Mac uyumuş
            self.assertEqual(b.kontrol(None), [])
