import pytest
from pydantic import ValidationError

from contracts import PageResult, SignatureField, TextBlock


def ornek_sayfa(**ekstra):
    return PageResult(
        page_no=1,
        width=2480,
        height=3508,
        preprocessed_path="pages/doc1/p1_clean.png",
        signature_fields=[
            SignatureField(id="sf1", bbox=[0, 0, 10, 10], cls="imzali_alan", conf=0.93)
        ],
        text_blocks=[
            TextBlock(
                id="tb1",
                bbox=[0, 0, 100, 20],
                source="printed",
                text="Teslim süresi 30 gündür.",
                conf=0.97,
                order=1,
            )
        ],
        **ekstra,
    )


def test_page_result_roundtrip_json():
    sayfa = ornek_sayfa()
    json_metin = sayfa.model_dump_json()
    geri = PageResult.model_validate_json(json_metin)
    assert geri == sayfa


def test_defaults():
    sayfa = ornek_sayfa()
    assert sayfa.warnings == []
    assert sayfa.status == "ok"
    assert sayfa.error_code is None


def test_invalid_cls_rejected():
    with pytest.raises(ValidationError):
        SignatureField(id="sf1", bbox=[0, 0, 1, 1], cls="x", conf=0.5)


def test_turkish_text_roundtrip():
    blok = TextBlock(
        id="tb1",
        bbox=[0, 0, 1, 1],
        source="handwritten",
        text="İğdır ÇŞÖÜ ığ",
        conf=0.9,
        order=1,
    )
    geri = TextBlock.model_validate_json(blok.model_dump_json())
    assert geri.text == "İğdır ÇŞÖÜ ığ"


def test_failed_page_accepts_error_code():
    sayfa = ornek_sayfa(status="failed", error_code="ocr_crash")
    assert sayfa.status == "failed"
    assert sayfa.error_code == "ocr_crash"
