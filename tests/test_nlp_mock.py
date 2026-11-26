from contracts import Sentence, TextBlock
from nlp import answer, build_sentences, detect_contradictions, index_document


def blok(metin, blok_id="tb1"):
    return TextBlock(
        id=blok_id,
        bbox=[0, 0, 100, 20],
        source="printed",
        text=metin,
        conf=0.95,
        order=1,
    )


def cumle(cumle_id, metin):
    return Sentence(
        id=cumle_id,
        text=metin,
        page_no=1,
        block_ids=["tb1"],
        source="printed",
        ocr_conf=0.95,
    )


def test_build_sentences_splits_on_period():
    sonuc = build_sentences([blok("Birinci cümle. İkinci cümle.")], page_no=2)

    assert len(sonuc) == 2
    assert sonuc[0].block_ids == ["tb1"]
    assert sonuc[0].page_no == 2
    assert sonuc[0].id != sonuc[1].id


def test_build_sentences_keeps_turkish():
    sonuc = build_sentences([blok("İğdır'da ödeme. Şartlar ıslak.")], page_no=1)

    assert [c.text for c in sonuc] == ["İğdır'da ödeme.", "Şartlar ıslak."]


def test_detect_contradictions_mock_pair():
    cumleler = [cumle("s1", "Teslim 30 gündür."), cumle("s2", "Teslim 15 gündür.")]

    sonuc = detect_contradictions(cumleler)

    assert len(sonuc) == 1
    assert sonuc[0].a != sonuc[0].b
    assert {sonuc[0].a, sonuc[0].b} == {"s1", "s2"}


def test_detect_contradictions_single_sentence_empty():
    assert detect_contradictions([cumle("s1", "Tek cümle.")]) == []


def test_answer_unindexed_doc_no_answer():
    sonuc = answer("hic-indekslenmemis", "Teslim süresi nedir?")

    assert sonuc.status == "no_answer"
    assert sonuc.evidence == []


def test_answer_indexed_returns_evidence():
    index_document("belge-1", [cumle("s1", "Teslim süresi 30 gündür.")])

    sonuc = answer("belge-1", "Teslim süresi nedir?")

    assert sonuc.status == "answered"
    assert sonuc.evidence[0].sentence_id == "s1"
