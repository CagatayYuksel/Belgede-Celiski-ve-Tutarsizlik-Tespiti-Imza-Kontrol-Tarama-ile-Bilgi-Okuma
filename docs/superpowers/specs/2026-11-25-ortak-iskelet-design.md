# Ortak İskelet: Tasarım (onaylandı, 2026-11-25)

## Amaç ve neden
TÜBİTAK 2209-A projesi (Türkçe resmi belgelerde çelişki/tutarsızlık tespiti) için üç kişinin paralel çalışabileceği ortak depo iskeleti. Serra (görüntü/OCR/HTR/imza), Okan (backend/DB/arayüz/entegrasyon) ve Çağatay (NLP), modeller hazır olmadan uçtan uca akışı mock'larla çalıştırabilmeli. Görev dağılımı: bizim bölüşüm (formdaki İP tablosundan bilinçli sapma, planda U1).

## Hedefler
- Tek depo, tek `pyproject.toml`.
- Paylaşılan `contracts` paketi (Pydantic): `PageResult`, `Sentence`, `ContradictionPair`, `AnswerResult`; tek doğru kaynak.
- `vision` ve `nlp` paketleri sözleşmeye uyan mock fonksiyonlar sunar.
- `backend` (FastAPI + DB + worker) ve `ui` (Streamlit) için boş ama çalışan iskelet.
- Sözleşme testleri: mock çıktıları şemaya uyuyor mu.
- README: sahiplik ve çalıştırma.

## Hedef olmayanlar
Gerçek model, eğitim, OCR/NLI/YOLO kodu, kimlik doğrulama ayrıntısı, dağıtım.

## Yaklaşımlar
1. **Tek depo + contracts paketi + mock'lar (seçildi):** sözleşmeler kaymaz, paralel çalışma mümkün.
2. Kişi başına ayrı depo: sözleşmeler kayar, entegrasyon zor.
3. Yalnızca JSON Schema: Pydantic iki yerde yeniden yazılır.

## Yapı
```
contracts/  vision/  nlp/  backend/  ui/  tests/  docs/  README.md
```

## Kararlar (hepsi onaylandı)
- Dosya biçimi JPG/PNG/PDF. **Sayfa sınırı yok**; worker sayfaları tek tek işler ve her sayfadan sonra ilerlemeyi DB'ye yazar. İsteğe bağlı üst sınır ortam değişkeniyle, varsayılan sınırsız.
- Koordinatlar önişlenmiş görüntü uzayında.
- Cümle birimi tek cümle; `clause_no` madde numarasını taşır.
- Python 3.11 veya 3.12 (kurulu olan). `git init` + `.gitignore`.
- Uzun belgelerde cümle çiftleri kareli artar; aday filtre (benzerlik) zorunlu. Bu NLP adımında ele alınır, iskeleti etkilemez.

## Uygulayıcıya bırakılanlar
Paket yöneticisi (pip/uv), lint/format araçları, DB tablo ayrıntıları (SQLite başlangıç).
