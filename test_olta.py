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
