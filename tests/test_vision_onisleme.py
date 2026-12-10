import numpy as np
import pytest

from vision.onisleme import HATLAR, golge_duzelt, gri_yap, otsu_esikle, uygula


def _golgeli_sayfa() -> np.ndarray:
    """Soldan sağa kararan zemin üzerinde siyah bir 'yazı' çizgisi."""
    zemin = np.tile(np.linspace(120, 250, 300, dtype=np.float32), (200, 1))
    zemin[95:105, 50:250] = 20
    return zemin.astype(np.uint8)


def test_gri_yap_renkliyi_tek_kanala_indirir():
    renkli = np.zeros((10, 20, 3), dtype=np.uint8)
    assert gri_yap(renkli).shape == (10, 20)


def test_golge_duzelt_zemini_esitler():
    sonuc = golge_duzelt(_golgeli_sayfa())
    sol_zemin, sag_zemin = sonuc[20:60, 10:40].mean(), sonuc[20:60, 260:290].mean()
    assert abs(sol_zemin - sag_zemin) < 15  # önce ~110 fark vardı
    assert sonuc[100, 150] < 100  # yazı hâlâ koyu


def test_otsu_iki_deger_uretir():
    assert set(np.unique(otsu_esikle(_golgeli_sayfa()))) <= {0, 255}


@pytest.mark.parametrize("hat", list(HATLAR))
def test_tum_hatlar_boyutu_korur(hat):
    giris = _golgeli_sayfa()
    sonuc = uygula(giris, hat)
    assert sonuc.shape == giris.shape
    assert sonuc.dtype == np.uint8


def test_bilinmeyen_hat_hata_verir():
    with pytest.raises(ValueError):
        uygula(_golgeli_sayfa(), "yok_boyle")
