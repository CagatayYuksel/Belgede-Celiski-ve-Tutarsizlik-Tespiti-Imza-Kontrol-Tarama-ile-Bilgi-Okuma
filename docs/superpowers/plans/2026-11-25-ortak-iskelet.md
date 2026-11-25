# Ortak İskelet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Üç kişinin paralel çalışacağı, mock'larla uçtan uca çalışan tek depo iskeleti.

**Architecture:** Tek `pyproject.toml`. `contracts` paketi (Pydantic) tek doğru kaynak. `vision` ve `nlp` mock fonksiyon sunar. Backend (FastAPI + SQLAlchemy/SQLite) ve ayrı bir worker süreci iş kuyruğu olarak `jobs` tablosunu kullanır. Worker sayfaları tek tek işler ve her sayfadan sonra ilerlemeyi yazar. Arayüz Streamlit.

**Tech Stack:** Python 3.11/3.12 (kurulu olan), pydantic 2, fastapi, uvicorn, sqlalchemy 2, streamlit, httpx, pypdfium2, pillow, pytest.

**Spec:** `docs/superpowers/specs/2026-11-25-ortak-iskelet-design.md`

## Global Constraints

- Dosya biçimi yalnızca JPG, PNG, PDF.
- **Sayfa sınırı yok.** İsteğe bağlı üst sınır `MAX_PAGES` ortam değişkeniyle; tanımsızsa sınırsız.
- Koordinatlar (`bbox`) önişlenmiş görüntü uzayında, `[x0, y0, x1, y1]`.
- Cümle birimi tek cümle; `clause_no` madde numarasını taşır.
- Paketler istisna fırlatmaz: `warnings` ya da `status="failed"` + `error_code`; işi `failed` yapan backend'dir.
- Kapsam dışı: gerçek model, eğitim, kimlik doğrulama ayrıntısı, dağıtım.
- Görev sahipliği: `nlp` Çağatay, `vision` Serra, `backend`/`ui`/worker Okan, `contracts` ortak.

## Review Focus

1. Sıfır baytlık veya bozuk dosya yükleme: temiz hata, 500 değil (Task 5, 6).
2. İzin verilmeyen uzantı (`.exe`, `.docx`): 400 (Task 5).
3. 25 sayfalık PDF: reddedilmez, tüm sayfalar işlenir (Task 6).
4. `MAX_PAGES=10` ayarlıyken 25 sayfalık PDF: iş `failed`, `error_code="too_many_pages"` (Task 6).
5. Bitmemiş belgeye soru sormak: 409; olmayan belge: 404 (Task 5).
6. Türkçe karakterler (ç ğ ı İ ö ş ü) dosya adında ve metinde kayıpsız dolaşır (Task 2, 5).

---

### Task 1: Depo iskeleti

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `README.md`
- Create: `contracts/__init__.py`, `vision/__init__.py`, `nlp/__init__.py`, `backend/__init__.py`, `ui/__init__.py`, `tests/__init__.py`
- Test: `tests/test_smoke.py`

**Interfaces:**
- Produces: kök dizinden import edilebilir `contracts`, `vision`, `nlp`, `backend`, `ui` paketleri; `pytest` kökten çalışır.

- [ ] **Step 1:** `tests/test_smoke.py::test_packages_importable`: beş paketi `importlib.import_module` ile içe aktarır, hata yoksa geçer.
- [ ] **Step 2:** `pytest tests/test_smoke.py -v`. Beklenen: FAIL (`ModuleNotFoundError`).
- [ ] **Step 3:** `git init`; `.gitignore` (venv, `__pycache__`, `*.db`, `data/`, `.env`); `pyproject.toml` (bağımlılıklar yukarıdaki yığın, `[tool.pytest.ini_options] testpaths=["tests"]`, paketler kökte); boş `__init__.py` dosyaları; `README.md` (sahiplik tablosu, kurulum, çalıştırma komutları; Task 8'de tamamlanır).
- [ ] **Step 4:** `pip install -e .[dev]` sonra `pytest tests/test_smoke.py -v`. Beklenen: PASS.
- [ ] **Step 5:** Commit `chore: depo iskeleti`.

### Task 2: contracts paketi

**Files:**
- Create: `contracts/models.py`; `contracts/__init__.py` içinde dışa aktarım
- Test: `tests/test_contracts.py`

**Interfaces:**
- Produces (hepsi `pydantic.BaseModel`, `contracts` altından import):
  - `SignatureField(id: str, bbox: list[float], cls: Literal["imzali_alan","bos_imza_alani"], conf: float)`
  - `TextBlock(id: str, bbox: list[float], source: Literal["printed","handwritten"], text: str, conf: float, order: int)`
  - `PageResult(page_no: int, width: int, height: int, preprocessed_path: str, signature_fields: list[SignatureField], text_blocks: list[TextBlock], warnings: list[str] = [], status: Literal["ok","failed"] = "ok", error_code: str | None = None)`
  - `SignatureDecision(status: Literal["complete","missing"], missing_fields: list[str])`
  - `Sentence(id: str, text: str, page_no: int, block_ids: list[str], source: Literal["printed","handwritten"], ocr_conf: float, clause_no: str | None)`
  - `SymbolicMatch(type: str, a: str, b: str, match: bool)`
  - `ContradictionPair(id: str, a: str, b: str, label: Literal["contradiction","neutral","entailment"], p_nli: dict[str, float], symbolic: list[SymbolicMatch], fusion_score: float, explanation: str, involves_handwritten: bool)`
  - `Evidence(sentence_id: str, page_no: int, bbox: list[float], text: str, span: tuple[int, int])`
  - `AnswerResult(status: Literal["answered","low_confidence","no_answer"], answer: str | None, confidence: float, evidence: list[Evidence])`

- [ ] **Step 1:** Testler: `test_page_result_roundtrip_json` (örnek `PageResult` JSON'a gidip gelir ve eşit kalır), `test_invalid_cls_rejected` (`cls="x"` → `ValidationError`), `test_turkish_text_roundtrip` (`text="İğdır ÇŞÖÜ ığ"` JSON'dan sonra aynı), `test_failed_page_accepts_error_code` (`status="failed"` ile `error_code="ocr_crash"` kabul edilir).
- [ ] **Step 2:** `pytest tests/test_contracts.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** Modelleri yukarıdaki imzalarla `contracts/models.py` içinde yaz, `contracts/__init__.py` hepsini dışa aktarsın.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(contracts): ortak veri modelleri`.

### Task 3: vision mock

**Files:**
- Create: `vision/api.py`; `vision/__init__.py` dışa aktarım
- Test: `tests/test_vision_mock.py`

**Interfaces:**
- Consumes: `contracts.PageResult`, `SignatureDecision`.
- Produces: `process_page(image_path: str, page_no: int) -> PageResult`; `decide_signature(fields: list[SignatureField]) -> SignatureDecision`.

- [ ] **Step 1:** Testler: `test_process_page_returns_valid_result` (Pillow ile 100x200 PNG üret; `result.page_no==3`, `width==100`, `height==200`, en az bir `TextBlock`), `test_process_page_missing_file_returns_failed` (olmayan yol → `status=="failed"`, `error_code=="file_not_found"`, istisna yok), `test_decide_signature_missing` (içinde `bos_imza_alani` olan liste → `status=="missing"`, o alanın id'si `missing_fields` içinde), `test_decide_signature_complete`.
- [ ] **Step 2:** `pytest tests/test_vision_mock.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** Mock gerçek görüntü boyutunu Pillow ile okur, sabit bir `TextBlock` ("Teslim süresi 30 gündür.") döndürür. `decide_signature` bos alan varsa `missing`. Dosya yoksa failed döner.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(vision): mock process_page ve decide_signature`.

### Task 4: nlp mock

**Files:**
- Create: `nlp/api.py`; `nlp/__init__.py` dışa aktarım
- Test: `tests/test_nlp_mock.py`

**Interfaces:**
- Consumes: `contracts.TextBlock`, `Sentence`, `ContradictionPair`, `AnswerResult`.
- Produces:
  - `build_sentences(text_blocks: list[TextBlock], page_no: int) -> list[Sentence]`
  - `detect_contradictions(sentences: list[Sentence]) -> list[ContradictionPair]`
  - `index_document(doc_id: str, sentences: list[Sentence]) -> None`
  - `answer(doc_id: str, question: str) -> AnswerResult`

- [ ] **Step 1:** Testler: `test_build_sentences_splits_on_period` (iki cümleli blok → iki `Sentence`, `block_ids` blok id'sini içerir), `test_build_sentences_keeps_turkish` ("İğdır'da ödeme. Şartlar ıslak." → metinler korunur), `test_detect_contradictions_mock_pair` (en az iki cümle verilince bir `ContradictionPair`, `a != b`), `test_detect_contradictions_single_sentence_empty` (tek cümle → boş liste), `test_answer_unindexed_doc_no_answer` (indekslenmemiş doc → `status=="no_answer"`), `test_answer_indexed_returns_evidence` (indeksleyince `status=="answered"` ve `evidence[0].sentence_id` mevcut).
- [ ] **Step 2:** `pytest tests/test_nlp_mock.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** `build_sentences` noktalama ile böler (gerçek ayırıcı Çağatay'ın işi). `detect_contradictions` mock: ≥2 cümle varsa ilk ikisi arasında sabit skorlu bir çift. `index_document` modül düzeyinde sözlüğe yazar. `answer` indeksli belgenin ilk cümlesini kanıt olarak döndürür.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(nlp): mock sözleşme fonksiyonları`.

### Task 5: Backend API ve veritabanı

**Files:**
- Create: `backend/settings.py`, `backend/db.py`, `backend/models.py`, `backend/main.py`
- Test: `tests/test_backend_api.py`

**Interfaces:**
- Consumes: `contracts.*`, `nlp.answer`.
- Produces:
  - `backend.settings.get_max_pages() -> int | None` (`MAX_PAGES` boş/tanımsız → `None`)
  - Tablolar: `documents(id, filename, stored_path, status, pages_total, pages_done, error_code, signature_status)`, `jobs(id, document_id, status)`, `sentences(id, document_id, payload_json)`, `contradictions(id, document_id, payload_json)`
  - `backend.main.app` (FastAPI). Uçlar: `POST /documents` → `{id,status:"queued"}`; `GET /documents/{id}` → durum, `pages_done/pages_total`; `GET /documents/{id}/result` → imza durumu, cümleler, çelişkiler; `POST /documents/{id}/ask` body `{question}` → `AnswerResult`
  - `documents.status` değerleri: `queued`, `processing`, `done`, `failed`
  - Test için `DATABASE_URL` ve `DATA_DIR` ortam değişkenleri

- [ ] **Step 1:** `TestClient` ve geçici SQLite ile testler: `test_upload_png_creates_queued_doc` (`status=="queued"`), `test_upload_rejects_disallowed_extension` (`.exe` → 400), `test_upload_rejects_empty_file` (0 bayt → 400), `test_upload_turkish_filename` (`"Sözleşme_İğdır.pdf"` → `GET` aynı dosya adını döndürür), `test_get_unknown_document_404`, `test_ask_unfinished_document_409`, `test_ask_done_document_returns_answer_result` (durumu doğrudan DB'de `done` yap ve cümleyi yalnızca DB'ye ekle, `index_document` çağırma; uç kendi indeksler → `AnswerResult` şeması, `status=="answered"`), `test_max_pages_env_parsing` (`"10"` → 10, `""` → None).
- [ ] **Step 2:** `pytest tests/test_backend_api.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** SQLAlchemy 2 modelleri ve oturum yönetimi; yüklenen dosya `DATA_DIR/uploads/<id>/` altına, özgün ad yalnızca DB'de. Uzantı denetimi küçük harfe çevirerek `.jpg/.jpeg/.png/.pdf`. Soru ucu: `status != "done"` → 409; aksi halde belgenin cümlelerini DB'den okuyup `nlp.index_document` ile API sürecinde (tembel, bellekte yoksa) indeksler ve sonra `nlp.answer` çağırır. Worker ve API ayrı süreçlerdir, bellek içi indeks paylaşılmaz.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(backend): API, veritabanı, yükleme doğrulaması`.

### Task 6: Worker

**Files:**
- Create: `backend/pages.py`, `backend/worker.py`
- Test: `tests/test_worker.py`

**Interfaces:**
- Consumes: Task 5 tabloları, `vision.process_page`, `vision.decide_signature`, `nlp.build_sentences`, `nlp.detect_contradictions`, `nlp.index_document`, `backend.settings.get_max_pages`.
- Produces:
  - `backend.pages.split_pages(path: str, out_dir: str) -> list[str]` (resim → tek sayfa, PDF → 300 DPI sayfa PNG'leri; bozuk dosyada `ValueError`)
  - `backend.worker.run_once() -> bool` (kuyrukta iş varsa tek belgeyi işler, `True`; yoksa `False`)
  - `backend.worker.main()` döngü (`python -m backend.worker`)

- [ ] **Step 1:** Testler (Pillow ile çok sayfalı PDF üretilir): `test_run_once_no_jobs_returns_false`, `test_png_document_reaches_done` (`status=="done"`, `pages_done==pages_total==1`, cümleler DB'de), `test_pdf_25_pages_processed` (25 sayfa → `pages_total==25`, hepsi işlenir, `done`), `test_progress_written_per_page` (vision mock'u her çağrıda `pages_done` değerini kaydeden bir sürümle değiştirilir; değerler 1..N artar), `test_max_pages_exceeded_fails` (`MAX_PAGES=10`, 25 sayfa → `failed`, `error_code=="too_many_pages"`), `test_corrupt_pdf_fails` (içinde çöp olan `.pdf` → `failed`, `error_code=="unreadable_file"`), `test_vision_failed_page_fails_document` (mock `status="failed"`, `error_code="ocr_crash"` döndürürse belge `failed` ve aynı `error_code`).
- [ ] **Step 2:** `pytest tests/test_worker.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** `split_pages` pypdfium2 ile render eder. Worker: işi `processing` yap, sayfa sayısını `pages_total`'a yaz, `MAX_PAGES` aşılırsa `failed`; her sayfa işlendikten sonra `pages_done` artır ve commit et; tüm sayfalar bittikten sonra `build_sentences`, `decide_signature`, `detect_contradictions`, `index_document`, sonra `done`.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(backend): sayfa sayfa worker, ilerleme kaydı, sayfa üst sınırı ayarı`.

### Task 7: Streamlit arayüzü

**Files:**
- Create: `ui/app.py`, `ui/client.py`
- Test: `tests/test_ui.py`

**Interfaces:**
- Consumes: Task 5 uçları (HTTP, `API_URL` ortam değişkeni, varsayılan `http://localhost:8000`).
- Produces: `ui.client.upload(filename: str, data: bytes) -> dict`, `get_status(doc_id: int) -> dict`, `get_result(doc_id: int) -> dict`, `ask(doc_id: int, question: str) -> dict`; `ui/app.py` Streamlit betiği (yükle, ilerleme çubuğu, imza durumu, çelişki listesi, soru kutusu).

- [ ] **Step 1:** Testler: `test_client_upload_builds_multipart` (`httpx.MockTransport` ile `POST /documents` çağrısı doğrulanır), `test_client_ask_posts_question`, `test_app_renders_without_backend` (`streamlit.testing.v1.AppTest.from_file("ui/app.py").run()` istisnasız tamamlanır, başlık görünür).
- [ ] **Step 2:** `pytest tests/test_ui.py -v`. Beklenen: FAIL.
- [ ] **Step 3:** `ui.client` httpx ile ince sarmalayıcı. `app.py` backend ulaşılamazsa hatayı `st.error` ile gösterir, çökmez.
- [ ] **Step 4:** Aynı komut. Beklenen: PASS.
- [ ] **Step 5:** Commit `feat(ui): Streamlit iskeleti`.

### Task 8: Uçtan uca doğrulama ve README

**Files:**
- Create: `tests/test_e2e.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: Task 5 `app`, Task 6 `run_once`.

- [ ] **Step 1:** `tests/test_e2e.py::test_upload_process_result_ask`: `TestClient` ile 3 sayfalı PDF yükle, `run_once()` çağır, `GET /documents/{id}` → `done` ve `pages_done==3`, `GET /result` → en az bir cümle ve `signature_status` dolu, `POST /ask` → `answered`.
- [ ] **Step 2:** `pytest -v`. Beklenen: tüm testler PASS (e2e dahil, önceki task'larla birlikte).
- [ ] **Step 3:** `README.md`: klasör haritası, kim neyin sahibi, kurulum, `uvicorn backend.main:app`, `python -m backend.worker`, `streamlit run ui/app.py`, `MAX_PAGES` açıklaması, tasarım ve plan belgelerine bağlantı.
- [ ] **Step 4:** `pytest -v` yeniden. Beklenen: PASS.
- [ ] **Step 5:** Commit `docs: README ve uçtan uca test`.
