# Serra: 1–3. hafta çalışma notları

Kapsam: Teknik planın F0 fazı (hafta 1–2) ve Aşama 0 öğrenme hedefleri, ayrıca
3. haftada başlayan önişleme. Sahiplik: `vision` paketi.

## Görev listesi

| # | Görev | Durum | Nerede |
|---|---|---|---|
| 1 | Ortam kurulumu, OpenCV ile gri tonlama + kutu çizme | ✅ betik hazır | `deneyler/hafta1/gri_ve_kutu.py` |
| 2 | Türkçe uyumlu CER/WER ölçütü | ✅ | `vision/metrics.py` |
| 3 | Bake-off için ≥20 kurgusal sayfa (temiz + bozuk) | ✅ | `deneyler/ocr_bakeoff/sayfa_uret.py` |
| 4 | OCR bake-off: Tesseract | ✅ ölçüldü (aşağıda) | `deneyler/ocr_bakeoff/bakeoff.py` |
| 5 | OCR bake-off: EasyOCR, PaddleOCR | ⬜ yerel bilgisayarda çalıştırılacak | aynı betik |
| 6 | Önişleme ilk sürüm (gürültü, gölge, CLAHE, Otsu) | ✅ | `vision/onisleme.py` |
| 7 | TrOCR Türkçe karakter (tokenizer) testi | ⬜ yerel bilgisayarda çalıştırılacak | `deneyler/trocr_tokenizer/tokenizer_testi.py` |
| 8 | IAM Handwriting Database kaydı | ⬜ elle | https://fki.tic.heia-fr.ch/databases/download-the-iam-handwriting-database |
| 9 | 5 eğik/gölgeli belge fotoğrafı çekmek | ⬜ elle | `data/fotolar/` (Git'e girmez) |
| 10 | Roboflow hesabı, 10 görüntüde YOLO etiketi denemesi | ⬜ elle | — |
| 11 | Şema dondurma toplantısı (Okan, Çağatay) | ⬜ | `contracts/models.py` |

## Kurulum (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,vision]"
python -m pytest -v
```

Tesseract ayrıca kurulur (Python paketi değildir). Windows için UB Mannheim
kurulum dosyası kullanılır; kurulumda **Turkish** dil paketi işaretlenmelidir.
Kurulum `C:\Program Files\Tesseract-OCR` klasörüne yapılırsa betik onu kendisi bulur.

İsteğe bağlı motorlar (büyük paketler):

```powershell
pip install easyocr
pip install paddlepaddle paddleocr
```

## Bake-off nasıl çalıştırılır

```powershell
python deneyler/ocr_bakeoff/sayfa_uret.py --adet 20
python deneyler/ocr_bakeoff/bakeoff.py --onisleme ham median clahe golge golge_otsu
```

Sonuç `data/ocr_bakeoff/rapor.md` ve `sonuclar.csv` dosyalarına yazılır.
`data/` klasörü `.gitignore` içinde; üretilen görüntüler depoya girmez,
aynı `--tohum` ile herkes aynı sayfaları yeniden üretebilir.

## İlk sonuçlar: Tesseract 5.3.4 (`tur`), 20 sayfa

Katı ölçüm: büyük/küçük harf ve noktalama hata sayılır.

| Set | Önişleme | CER | WER | sn/sayfa |
|---|---|---|---|---|
| temiz | ham | %0,31 | %1,21 | 0,3 |
| temiz | golge | %0,33 | %1,57 | 0,3 |
| bozuk | ham | %122,32 | %322,88 | 1,6 |
| bozuk | median | %99,38 | %242,78 | 1,3 |
| bozuk | clahe | %469,46 | %1159,39 | 4,5 |
| bozuk | **golge** | **%0,35** | **%1,67** | 0,4 |
| bozuk | golge_otsu | %0,43 | %2,17 | 0,3 |

Gözlemler:

- Temiz taramada Tesseract hedefin (CER < %3) çok altında.
- Bozuk sayfalarda (gölge + gürültü + eğim + JPEG) ham görüntüde Tesseract
  metin yerine gürültüyü okuyor; CER %100'ün üstüne çıkıyor (fazladan
  karakter ürettiği için).
- **Gölge düzeltme + medyan filtre** hatayı temiz sayfa düzeyine indiriyor.
  Bu, önerideki H1 hipotezini (önişleme OCR hatasını azaltır) destekleyen
  ilk bulgu.
- **CLAHE tek başına zararlı**: gürültüyü büyütüyor. Planda uyarıldığı gibi,
  önişleme adımları her motor için ayrı ayrı ölçülmeli.
- Otsu ile ikili görüntü Tesseract'ta küçük bir fark yaratıyor; derin
  öğrenme tabanlı motorlarda (EasyOCR, PaddleOCR, TrOCR) ikili görüntü
  daha zararlı olabilir, ölçülmeli.

Sınırlılıklar: sayfalar bilgisayarda üretildi ve bozulmalar yapay. Eğim ±3°
ile sınırlı; perspektif bozulması (fotoğrafın yandan çekilmesi) henüz yok.
Gerçek fotoğraflarla (görev 9) aynı ölçüm tekrarlanmalı. Yazı tipleri
işletim sistemine göre değişir (Linux: DejaVu, Liberation; Windows: Arial,
Times, Calibri), bu yüzden sayılar bilgisayardan bilgisayara biraz oynar.

## Sonraki adımlar (hafta 3+)

1. EasyOCR ve PaddleOCR'ı aynı sayfalarda ölçüp motoru seçmek.
2. TrOCR tokenizer testi sonucunu bu dosyaya eklemek.
3. Gerçek fotoğraflarda ölçüm; perspektif düzeltmeyi (`findContours` +
   `getPerspectiveTransform`) `vision/onisleme.py`'ye eklemek.
4. Seçilen motor ve önişleme hattını `vision/api.py` içindeki
   `process_page` fonksiyonuna bağlamak (mock yerine gerçek OCR).
