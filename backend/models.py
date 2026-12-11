
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Float,
    Boolean,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.db import Base


# ============================================================
# 1. BELGELER
# ============================================================

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)

    file_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=False)

    file_size = Column(Integer, nullable=False)
    sha256 = Column(String(64), nullable=True)

    status = Column(
        String(30),
        default="queued",
        nullable=False
    )

    signature_status = Column(
        String(30),
        default="pending",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    jobs = relationship(
        "Job",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    pages = relationship(
        "DocumentPage",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    sentences = relationship(
        "SentenceRecord",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    contradictions = relationship(
        "ContradictionRecord",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    question_answers = relationship(
        "QuestionAnswer",
        back_populates="document",
        cascade="all, delete-orphan"
    )


# ============================================================
# 2. IS KUYRUGU
# ============================================================

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True
    )

    status = Column(
        String(30),
        default="queued",
        nullable=False
    )

    stage = Column(
        String(100),
        default="waiting",
        nullable=False
    )

    error_code = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)

    document = relationship(
        "Document",
        back_populates="jobs"
    )


# ============================================================
# 3. BELGE SAYFALARI
# ============================================================

class DocumentPage(Base):
    __tablename__ = "document_pages"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "page_no",
            name="uq_document_page"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True
    )

    page_no = Column(Integer, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)

    preprocessed_path = Column(String(500), nullable=True)

    status = Column(
        String(30),
        default="ok",
        nullable=False
    )

    error_code = Column(String(100), nullable=True)
    warnings = Column(JSON, nullable=False, default=list)

    document = relationship(
        "Document",
        back_populates="pages"
    )

    text_blocks = relationship(
        "TextBlock",
        back_populates="page",
        cascade="all, delete-orphan"
    )

    signature_fields = relationship(
        "SignatureField",
        back_populates="page",
        cascade="all, delete-orphan"
    )

    sentences = relationship(
        "SentenceRecord",
        back_populates="page"
    )


# ============================================================
# 4. OCR METIN BLOKLARI
# ============================================================

class TextBlock(Base):
    __tablename__ = "text_blocks"

    __table_args__ = (
        UniqueConstraint(
            "page_id",
            "external_id",
            name="uq_text_block_page"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    page_id = Column(
        Integer,
        ForeignKey("document_pages.id"),
        nullable=False,
        index=True
    )

    external_id = Column(String(100), nullable=False)

    bbox = Column(JSON, nullable=False)
    source = Column(String(30), nullable=False)
    text = Column(Text, nullable=False)
    conf = Column(Float, nullable=False)
    block_order = Column(Integer, nullable=False)

    page = relationship(
        "DocumentPage",
        back_populates="text_blocks"
    )


# ============================================================
# 5. IMZA ALANLARI
# ============================================================

class SignatureField(Base):
    __tablename__ = "signature_fields"

    __table_args__ = (
        UniqueConstraint(
            "page_id",
            "external_id",
            name="uq_signature_field_page"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    page_id = Column(
        Integer,
        ForeignKey("document_pages.id"),
        nullable=False,
        index=True
    )

    external_id = Column(String(100), nullable=False)

    bbox = Column(JSON, nullable=False)
    field_class = Column(String(50), nullable=False)
    conf = Column(Float, nullable=False)

    page = relationship(
        "DocumentPage",
        back_populates="signature_fields"
    )


# ============================================================
# 6. NLP CUMLELERI
# ============================================================

class SentenceRecord(Base):
    __tablename__ = "sentences"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "external_id",
            name="uq_sentence_document"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True
    )

    page_id = Column(
        Integer,
        ForeignKey("document_pages.id"),
        nullable=False,
        index=True
    )

    external_id = Column(String(100), nullable=False)
    text = Column(Text, nullable=False)

    block_ids = Column(JSON, nullable=False, default=list)

    source = Column(String(30), nullable=False)
    ocr_conf = Column(Float, nullable=False)
    clause_no = Column(String(100), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    document = relationship(
        "Document",
        back_populates="sentences"
    )

    page = relationship(
        "DocumentPage",
        back_populates="sentences"
    )


# ============================================================
# 7. CELISKI ANALIZ SONUCLARI
# ============================================================

class ContradictionRecord(Base):
    __tablename__ = "contradictions"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "external_id",
            name="uq_contradiction_document"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True
    )

    external_id = Column(String(100), nullable=False)

    sentence_a_id = Column(
        Integer,
        ForeignKey("sentences.id"),
        nullable=False
    )

    sentence_b_id = Column(
        Integer,
        ForeignKey("sentences.id"),
        nullable=False
    )

    label = Column(String(30), nullable=False)

    p_nli = Column(JSON, nullable=False)
    symbolic = Column(JSON, nullable=False, default=list)

    fusion_score = Column(Float, nullable=False)
    explanation = Column(Text, nullable=False)

    involves_handwritten = Column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    document = relationship(
        "Document",
        back_populates="contradictions"
    )

    sentence_a = relationship(
        "SentenceRecord",
        foreign_keys=[sentence_a_id]
    )

    sentence_b = relationship(
        "SentenceRecord",
        foreign_keys=[sentence_b_id]
    )


# ============================================================
# 8. SORU CEVAP KAYITLARI
# ============================================================

class QuestionAnswer(Base):
    __tablename__ = "question_answers"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False,
        index=True
    )

    question = Column(Text, nullable=False)

    status = Column(String(30), nullable=False)
    answer = Column(Text, nullable=True)
    confidence = Column(Float, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    document = relationship(
        "Document",
        back_populates="question_answers"
    )

    evidences = relationship(
        "EvidenceRecord",
        back_populates="answer",
        cascade="all, delete-orphan"
    )


# ============================================================
# 9. KANIT KAYITLARI
# ============================================================

class EvidenceRecord(Base):
    __tablename__ = "evidences"

    id = Column(Integer, primary_key=True, index=True)

    answer_id = Column(
        Integer,
        ForeignKey("question_answers.id"),
        nullable=False,
        index=True
    )

    sentence_id = Column(
        Integer,
        ForeignKey("sentences.id"),
        nullable=False,
        index=True
    )

    page_no = Column(Integer, nullable=False)
    bbox = Column(JSON, nullable=False)
    text = Column(Text, nullable=False)
    span = Column(JSON, nullable=False)

    answer = relationship(
        "QuestionAnswer",
        back_populates="evidences"
    )

    sentence = relationship("SentenceRecord")
