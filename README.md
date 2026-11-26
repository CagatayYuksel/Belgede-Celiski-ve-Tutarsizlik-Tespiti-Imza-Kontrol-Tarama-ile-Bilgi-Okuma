# 📄 Belge Analiz ve Doğrulama Sistemi

Bu proje; belgelerdeki çelişki ve tutarsızlıkların tespit edilmesi, imza kontrolü ve taranmış belgelerden bilgi okunması süreçlerini yapay zekâ destekli olarak otomatikleştirmeyi amaçlar.

## 🚀 Özellikler

- **Çelişki ve Tutarsızlık Tespiti:** BERT tabanlı doğal dil işleme yöntemleriyle belgelerdeki anlamsal çelişkileri ve tutarsızlıkları belirleme.
- **İmza Kontrolü:** Görüntü işleme teknikleriyle belgelerdeki imza alanlarını tespit etme ve analiz etme.
- **OCR ile Bilgi Okuma:** Taranmış belgelerden metinleri ve önemli bilgileri çıkarma.
- **Belge Analizi:** Çıkarılan bilgileri analiz ederek belge içeriğinin tutarlılığını değerlendirme.

## 🛠️ Kullanılan Teknolojiler

- Python
- BERT (Doğal Dil İşleme)
- OpenCV (Görüntü İşleme)
- OCR (Optik Karakter Tanıma)
- Makine Öğrenmesi ve Yapay Zekâ

## 🎯 Amaç

Belge inceleme süreçlerini otomatikleştirmek, manuel kontrol ihtiyacını azaltmak ve belgelerdeki bilgi tutarsızlıklarının daha hızlı tespit edilmesini sağlamak.

## ⚙️ Kurulum

Gerekenler: **Python 3.11 veya 3.12** ve **Git**. Komutlar Windows PowerShell içindir.

```powershell
git clone https://github.com/CagatayYuksel/Belgede-Celiski-ve-Tutarsizlik-Tespiti-Imza-Kontrol-Tarama-ile-Bilgi-Okuma.git
cd Belgede-Celiski-ve-Tutarsizlik-Tespiti-Imza-Kontrol-Tarama-ile-Bilgi-Okuma
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m pytest -v
```

Her yeni terminalde önce sanal ortamı etkinleştirin (`.\.venv\Scripts\Activate.ps1`).

## 📌 Proje Durumu

Geliştirme aşamasındadır.
