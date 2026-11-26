"""nlp paketinin MOCK (geçici) hali.

Gerçek cümle ayırma, aday filtre, NLI, NER+Regex ve QA kodunu Çağatay yazacak.
Bu fonksiyonlar o zamana kadar sözleşmeye (contracts) uygun, basit çıktı verir.
Fonksiyon imzaları aynı kalacak.
"""

import re

from contracts import (
    AnswerResult,
    ContradictionPair,
    Evidence,
    Sentence,
    TextBlock,
)

# Belge indeksi bellekte tutulur. Backend ve worker ayrı süreçler olduğu için
# API her soruda indeksi cümlelerden yeniden kurar.
_INDEKS: dict[str, list[Sentence]] = {}


def build_sentences(text_blocks: list[TextBlock], page_no: int) -> list[Sentence]:
    """Metin parçalarını cümlelere böler (şimdilik noktalama ile)."""
    cumleler: list[Sentence] = []
    for blok in text_blocks:
        parcalar = re.split(r"(?<=[.!?])\s+", blok.text.strip())
        for parca in parcalar:
            if not parca:
                continue
            cumleler.append(
                Sentence(
                    id=f"s{page_no}_{len(cumleler) + 1}",
                    text=parca,
                    page_no=page_no,
                    block_ids=[blok.id],
                    source=blok.source,
                    ocr_conf=blok.conf,
                )
            )
    return cumleler


def detect_contradictions(sentences: list[Sentence]) -> list[ContradictionPair]:
    """MOCK: en az iki cümle varsa ilk ikisi arasında sabit bir çelişki döndürür."""
    if len(sentences) < 2:
        return []
    ilk, ikinci = sentences[0], sentences[1]
    return [
        ContradictionPair(
            id="c1",
            a=ilk.id,
            b=ikinci.id,
            label="contradiction",
            p_nli={"entailment": 0.02, "neutral": 0.08, "contradiction": 0.90},
            symbolic=[],
            fusion_score=0.9,
            explanation="Mock: iki cümle çelişiyor gibi gösterildi.",
            involves_handwritten="handwritten" in (ilk.source, ikinci.source),
        )
    ]


def index_document(doc_id: str, sentences: list[Sentence]) -> None:
    """Belgenin cümlelerini soru-cevap için kaydeder."""
    _INDEKS[doc_id] = list(sentences)


def answer(doc_id: str, question: str) -> AnswerResult:
    """MOCK: indeksli belgenin ilk cümlesini cevap olarak döndürür."""
    cumleler = _INDEKS.get(doc_id)
    if not cumleler:
        return AnswerResult(
            status="no_answer", answer=None, confidence=0.0, evidence=[]
        )
    ilk = cumleler[0]
    return AnswerResult(
        status="answered",
        answer=ilk.text,
        confidence=0.5,
        evidence=[
            Evidence(
                sentence_id=ilk.id,
                page_no=ilk.page_no,
                bbox=[0, 0, 0, 0],
                text=ilk.text,
                span=(0, len(ilk.text)),
            )
        ],
    )
