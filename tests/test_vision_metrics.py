import pytest

from vision.metrics import cer, duzenleme_uzakligi, normalize, toplu_cer, turkce_kucuk_harf, wer


def test_turkce_kucuk_harf():
    assert turkce_kucuk_harf("İSTANBUL IĞDIR") == "istanbul ığdır"


def test_normalize_bosluk_ve_noktalama():
    metin = "  Teslim   süresi\n30 gündür. "
    assert normalize(metin) == "Teslim süresi 30 gündür."
    assert normalize(metin, kucuk_harf=True, noktalama_sil=True) == "teslim süresi 30 gündür"


def test_duzenleme_uzakligi():
    assert duzenleme_uzakligi("kitap", "kitap") == 0
    assert duzenleme_uzakligi("kitap", "kıtap") == 1
    assert duzenleme_uzakligi("", "abc") == 3


def test_cer_kusursuz_ve_hatali():
    assert cer("Teslim süresi 30 gündür.", "Teslim süresi 30 gündür.") == 0.0
    # 24 karakterden 1'i yanlış (ü → u)
    assert cer("Teslim süresi 30 gündür.", "Teslim süresi 30 gundür.") == pytest.approx(1 / 24)


def test_cer_buyuk_i_kucuk_harf_ayariyla():
    assert cer("İzmir", "izmir") > 0  # katı ölçüm: büyük harf farkı hata
    assert cer("İzmir", "izmir", kucuk_harf=True) == 0.0


def test_wer():
    assert wer("kira her ay ödenir", "kira her ay ödenir") == 0.0
    assert wer("kira her ay ödenir", "kira her yıl ödenir") == pytest.approx(0.25)


def test_bos_referans():
    assert cer("", "") == 0.0
    assert cer("", "x") == 1.0


def test_toplu_cer():
    assert toplu_cer(["abcd", "ef"], ["abcd", "eg"]) == pytest.approx(1 / 6)
    with pytest.raises(ValueError):
        toplu_cer(["a"], [])
