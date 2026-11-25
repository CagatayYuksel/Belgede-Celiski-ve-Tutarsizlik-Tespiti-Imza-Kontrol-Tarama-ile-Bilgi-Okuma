"""vision paketinin MOCK (geçici) hali.

Serra gerçek önişleme, imza tespiti ve OCR kodunu yazana kadar bu fonksiyonlar
sabit ama sözleşmeye (contracts) uygun çıktı döndürür. İmzalar aynı kalacak.
"""

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from contracts import PageResult, SignatureDecision, SignatureField, TextBlock


def _hatali_sayfa(page_no: int, error_code: str) -> PageResult:
    return PageResult(
        page_no=page_no,
        width=0,
        height=0,
        preprocessed_path="",
        signature_fields=[],
        text_blocks=[],
        status="failed",
        error_code=error_code,
    )


def process_page(image_path: str, page_no: int) -> PageResult:
    """Bir sayfa görüntüsünü işler. Hata durumunda istisna fırlatmaz,
    status="failed" ve error_code döndürür."""
    yol = Path(image_path)
    if not yol.is_file():
        return _hatali_sayfa(page_no, "file_not_found")

    try:
        with Image.open(yol) as resim:
            genislik, yukseklik = resim.size
    except (UnidentifiedImageError, OSError):
        return _hatali_sayfa(page_no, "unreadable_file")

    return PageResult(
        page_no=page_no,
        width=genislik,
        height=yukseklik,
        preprocessed_path=str(yol),
        signature_fields=[
            SignatureField(
                id=f"sf{page_no}_1",
                bbox=[0, 0, 10, 10],
                cls="imzali_alan",
                conf=0.9,
            )
        ],
        text_blocks=[
            TextBlock(
                id=f"tb{page_no}_1",
                bbox=[0, 0, 100, 20],
                source="printed",
                text="Teslim süresi 30 gündür.",
                conf=0.97,
                order=1,
            )
        ],
    )


def decide_signature(fields: list[SignatureField]) -> SignatureDecision:
    """Belge düzeyinde karar: boş imza alanı varsa "missing", yoksa "complete"."""
    eksik = [alan.id for alan in fields if alan.cls == "bos_imza_alani"]
    if eksik:
        return SignatureDecision(status="missing", missing_fields=eksik)
    return SignatureDecision(status="complete", missing_fields=[])
