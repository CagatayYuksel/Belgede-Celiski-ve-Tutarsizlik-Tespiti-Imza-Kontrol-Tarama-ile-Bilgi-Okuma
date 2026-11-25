from PIL import Image

from contracts import SignatureField
from vision import decide_signature, process_page


def test_process_page_returns_valid_result(tmp_path):
    resim = tmp_path / "sayfa.png"
    Image.new("RGB", (100, 200), "white").save(resim)

    sonuc = process_page(str(resim), 3)

    assert sonuc.status == "ok"
    assert sonuc.page_no == 3
    assert sonuc.width == 100
    assert sonuc.height == 200
    assert len(sonuc.text_blocks) >= 1


def test_process_page_missing_file_returns_failed(tmp_path):
    sonuc = process_page(str(tmp_path / "yok.png"), 1)

    assert sonuc.status == "failed"
    assert sonuc.error_code == "file_not_found"


def test_decide_signature_missing():
    alanlar = [
        SignatureField(id="sf1", bbox=[0, 0, 1, 1], cls="imzali_alan", conf=0.9),
        SignatureField(id="sf2", bbox=[0, 0, 1, 1], cls="bos_imza_alani", conf=0.8),
    ]

    karar = decide_signature(alanlar)

    assert karar.status == "missing"
    assert karar.missing_fields == ["sf2"]


def test_decide_signature_complete():
    alanlar = [
        SignatureField(id="sf1", bbox=[0, 0, 1, 1], cls="imzali_alan", conf=0.9)
    ]

    karar = decide_signature(alanlar)

    assert karar.status == "complete"
    assert karar.missing_fields == []
