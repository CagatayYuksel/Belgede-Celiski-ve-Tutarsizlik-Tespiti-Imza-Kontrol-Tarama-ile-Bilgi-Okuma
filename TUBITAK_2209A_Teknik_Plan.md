# TÜBİTAK 2209-A: Teknik Uygulama Planı

Kaynak: "TUBITAK_2209A_2026_Basvuru_Formu_Revize (3).docx". Etiketler: **[Öneride]** formda yazan; **[Varsayım]** formda yok, öneri; **[Sapma]** formla çelişir/değiştirir; **[Belirsiz]** formda eksik, karar gerekir.

## 0. Özet

**Sistem.** Kullanıcı taranmış/fotoğraflanmış Türkçe resmi belge yükler. Sistem: (1) görüntüyü düzeltir, (2) imza kutularını bulup dolu/boş kararı verir (belge düzeyinde "İmza Tam" / "Eksik İmza Var"), (3) matbu metni OCR, kenar şerhlerini HTR ile metne çevirir (kaynak ve konum korunur), (4) cümleleri ucuz benzerlik filtresiyle eşleyip BERTurk NLI + kural tabanlı sembolik katmanla (tarih, süre, tutar, yüzde, kip) çelişkileri kanıt cümleleriyle raporlar, (5) kullanıcının sorusunu belgeden extractive QA ile yanıtlar ve kaynağı gösterir.

**Kullanıcı akışı.** Giriş → belge yükle → durum izle → belgeyi görüntüle (imza kutuları, şerhler işaretli) → imza raporu ve çelişki listesi → soru sor, cevap + kaynak.

**Kapsam dışı [Öneride].** Biyometrik imza doğrulama/sahtecilik tespiti ve kriptografik e-imza doğrulaması.

### 0.1 Uyuşmazlıklar

| # | Konu | Öneride | Bu planda | Neden |
|---|---|---|---|---|
| U1 | Görev dağılımı | Çağatay: NLI, veri seti, entegrasyon, imza karar matrisi. Serra: OpenCV+YOLO+NER/Regex. Yiğit Ata Okandan: OCR/HTR, QA/RAG, arayüz. | Okan = backend/DB/arayüz/entegrasyon; Serra = görüntü+OCR+HTR+imza; Çağatay = NLI+chatbot. [Sapma] | Verilen dağılım formdakiyle örtüşmüyor. "Okan" = Yiğit Ata Okandan varsayıldı. |
| U2 | NER+Regex | Serra+Çağatay | Çağatay | NLP işi; Serra'nın yükü ağır |
| U3 | İmza analizi | Yalnızca varlık | Aynen; doğrulama yok | Kapsam netliği |
| U4 | Chatbot | Extractive QA | Üretken bot yok | Formun bilinçli seçimi |
| U5 | "Halüsinasyonsuz" | Extractive = halüsinasyonsuz | "Belgede olmayan metin üretmez, ama yanlış span seçebilir" | Savunulabilir ifade |
| U6 | Gerçek kişi verisi | 9.1: gerçek imza/kişisel veri yok | Tobacco800/RVL-CDIP gerçek belgelerdir, gerilim var | Bkz. 4.4 |
| U7 | Takvim | Backend/arayüz 11. ay | İskelet 1. aydan, QA hazırlığı 9. aydan [Sapma] | Entegrasyon riski |
| U8 | GPU kaynağı | 7.500 TL "bulut GPU / TRUBA" | Ayrı ele alınmalı | TRUBA başvuruyla kullanılan akademik altyapı; kullanıcı + kaynak-yönetici hesabı, öğrenci için danışman onayı ([Bezmialem](https://bezmialem.edu.tr/PublishingImages/Lists/Haberler/AllItems/TRUBA.pdf), [ULAKBİM](https://ulakbim.tubitak.gov.tr/en/high-performance-computing-and-data-infrastructures/)). Güncel kuralları portal.truba.gov.tr'den doğrulayın. |
| U9 | Ultralytics lisansı | YOLOv8/v11; ticari/SaaS potansiyeli | Lisans uyarısı | Varsayılan AGPL-3.0, kapalı kaynak için Enterprise lisans ([Ultralytics](https://www.ultralytics.com/license)) |

## 1. Sistem mimarisi

### 1.1 Modüler monolit

Mikroservis/bulut orkestrasyonu yok [Varsayım]. Tek depo; iki Python paketi (`vision`, `nlp`) + backend. Ağır işler ayrı bir **worker** sürecinde; iş kuyruğu = DB tablosu (Celery/Redis gereksiz). Paketler arası sözleşme = Python fonksiyon imzaları + Pydantic şemaları.

```mermaid
flowchart LR
    U[Kullanıcı<br/>tarayıcı] --> UI[Streamlit arayüz]
    UI -- HTTPS/JSON --> API[FastAPI<br/>kimlik doğrulama, yükleme,<br/>durum, sonuç uçları]
    API --> DB[(SQLite → PostgreSQL)]
    API --> FS[(Dosya deposu<br/>sayfa görüntüleri)]
    API -- iş kaydı --> Q[(jobs tablosu)]
    W[Worker süreci<br/>sırayla] -- iş çeker --> Q
    W --> V[vision paketi - Serra<br/>Önişleme, YOLO imza, OCR/HTR]
    V -- PageResult --> W
    W --> N[nlp paketi - Çağatay<br/>Cümle ayırma, SBERT filtre,<br/>NLI + Regex füzyonu, QA indeksi]
    N -- ContradictionResult --> W
    W -- yazar --> DB
    API -- soru --> N2[nlp.answer<br/>FAISS + BERTurk QA]
    N2 --> API
```

### 1.2 Haberleşme

| Bağlantı | Yöntem |
|---|---|
| UI ↔ API | HTTPS + JSON (REST) |
| API ↔ DB | SQLAlchemy 2 |
| API → Worker | `jobs` tablosuna satır |
| Worker → vision/nlp | Doğrudan fonksiyon çağrısı, Pydantic modelleri |
| nlp.answer | API sürecinde tembel yüklenen model [Belirsiz: işlem sırasında VRAM çakışması dikkat] |

### 1.3 Veri akışı

1. `POST /documents` → doğrulama, `documents` + `jobs(queued)` kaydı.
2. Worker işi alır; PDF ise sabit DPI'da (öneri 300) sayfalara ayırır.
3. Önişleme: kenar/kontur → 4 nokta perspektif → CLAHE → (isteğe bağlı) Sauvola.
4. YOLO imza tespiti; güvenilir `bos_imza_alani` varsa "Eksik İmza Var".
5. Bölge ayrıştırma; matbu → OCR, el yazısı → satır bölütleme → HTR. Çıktı: `TextBlock` (metin, bbox, kaynak, güven).
6. `nlp.build_sentences`; cümleler DB'ye.
7. SBERT gömme → cosine + ortak varlık filtresi → aday çiftler → NLI + sembolik kural → füzyon → `ContradictionPair`.
8. QA indeksi (FAISS) oluşturulur.
9. Durum `done`; UI yoklama ile sonucu açar.
10. `POST /documents/{id}/ask` → `nlp.answer` → cevap + kanıt (sentence_id, sayfa, bbox).

### 1.4 Modeller nerede çalışır

- **Çıkarım: yerel/on-prem** tek bilgisayarda. Gerekçe: [Öneride] veri kurum dışına çıkmaz, düşük VRAM.
- **Eğitim/ince ayar: Colab / yerli bulut GPU / TRUBA.** Eğitim verisi kamuya açık/sentetik/kurgusal [Varsayım].
- **LLM baseline (Llama-3.1-8B / Qwen2.5-7B, 4-bit):** yalnızca İP-6 deneyi, bulutta.
- **Bellek:** modeller sırayla yüklenir (YOLO → HTR → NLI → boşalt). "<2 GB VRAM" iddiası bu sıralamaya dayanır.
- [Belirsiz] Lab iş istasyonlarının GPU'su yazılı değil; hafta 1'de `nvidia-smi` ve CPU-only süre ölçümü.

## 2. Teknoloji ve araç seçimi

**Sürüm notu (araştırma sonucu, doğrulama sınırlı).** FastAPI son kayıt 0.141.1, 29 Temmuz 2026 ([release notes](https://fastapi.tiangolo.com/release-notes/)); Transformers v5, PyTorch tek backend ([HF blog](https://huggingface.co/blog/transformers-v5)); sentence-transformers v5.6.x ([notlar](https://newreleases.io/project/github/huggingface/sentence-transformers/release/v5.6.1)), 6.x resmi doğrulanamadı; PyTorch 2.10 Ocak 2026 ([blog](https://pytorch.org/blog/pytorch-2-10-release-blog/)), güncel sürüm doğrulanamadı; faiss-cpu 1.15.0 ([newreleases](https://newreleases.io/project/pypi/faiss-cpu/release/1.15.0)) / 1.14.3 çelişkili; Streamlit 1.64.0 Eylül 2026 ([forum](https://discuss.streamlit.io/t/version-1-64-0/122545), [resmi notlar](https://docs.streamlit.io/develop/quick-reference/release-notes/2026)); YOLO26 çıkmış ([Roboflow](https://inference-models.roboflow.com/models/yolo26-object-detection/)), form v8/v11 diyor.

**Pratik kural:** 1. haftada `pip index versions` ile güncel sürümleri alıp lock dosyasına sabitleyin. Python 3.11/3.12 [Varsayım; wheel desteğini doğrulayın].

| Bileşen | Seçim | Neden | Alternatif | Dezavantaj |
|---|---|---|---|---|
| Backend | Python + FastAPI + Pydantic [Öneride] | Şema = sözleşme; ML ile aynı dil | Flask, Django | Flask'ta doğrulama elle; Django ağır |
| DB | SQLite → PostgreSQL + SQLAlchemy 2 + Alembic [Varsayım] | İlişkisel yapıya uygun | MongoDB | SQLite eşzamanlı yazma sınırlı |
| Arayüz | Streamlit [Öneride] | Hızlı, Python | React/Vue, Gradio | Etkileşim kısıtlı |
| Kuyruk | jobs tablosu + tek worker [Varsayım] | Basit | Celery+Redis, RQ | Çoklu worker yok |
| PDF→görüntü | pypdfium2 / pdf2image [Varsayım] | Sabit DPI | PyMuPDF | PyMuPDF AGPL (genel bilgi, doğrulanmadı) |
| Önişleme | OpenCV + scikit-image [Öneride] | Hazır | — | — |
| İmza | Ultralytics YOLO [Öneride] | Küçük veriyle hızlı | RT-DETR, YOLOX | AGPL-3.0 |
| Matbu OCR | Bake-off: Tesseract 5 `tur` / PaddleOCR / EasyOCR | CER'e göre seç | TrOCR-printed | Tesseract `tur` (tessdata_best) modelinde `@` eksik ([issue](https://www.github.com/tesseract-ocr/tessdata_best/issues/54)); PaddleOCR PP-OCRv5 Latin modeli Türkçeyi destekler ([doküman](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)); EasyOCR Türkçesi doğrulanmadı |
| HTR | `microsoft/trocr-base-handwritten` (IAM, MIT, [kart](https://huggingface.co/microsoft/trocr-base-handwritten)) ince ayar + CRNN yedek [Öneride] | Satır → metin | CRNN-CTC | Kod çözücü İngilizce odaklı; ç ğ ı İ ö ş ü tokenizer testi şart |
| NLI | BERTurk (`dbmdz/bert-base-turkish-cased`, MIT, [kart](https://huggingface.co/dbmdz/bert-base-turkish-cased)) [Öneride] | Türkçe, küçük | XLM-R, mDeBERTa | Çok dilliler büyük |
| Aday filtre | sentence-transformers + Türkçe gömme [Belirsiz: model adı yok] | Ucuz filtre | BM25+varlık | Aday: [e5-base-tr-nli](https://huggingface.co/thealper2/intfloat-multilingual-e5-base-tr-nli) (query:/passage: önekleri), [TurkEmbed](https://arxiv.org/abs/2511.08376); lisansları kartlardan kontrol edin |
| Sembolik | `re` + normalleştirici + NER [Belirsiz: NER modeli yok] | Deterministik | Morfoloji araçları | NER hatası yayılır; regex önce |
| QA | BERTurk-QA (TQuAD) [Öneride] | Extractive | mDeBERTa-QA | TQuAD alanı tarih/bilim; aktarım zayıf olabilir |
| Vektör indeks | FAISS `IndexFlatIP` [Öneride] | Gömme araması | numpy, Chroma | Tek belgede fazla |
| Test/CI | pytest, GitHub Actions [Varsayım] | Standart | — | — |

**Maliyet/donanım/öğrenme.** Yazılım açık kaynak; bütçe: SSD 3.500 + GPU hizmeti 7.500 + sarf 1.000 = 12.000 TL. 7.500 TL ile kaç GPU saati alınacağı [Belirsiz]. 6–8 GB VRAM başlangıç için makul bir tahmin (ölçülmedi). Okan: FastAPI+SQLAlchemy orta eğri; Serra: YOLO+TrOCR en büyük yük; Çağatay: Transformers v5 geçiş rehberi.

## 3. Kişi bazında görev, arayüz, fazlar

### 3.1 Sorumluluklar

- **Okan:** depo/CI/lock; DB şeması; FastAPI; yükleme/doğrulama; kimlik doğrulama; loglama; worker; Streamlit ekranları; entegrasyon. Çıktı: mock'lu iskelet (F0), OpenAPI, kurulum README, 100 belge toplu çalıştırma betiği.
- **Serra:** önişleme; YOLO imza; belge düzeyi karar; bölge ayrıştırma; satır bölütleme; matbu OCR; HTR ince ayar; sentetik veri; 600 satır şerh. Çıktı: `vision` paketi, ağırlıklar, 1.000 form + 15.600 HTR satırı, AP/CER/WER raporu.
- **Çağatay:** 1.500 çift veri seti + protokol; cümle ayırma; aday filtre; NLI; NER+Regex; füzyon; QA; ablasyon/LLM baseline. Çıktı: `nlp` paketi, veri seti, ağırlıklar, çelişki ve QA raporu.

### 3.2 Sözleşmeler (öneri [Varsayım]; 2. haftada dondurun)

**vision.process_page(image_path, page_no) -> PageResult**
```json
{
  "page_no": 1, "width": 2480, "height": 3508,
  "preprocessed_path": "pages/doc12/p1_clean.png",
  "signature_fields": [{"id":"sf1","bbox":[0,0,0,0],"cls":"imzali_alan|bos_imza_alani","conf":0.93}],
  "text_blocks": [{"id":"tb1","bbox":[0,0,0,0],"source":"printed|handwritten","text":"Teslim süresi 30 gündür.","conf":0.97,"order":12}],
  "warnings": ["low_resolution"]
}
```
Koordinatlar önişlenmiş görüntü uzayında; UI düzeltilmiş görüntüyü gösterir [Belirsiz → karar gerekir].

**vision.decide_signature(fields) -> {"status":"complete|missing","missing_fields":[...]}** (eşikler Serra'nın validasyonundan).

**nlp.build_sentences(text_blocks) -> Sentence[]**: `{id,text,page_no,block_ids,source,ocr_conf,clause_no}`

**nlp.detect_contradictions(sentences) -> ContradictionPair[]**
```json
{"id":"c1","a":"s7","b":"s52","label":"contradiction",
 "p_nli":{"entailment":0.02,"neutral":0.08,"contradiction":0.90},
 "symbolic":[{"type":"duration","a":"30 gün","b":"15 gün","a_days":30,"b_days":15,"match":false}],
 "fusion_score":0.95,"explanation":"Teslim süresi iki maddede farklı","involves_handwritten":true}
```

**nlp.index_document(doc_id, sentences)** ve **nlp.answer(doc_id, question)** → `{status: answered|low_confidence|no_answer, answer, confidence, evidence:[{sentence_id,page_no,bbox,text,span}]}`

**Hata sözleşmesi:** paketler istisna fırlatmaz; `warnings` ya da `status="failed"` + `error_code`. Okan işi `failed` yapar.

### 3.3 Ortak kararlar

1. Dosya formatları (JPG/PNG/PDF), sayfa üst sınırı [Belirsiz]
2. Koordinat uzayı ve düzeltilmiş görüntü saklama
3. Cümle tanımı (madde mi cümle mi; şerh hangi maddeye ait)
4. Güven eşikleri ve UI'da düşük güven gösterimi
5. Model ağırlıklarının saklanması
6. 100 test belgesinin ortak formatı ve etiketleyen kişi
7. OCR motoru (hafta 2 bake-off)

Entegrasyon sorumluluğu Okan'da; Serra ve Çağatay kendi paketlerinin kontrat testini yazar.

### 3.4 Fazlar ([Sapma: U7])

| Faz | Süre | Okan | Serra | Çağatay | Teslim | Ölçüt |
|---|---|---|---|---|---|---|
| F0 Kurulum | H1–2 | Depo, CI, lock, mock paketler | OCR bake-off (≥20 sayfa), tokenizer testi, IAM kayıt | Etiket kılavuzu v1, NLI/QA baseline çalıştırma | Dondurulmuş şemalar, bake-off raporu | Mock ile yükle→sonuç çalışır; OCR seçildi |
| F1 Veri | Ay 1–3 | Yükleme, auth, DB, UI v0 | 1.000 form, sentetik HTR, 600 satır | 1.500 çift, çapraz etiket, Kappa | Etiketli setler | 1.000 form, 15.600 HTR satırı, Kappa ≥ 0,80 [Öneride] |
| F2 Önişleme+imza | Ay 4–5 | İmza kutuları UI | OpenCV, YOLO, belge kararı | Cümle ayırma, regex, SNLI-TR ön ince ayar | vision v1, sembolik v0 | AP@0.5 ≥ 0,90 her sınıf; belge F1 ≥ 0,90 |
| F3 OCR/HTR | Ay 6–7 | vision entegrasyonu | OCR, TrOCR/CRNN, bölge ayrıştırma | SBERT filtre, NLI ince ayar | vision v2 | Matbu CER < %3; el yazısı CER < %18, WER < %28 |
| F4 Çelişki | Ay 8–10 | Çelişki ekranı, rapor | OCR gürültü hata analizi | Füzyon, eşik, ablasyon a–d | nlp v1 | Çelişki P/R/F1 ≥ 0,85, NLI-only'yi geçer |
| F5 QA+entegrasyon | Ay 9–11 | QA ekranı, uçtan uca | 100 belge test düzeni | TQuAD ince ayar, eşik, kaynak | Çalışan sistem | EM ≥ 0,62, F1 ≥ 0,78, < 3 sn |
| F6 Değerlendirme | Ay 12 | 100 belge toplu test | Önişleme t-testi | LLM baseline, McNemar | Nihai rapor, açık kaynak depo | Ablasyon ve baseline analizleri tamam |

## 4. OCR ve görüntü işleme

### 4.1 Üç ayrı problem

| Problem | Kapsamda mı | Yöntem |
|---|---|---|
| Matbu OCR | Evet | Hazır motor |
| El yazısı tanıma (HTR) | Evet | TrOCR/CRNN ince ayar |
| İmza varlığı | Evet | YOLO nesne tespiti |
| İmza doğrulama/sahtecilik | **Hayır** | — |

### 4.2 Hazır mı özel mi

Matbu için hazır motor (bake-off ile seç); el yazısı için TrOCR ince ayarı, CRNN yedek. Hazır motorlar el yazısında zayıf; özel model veri ve GPU ister, sentetik→gerçek aktarım belirsiz. OCRTurk (Yılmaz vd., 2026) Türkçe OCR'ın zor olduğunu gösteriyor ([DOI](https://doi.org/10.18653/v1/2026.sigturk-1.16), formdan; lisans kontrol edilmedi).

### 4.3 Veri setleri, lisans, gizlilik

| Veri | Kullanım | Lisans/koşul | Not |
|---|---|---|---|
| IAM Handwriting | HTR ön eğitim | Ticari olmayan araştırma için ücretsiz, kayıt isteniyor ([IAM](https://fki.tic.heia-fr.ch/databases/download-the-iam-handwriting-database)) | TrOCR checkpoint'i zaten IAM ile eğitilmiş |
| Tobacco800 | İmza şablonu | Sayfada lisans yok; atıf var ([TC11](https://tc11.cvc.uab.es/datasets/Tobacco800_1)) | Kaynağa sorarak teyit |
| RVL-CDIP | Şablon | `license: other`, UCSF Legacy Tobacco Document Library ([kart](https://huggingface.co/datasets/chainyo/rvl-cdip/blob/main/README.md)) | Aynı |
| SNLI-TR/MultiNLI-TR | NLI ön ince ayar | GitHub: CC BY-SA 4.0 devralınır ([NLI-TR](https://github.com/boun-tabi/NLI-TR)); HF kartı tutarsız ([HF](https://huggingface.co/datasets/boun-tabi/nli_tr)) | Makine çevirisi; gürültü, alan uyumsuzluğu |
| TQuAD | QA ince ayar | Lisans doğrulanamadı; v2 var ([arXiv](https://arxiv.org/pdf/2111.06476)) | Yedek: SQuAD-TR CC BY-SA 4.0 ([kayıt](https://tulap.cmpe.boun.edu.tr/entities/dataset/5b23d251-715c-49fa-82fd-8acb87ea43b6/full)) |

**U6 gizlilik:** Tobacco800/RVL-CDIP gerçek ABD belgeleri, gerçek imzalar içerir. Seçenekler: (1) yalnızca boş şablon/düzen için kullanıp imzalı alanları kendiniz üretin; (2) 9.1 beyanını revize edin. KVKK'da imzanın statüsünü doğrulayan kaynak bulamadım ([KVKK rehberleri](https://www.kvkk.gov.tr/Icerik/2030/rehberler?page=5)); hukuki yorumu danışmana bırakın.

### 4.4 Etiketleme, önişleme, değerlendirme

- **YOLO:** `.txt`, `sınıf x_merkez y_merkez w h` (normalize). Sınıflar `imzali_alan`, `bos_imza_alani`. [Sapma, küçük] üçüncü sınıf `el_yazisi_serh` önerilir (formda el yazısı bölgesinin nasıl bulunacağı Belirsiz).
- **HTR:** `manifest.jsonl`: `{image, text, writer, font}`.
- **Önişleme riski:** binarizasyon derin OCR/HTR'ı kötüleştirebilir; H1 tüm motorlar için garanti değil. Her motor için {ham, perspektif, +CLAHE, +Sauvola} ablasyonu yapıp motor başına en iyisini seçin.
- **CER/WER:** Levenshtein; Türkçe normalizasyonu (İ/ı) kendi fonksiyonunuzla, `str.lower()` `İ`'yi bozar; `jiwer` önce normalize edilmiş metinle.
- **İmza:** AP@0.5 her sınıf, belge confusion matrix, P/R/F1; test şablonları eğitimde görülmemiş olsun.
- **El yazısı test:** 3 yazar → yazar bazlı bölme (leave-one-writer-out); sonuç "3 yazar üzerinde" diye raporlanır. Sentetik ve gerçek sonuçlar ayrı gösterilir.

## 5. NLP ve chatbot

### 5.1 Çelişki tespiti

3 sınıf: içerme / nötr / çelişki [Öneride]; hedef çelişki F1.

1. **Aday seçimi:** gömme + cosine + ortak varlık; eşik (örnek 0,45) ayarlanacak hiper-parametre.
2. **Nöral kol:** `[CLS] A [SEP] B [SEP]` → BERTurk.
3. **Sembolik kol:** süre→gün (gün/hafta/ay; iş günü ayrımı [Belirsiz]), tutar (`120.000 TL`, `₺120.000,50`), yüzde, tarih; nitelik eşleştirme (anahtar sözcük/lemma); kip karşıtlığı (-meli/-malı ↔ -emez/-amaz).
4. **Füzyon:** girdi `[p_çelişki, p_içerme, p_nötr, cosine, sembolik bayraklar]`, lojistik regresyon/küçük ağaç, validasyonda eğitilir.

**Veri etiketleri:** `label`, `type` (anlamsal/sayısal/tarihsel/kiplik), `source_a/b`, `template_id`, 3 etiketçi oyu. Ön ince ayar: SNLI-TR/MultiNLI-TR alt örneklemi. Aday veri: `Turkish-NLI/legal_nli_TR_V1` (Apache-2.0 etiketli, [HF](https://huggingface.co/Turkish-NLI/legal_nli_TR_V1/commits/main/README.md); içeriği doğrulanmadı).

**Üç risk:** (1) test ≈ 225 çift, ~75 çelişki → bootstrap güven aralığı; (2) dengeli 1:1:1 test yanıltıcı → 100 belgede gerçek dağılımlı P/R ekleyin [Sapma/eksik tamamlama]; (3) şablon sızıntısı → `template_id` grup bazlı bölme. Etiketçiler çift yazarı olduğundan Kappa zayıflar; bağımsız etiketçi ekleyin ya da sınırlılık olarak yazın.

**Donanım:** BERTurk base ~110M parametre; fp16 ile T4 sınıfı GPU'da ince ayar makul görünür; süreyi ölçerek belirleyin.

### 5.2 Chatbot: erişim + extractive QA

- Cümleler/paragraflar gömülür; soruya en yakın k paragraf; BERTurk-QA aday aralık; en yüksek skorlu döner.
- Çok turlu bağlam yok; hesaplama gerektiren sorular cevaplanamaz.
- **Kaynak:** `sentence_id` + sayfa + bbox; UI vurgular.
- **Durumlar:** `answered` / `low_confidence` / `no_answer`.
- **Eşik:** başlangıç×bitiş olasılığı + erişim skoru, validasyonda kalibre; risk–kapsam eğrisi.
- **Cevapsız soru:** TQuAD v1'de yok, v2'de var; formda sürüm [Belirsiz]. v2 ya da kendi cevapsız örnekleriniz.
- **OCR güveni yayılır:** el yazısı/düşük güvenli kaynakta uyarı.
- **Test seti [Eksik]:** sözleşme alanında ≥150–200 soru-cevap (cevaplanabilir + cevapsız) hazırlanmalı.
- EM/F1 normalizasyonu (İ/ı, ekler) önceden kararlaştırılmalı; LLM için halüsinasyon oranı, extractive için yanlış span oranı ayrı raporlanır.

## 6. API, veri tabanı, arayüz

### 6.1 Şema [Varsayım]

```mermaid
erDiagram
    USER ||--o{ DOCUMENT : uploads
    DOCUMENT ||--o{ PAGE : has
    DOCUMENT ||--o{ JOB : has
    PAGE ||--o{ SIGNATURE_FIELD : has
    PAGE ||--o{ TEXT_BLOCK : has
    DOCUMENT ||--o{ SENTENCE : has
    SENTENCE }o--o{ TEXT_BLOCK : "built from"
    DOCUMENT ||--o{ CONTRADICTION : has
    DOCUMENT ||--o{ QA_LOG : has
    USER ||--o{ AUDIT_LOG : produces
```

```sql
users(id, email UNIQUE, password_hash, role, created_at)
documents(id, owner_id, filename, mime, sha256, status, signature_status, created_at)
pages(id, document_id, page_no, image_path, preprocessed_path, width, height)
signature_fields(id, page_id, x1,y1,x2,y2, cls, conf)
text_blocks(id, page_id, x1,y1,x2,y2, source, text, conf, reading_order)
sentences(id, document_id, page_no, text, source, ocr_conf, clause_no)
sentence_blocks(sentence_id, text_block_id)
contradictions(id, document_id, sentence_a, sentence_b, label, p_contradiction, fusion_score, explanation, symbolic_json, involves_handwritten)
jobs(id, document_id, status, stage, error_code, error_message, started_at, finished_at)
qa_logs(id, document_id, user_id, question, answer, status, confidence, evidence_json, created_at)
audit_logs(id, user_id, action, object_type, object_id, ip, created_at)
```

### 6.2 Uç noktalar

| Uç nokta | İstek | Yanıt | Hatalar |
|---|---|---|---|
| POST /auth/login | {email,password} | {access_token,expires_in} | 401, 429 |
| POST /documents (multipart) | file | 201 {id,status:"queued"} | 400 tür, 413 boyut, 422 bozuk |
| GET /documents | — | liste | 401 |
| GET /documents/{id} | — | {id,status,stage,signature_status,pages} | 404, 403 |
| GET /documents/{id}/pages/{n}/image | ?type=original\|clean | görüntü | 404 |
| GET /documents/{id}/signatures | — | {status,fields} | 409 |
| GET /documents/{id}/text | ?source= | {blocks} | 409 |
| GET /documents/{id}/contradictions | ?min_score= | {items} | 409 |
| POST /documents/{id}/ask | {question} | {status,answer,confidence,evidence} | 409 indeks yok, 422 boş soru |
| DELETE /documents/{id} | — | 204 | 404, 403 |
| GET /health | — | {status,models_loaded} | — |

Hata gövdesi: `{"error":{"code":"FILE_TOO_LARGE","message":"..."}}`. Uzun işlemde durum yoklama; WebSocket gerekmez.

### 6.3 Ekranlar

Giriş → Belgelerim (liste, yükleme, durum) → İşlem durumu (aşama çubuğu) → Belge görüntüleyici (imza kutuları yeşil/kırmızı, şerhler mavi, sağ panelde metin) → Rapor (imza durumu, çelişki çiftleri yan yana + gerekçe + "belgede göster") → Soru sor (cevap, kaynak, güven, "bulunamadı") → (isteğe bağlı) JSON/PDF rapor.

### 6.4 Güvenlik

- **Yükleme:** uzantı + magic bytes, boyut/sayfa sınırı, Pillow `MAX_IMAGE_PIXELS`, UUID dosya adı, yükleme dizini web kökü dışında.
- **Auth:** Argon2/bcrypt; kısa ömürlü JWT/oturum; iki rol [Varsayım].
- **Erişim:** her sorguda `owner_id` kontrolü.
- **Log:** aşama/hata/audit; belge içeriği loglanmaz.
- **Veri:** silme uç noktası belge, sayfa, indeks ve DB satırlarını birlikte siler; yalnızca yerel ağ; HF modellerinde `trust_remote_code=True` kullanılmaz.

## 7. Test, değerlendirme, riskler

### 7.1 Test planı

| Bileşen | Birim | Entegrasyon | Uçtan uca |
|---|---|---|---|
| Backend | Şema, yetki, dosya doğrulama | Mock paketlerle yükle→sonuç | 100 belgede 0 çökme |
| Önişleme | Eğik görüntüde hata sınırı | Koordinat hizası UI'da | Ham vs işlenmiş CER |
| İmza | IoU, belge kararı kuralı | PageResult şeması | Belge confusion matrix |
| OCR/HTR | Karakter kümesi, normalizasyon | TextBlock→cümle | CER/WER ayrı |
| Cümle ayırma | Kısaltma, madde numarası | Kaynak etiketi korunur | — |
| Sembolik | Her kural ≥10 olumlu/olumsuz | Füzyona bayrak | Kapsam raporu |
| NLI | Sabit tohum tekrarlanabilirlik | Filtre→NLI→füzyon | Belge düzeyi P/R/F1 |
| QA | Boş/uzun/cevapsız soru | Erişim→QA→kanıt | EM/F1 + risk–kapsam |

### 7.2 Nicel ölçüt ve düzen

- OCR/HTR: CER/WER; yazar ayrık; paired t-test + Wilcoxon [Varsayım].
- İmza: AP@0.5 ≥ %90, belge F1 ≥ %90; test şablonları eğitimde yok.
- Çelişki: P/R/F1 ≥ %85; belge düzeyi gerçek dağılım; bootstrap %95 GA; McNemar; ablasyonlar a–d.
- QA: EM ≥ %62, F1 ≥ %78, < 3 sn (ölçüm kapsamı [Belirsiz]); EM hedefi iddialı olabilir, sonuç dürüstçe raporlanır.
- Tekrarlanabilirlik: tohum, lock dosyası, veri sürüm hash'i.

### 7.3 Riskler

| Risk | Etki | Azaltma |
|---|---|---|
| Sentetik el yazısı aktarılmıyor | HTR hedefi tutmaz | Gerçek 600 satırı erken test, CRNN yedek, yazım düzeltme |
| Matbu/el yazısı bölge ayrımı tanımsız | Hat tıkanır | `el_yazisi_serh` sınıfı veya sezgisel (H2 bake-off) |
| "Aynı konu" eşleşmesi kaçar | Çelişki kaçar | Anahtar sözcük sözlüğü + madde no; kural kapsam testi |
| OCR hatası kararı bozar | Yanlış alarm | Güven eşiği, gürültü ablasyonu |
| NLI verisi küçük/gürültülü | F1 altında | Zor negatifler, Focal Loss, veri artırma |
| Çok model → VRAM/süre | <3 sn tutmaz | Sıralı yükleme, FP16, ONNX/INT8 |
| Entegrasyon sona kalır | Teslim | İskelet F0, aylık demo |
| Tobacco800/RVL-CDIP | Etik/hukuki | Bölüm 4.3 |
| Sınav dönemleri | Gecikme | Sprint, tampon haftalar |

### 7.4 Kapsamı aşabilecekler (yapmayın)

İmza doğrulama/sahtecilik; üretken sohbet botu ve çok turlu diyalog; çok belge arası tutarsızlık; karmaşık tablo çıkarımı; gerçek zamanlı kamera/mobil; çok kullanıcılı üretim ölçeği ve bulut dağıtımı; üç sınıf dışı çelişki türleri; sıfırdan OCR modeli.

### 7.5 Önerideki eksik/belirsiz noktalar

1. Dosya türleri ve sayfa sınırı
2. Matbu/el yazısı bölge ayrımı; şerhin hangi maddeye ait olduğu
3. DB ve kimlik doğrulama gereksinimi
4. Bi-encoder ve NER model adları
5. TQuAD sürümü, cevapsız soru stratejisi, sözleşme QA test seti
6. Gerçek dağılımlı çelişki değerlendirmesi
7. İş istasyonu GPU'ları; "<2 GB VRAM" ölçüm yöntemi
8. GPU bütçesi: TRUBA mı ücretli bulut mu; kaç saat
9. İş günü / takvim günü
10. Belge türleri ve düzen çeşitliliği
11. Ultralytics lisansı ve "SaaS/lisanslama" ifadesi
12. Etiketçi bağımsızlığı (Kappa) ve yazar sayısı
13. Görev dağılımı farkı (U1)

## 8. Özet tablolar

### 8.1 Kişi bazlı

| Kişi | Sorumluluk | Teknolojiler | Çıktılar |
|---|---|---|---|
| Okan | Backend, DB, arayüz, entegrasyon, worker, güvenlik, toplu test | FastAPI, Pydantic, SQLAlchemy+Alembic, SQLite→PostgreSQL, Streamlit, pytest, Git/CI | İskelet (F0), API+OpenAPI, ekranlar, worker, 100 belge betiği, kurulum belgesi |
| Serra | Önişleme, imza, bölge ayrıştırma, OCR, HTR, sentetik veri | OpenCV, scikit-image, YOLO, Tesseract/PaddleOCR/EasyOCR, TrOCR/CRNN, PyTorch, jiwer | `vision` paketi, 1.000 form, 15.600 HTR satırı, ağırlıklar, AP/CER/WER raporu |
| Çağatay | Veri seti, NLI, sembolik katman, füzyon, QA, ablasyon/LLM baseline | BERTurk, Transformers, sentence-transformers, FAISS, regex+NER, scikit-learn, PyTorch | `nlp` paketi, 1.500 çift (Kappa), ağırlıklar, çelişki/QA raporu |

### 8.2 Bileşen bazlı

| Bileşen | Teknoloji | Gerekçe | Alternatif |
|---|---|---|---|
| Backend | FastAPI+Pydantic | Şema=sözleşme | Flask, Django |
| DB | SQLite→PostgreSQL | İlişkisel yapı | MongoDB |
| Arayüz | Streamlit | Hızlı | React, Gradio |
| Kuyruk | jobs tablosu+worker | Basit | Celery+Redis |
| Önişleme | OpenCV+scikit-image | Öneride | — |
| İmza | Ultralytics YOLO | Hızlı | RT-DETR, YOLOX |
| Matbu OCR | Bake-off Tesseract/PaddleOCR/EasyOCR | CER'e göre | TrOCR-printed |
| HTR | TrOCR+CRNN yedek | Öneride | CRNN-CTC |
| NLI | BERTurk | Türkçe, MIT | XLM-R, mDeBERTa |
| Aday filtre | sentence-transformers | Ucuz | BM25+varlık |
| Sembolik | regex+normalleştirici+NER | Deterministik | Morfoloji araçları |
| QA | BERTurk-QA+FAISS | Extractive | mDeBERTa-QA |
| Dağıtım | Yerel çıkarım, bulut eğitim | Gizlilik, maliyet | Tam bulut |

### 8.3 Faz bazlı

| Faz | İşler | Bağımlılık | Ölçüt |
|---|---|---|---|
| F0 (H1–2) | Kurulum, kontratlar, mock, OCR bake-off | — | Mock ile uçtan uca; OCR seçildi |
| F1 (Ay 1–3) | Veri, API/DB/UI v0 | F0 | 1.000 form, 15.600 satır, 1.500 çift, Kappa ≥ 0,80 |
| F2 (Ay 4–5) | Önişleme, imza, cümle ayırma, regex | F1 | AP@0.5 ≥ 0,90; belge F1 ≥ 0,90 |
| F3 (Ay 6–7) | OCR/HTR, SBERT filtre, NLI ince ayar | F2 | Matbu CER < %3; el yazısı CER < %18 |
| F4 (Ay 8–10) | Füzyon, ablasyon, çelişki ekranı | F3, F1 | Çelişki F1 ≥ 0,85, NLI-only'den iyi |
| F5 (Ay 9–11) | QA, arayüz, entegrasyon | F3, F4 | EM ≥ 0,62, F1 ≥ 0,78, < 3 sn |
| F6 (Ay 12) | LLM baseline, 100 belge testi, rapor | Tümü | Ablasyon ve baseline analizleri tamam |

## Notlar

Doğrulanamayanlar: TQuAD lisansı, EasyOCR Türkçe desteği, PyTorch/Transformers tam güncel sürümleri, TRUBA güncel öğrenci kuralları, OCRTurk lisansı, KVKK'da imzanın statüsü. Formdaki akademik atıfların DOI'leri tek tek yeniden doğrulanmadı.
