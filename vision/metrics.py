"""OCR/HTR değerlendirme ölçütleri: CER ve WER (Türkçe uyumlu).

Python'un str.lower() fonksiyonu Türkçe "İ" harfini "i̇" (i + nokta işareti),
"I" harfini de "ı" yerine "i" yapar. Bu yüzden karşılaştırmadan önce Türkçe
kurallarla küçük harfe çeviriyoruz.

CER (karakter hata oranı) = karakter düzeyinde düzenleme uzaklığı / referans uzunluğu
WER (kelime hata oranı)   = kelime düzeyinde düzenleme uzaklığı / referans kelime sayısı
"""

import re
import string
from collections.abc import Sequence

_NOKTALAMA = str.maketrans("", "", string.punctuation + "“”‘’«»…–—")


def turkce_kucuk_harf(metin: str) -> str:
    """Türkçe kurallarla küçük harfe çevirir (İ→i, I→ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def normalize(metin: str, kucuk_harf: bool = False, noktalama_sil: bool = False) -> str:
    """Karşılaştırma öncesi metni sadeleştirir.

    - Satır sonları dahil fazla boşlukları tek boşluğa indirir.
    - kucuk_harf=True ise Türkçe kurallarla küçük harfe çevirir.
    - noktalama_sil=True ise noktalama işaretlerini kaldırır.
    Varsayılan: büyük/küçük harf ve noktalama hata sayılır (en katı ölçüm).
    """
    if kucuk_harf:
        metin = turkce_kucuk_harf(metin)
    if noktalama_sil:
        metin = metin.translate(_NOKTALAMA)
    return re.sub(r"\s+", " ", metin).strip()


def duzenleme_uzakligi(a: Sequence, b: Sequence) -> int:
    """Levenshtein uzaklığı: a'yı b'ye çevirmek için gereken en az
    ekleme + silme + değiştirme sayısı. Karakter ya da kelime listesiyle çalışır."""
    if len(a) < len(b):
        a, b = b, a
    onceki = list(range(len(b) + 1))
    for i, x in enumerate(a, start=1):
        simdiki = [i]
        for j, y in enumerate(b, start=1):
            simdiki.append(
                min(
                    onceki[j] + 1,  # silme
                    simdiki[j - 1] + 1,  # ekleme
                    onceki[j - 1] + (x != y),  # değiştirme
                )
            )
        onceki = simdiki
    return onceki[-1]


def cer(referans: str, tahmin: str, **ayar) -> float:
    """Karakter hata oranı. 0 = kusursuz. Referans boşsa: tahmin de boşsa 0, değilse 1."""
    ref, tah = normalize(referans, **ayar), normalize(tahmin, **ayar)
    if not ref:
        return 0.0 if not tah else 1.0
    return duzenleme_uzakligi(ref, tah) / len(ref)


def wer(referans: str, tahmin: str, **ayar) -> float:
    """Kelime hata oranı. 0 = kusursuz. Referans boşsa: tahmin de boşsa 0, değilse 1."""
    ref, tah = normalize(referans, **ayar).split(), normalize(tahmin, **ayar).split()
    if not ref:
        return 0.0 if not tah else 1.0
    return duzenleme_uzakligi(ref, tah) / len(ref)


def toplu_cer(referanslar: list[str], tahminler: list[str], **ayar) -> float:
    """Birden çok sayfa/satır için toplam CER (uzun metinler daha çok ağırlık taşır)."""
    if len(referanslar) != len(tahminler):
        raise ValueError("referans ve tahmin listeleri aynı uzunlukta olmalı")
    hata = toplam = 0
    for r, t in zip(referanslar, tahminler):
        r_n, t_n = normalize(r, **ayar), normalize(t, **ayar)
        hata += duzenleme_uzakligi(r_n, t_n)
        toplam += len(r_n)
    return hata / toplam if toplam else 0.0
