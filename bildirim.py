"""Önemli bir şey olunca (oltalama yakalandı, site kapandı) Mac'te bildirim gösterir."""

import subprocess
import sys

# Metni AppleScript'e argüman olarak veririz, kodun içine yapıştırmayız: alan adı sertifikadan,
# yani saldırgandan gelir; içinde tırnak olan bir ad betiğe kod sokamaz.
BETIK = ["-e", "on run argv", "-e",
         'display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"',
         "-e", "end run"]


def bildir(baslik, mesaj):
    if sys.platform != "darwin":
        return  # sunucuda bildirim yok; terminal çıktısı yeter
    subprocess.run(["osascript", *BETIK, baslik, mesaj], check=False, timeout=10)
