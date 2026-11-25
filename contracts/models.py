from typing import Literal

from pydantic import BaseModel

Kaynak = Literal["printed", "handwritten"]


class SignatureField(BaseModel):
    id: str
    bbox: list[float]
    cls: Literal["imzali_alan", "bos_imza_alani"]
    conf: float


class TextBlock(BaseModel):
    id: str
    bbox: list[float]
    source: Kaynak
    text: str
    conf: float
    order: int


class PageResult(BaseModel):
    page_no: int
    width: int
    height: int
    preprocessed_path: str
    signature_fields: list[SignatureField]
    text_blocks: list[TextBlock]
    warnings: list[str] = []
    status: Literal["ok", "failed"] = "ok"
    error_code: str | None = None


class SignatureDecision(BaseModel):
    status: Literal["complete", "missing"]
    missing_fields: list[str]


class Sentence(BaseModel):
    id: str
    text: str
    page_no: int
    block_ids: list[str]
    source: Kaynak
    ocr_conf: float
    clause_no: str | None = None


class SymbolicMatch(BaseModel):
    type: str
    a: str
    b: str
    match: bool


class ContradictionPair(BaseModel):
    id: str
    a: str
    b: str
    label: Literal["contradiction", "neutral", "entailment"]
    p_nli: dict[str, float]
    symbolic: list[SymbolicMatch]
    fusion_score: float
    explanation: str
    involves_handwritten: bool


class Evidence(BaseModel):
    sentence_id: str
    page_no: int
    bbox: list[float]
    text: str
    span: tuple[int, int]


class AnswerResult(BaseModel):
    status: Literal["answered", "low_confidence", "no_answer"]
    answer: str | None = None
    confidence: float
    evidence: list[Evidence]
