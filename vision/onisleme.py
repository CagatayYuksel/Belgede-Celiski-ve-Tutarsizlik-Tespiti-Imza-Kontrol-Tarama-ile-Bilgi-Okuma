"""Belge görüntüsü önişleme adımları (ilk sürüm).

Her fonksiyon gri tonlamalı bir görüntü (numpy dizisi, uint8) alır ve aynı
boyutta gri görüntü döndürür. Böylece adımlar art arda eklenebilir.

Perspektif düzeltme (4 köşe bulma) sonraki adımda eklenecek.
"""

import cv2
import numpy as np


def gri_yap(resim: np.ndarray) -> np.ndarray:
    """Renkliyse gri tonlamaya çevirir, zaten griyse olduğu gibi döndürür."""
    if resim.ndim == 3:
        return cv2.cvtColor(resim, cv2.COLOR_BGR2GRAY)
    return resim


def gurultu_azalt(gri: np.ndarray, boyut: int = 3) -> np.ndarray:
    """Medyan filtre: tuz-biber benzeri noktaları siler, harf kenarlarını korur."""
    return cv2.medianBlur(gri, boyut)


def golge_duzelt(gri: np.ndarray, pencere: int = 31) -> np.ndarray:
    """Arka plandaki gölgeyi/aydınlatma farkını kaldırır.

    Fikir: yazıları "silerek" sayfanın arka planını tahmin et (genişletme +
    büyük medyan), sonra görüntüyü bu arka plandan çıkar. Geriye düz beyaz
    zemin üzerinde siyah yazı kalır.
    """
    arka_plan = cv2.medianBlur(cv2.dilate(gri, np.ones((7, 7), np.uint8)), pencere)
    fark = 255 - cv2.absdiff(gri, arka_plan)
    return cv2.normalize(fark, None, 0, 255, cv2.NORM_MINMAX)


def clahe(gri: np.ndarray, kirpma: float = 2.0, izgara: int = 8) -> np.ndarray:
    """Yerel kontrast artırma. Dikkat: gürültüyü de büyütebilir."""
    return cv2.createCLAHE(clipLimit=kirpma, tileGridSize=(izgara, izgara)).apply(gri)


def otsu_esikle(gri: np.ndarray) -> np.ndarray:
    """Siyah-beyaz (ikili) görüntü; eşik değerini Otsu yöntemi otomatik seçer."""
    _, ikili = cv2.threshold(gri, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return ikili


# Karşılaştırma deneylerinde adıyla seçilebilen hazır sıralar.
HATLAR = {
    "ham": [],
    "median": [gurultu_azalt],
    "clahe": [gurultu_azalt, clahe],
    "golge": [gurultu_azalt, golge_duzelt],
    "golge_otsu": [gurultu_azalt, golge_duzelt, otsu_esikle],
}


def uygula(resim: np.ndarray, hat: str = "golge") -> np.ndarray:
    """Seçilen hattaki adımları sırayla uygular."""
    if hat not in HATLAR:
        raise ValueError(f"bilinmeyen hat: {hat}. Seçenekler: {list(HATLAR)}")
    gri = gri_yap(resim)
    for adim in HATLAR[hat]:
        gri = adim(gri)
    return gri
