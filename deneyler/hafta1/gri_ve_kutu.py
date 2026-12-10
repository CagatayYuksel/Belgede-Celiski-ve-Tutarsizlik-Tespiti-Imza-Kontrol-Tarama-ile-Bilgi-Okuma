"""Hafta 1 alıştırması: bir görüntüyü oku, gri tonlamaya çevir, üzerine kutu çiz, kaydet.

Amaç: "görüntü = sayı dizisi" fikrini görmek.

Kullanım (proje kök klasöründen):
    python deneyler/hafta1/gri_ve_kutu.py belge.jpg
Çıktı: belge_gri.png ve belge_kutulu.png (girdi dosyasının yanına).
"""

import sys
from pathlib import Path

import cv2
import numpy as np


def main(yol: str) -> None:
    girdi = Path(yol)
    resim = cv2.imread(str(girdi))  # BGR renk sırası, şekil: (yükseklik, genişlik, 3)
    if resim is None:
        sys.exit(f"Görüntü okunamadı: {girdi}")

    print("Şekil (yükseklik, genişlik, kanal):", resim.shape)
    print("Veri türü:", resim.dtype, "| en küçük:", resim.min(), "| en büyük:", resim.max())

    gri = cv2.cvtColor(resim, cv2.COLOR_BGR2GRAY)  # şekil: (yükseklik, genişlik)
    print("Gri şekil:", gri.shape, "| ortalama parlaklık:", round(float(np.mean(gri)), 1))

    # Sayfanın ortasına, genişliğin ve yüksekliğin yarısı kadar bir kutu çiz.
    y, x = gri.shape
    kutulu = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)
    sol_ust = (x // 4, y // 4)
    sag_alt = (3 * x // 4, 3 * y // 4)
    cv2.rectangle(kutulu, sol_ust, sag_alt, color=(0, 0, 255), thickness=max(2, x // 300))

    gri_yol = girdi.with_name(girdi.stem + "_gri.png")
    kutulu_yol = girdi.with_name(girdi.stem + "_kutulu.png")
    cv2.imwrite(str(gri_yol), gri)
    cv2.imwrite(str(kutulu_yol), kutulu)
    print("Kaydedildi:", gri_yol, "ve", kutulu_yol)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Kullanım: python deneyler/hafta1/gri_ve_kutu.py <goruntu_dosyasi>")
    main(sys.argv[1])
