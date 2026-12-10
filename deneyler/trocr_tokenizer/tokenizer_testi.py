"""TrOCR Türkçe karakter testi (F0 görevi).

Soru: El yazısı modeli microsoft/trocr-base-handwritten Türkçe harfleri
(ç ğ ı İ ö ş ü ve büyükleri) yazabilir mi?

1) Tokenizer testi: her harf/kelime kodlanıp geri çözülünce aynı metin
   çıkıyor mu, kaç parçaya (token) bölünüyor?
2) (İsteğe bağlı, --model ile) Model testi: bilgisayarda yazılmış birkaç
   Türkçe satırı modele okutur, CER hesaplar. Model el yazısı için eğitildiği
   ve Türkçe görmediği için yüksek hata beklenir; amaç başlangıç noktasını
   kaydetmek.

İlk çalıştırmada model internetten iner (~1,3 GB, --model ile).

Kullanım (proje kök klasöründen):
    pip install transformers torch sentencepiece
    python deneyler/trocr_tokenizer/tokenizer_testi.py
    python deneyler/trocr_tokenizer/tokenizer_testi.py --model
Çıktı: ekrana tablo + data/trocr_tokenizer_raporu.md
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from vision.metrics import cer  # noqa: E402

MODEL_ADI = "microsoft/trocr-base-handwritten"

HARFLER = list("çğıöşüÇĞİÖŞÜ")
KELIMELER = ["çiğdem", "IĞDIR", "İstanbul", "ışık", "Şubat", "gözüküyor", "yükümlüdür", "sözleşme"]
SATIRLAR = [
    "Teslim süresi 30 gündür.",
    "Kira bedeli 12.500 TL olarak ödenir.",
    "Şerh: İşçi ücreti ödenmiştir.",
    "Ağustos ayında üçüncü taksit ödenecek.",
]


def tokenizer_testi(tokenizer) -> list[str]:
    rapor = ["## Tokenizer testi", "",
             "| Metin | Token sayısı | Parçalar | Geri çözülen | Aynı mı |",
             "|---|---|---|---|---|"]
    hatali = 0
    for metin in HARFLER + KELIMELER + SATIRLAR:
        kimlikler = tokenizer(metin, add_special_tokens=False)["input_ids"]
        parcalar = tokenizer.convert_ids_to_tokens(kimlikler)
        geri = tokenizer.decode(kimlikler, skip_special_tokens=True)
        ayni = geri == metin
        hatali += not ayni
        rapor.append(f"| {metin} | {len(kimlikler)} | `{' '.join(parcalar)}` | {geri} | {'✅' if ayni else '❌'} |")
        print(f"{metin!r:45} -> {len(kimlikler):2d} token | geri: {geri!r} {'OK' if ayni else 'FARKLI'}")
    unk = getattr(tokenizer, "unk_token_id", None)
    rapor += ["", f"Geri çözmede farklı çıkan: **{hatali}**. Bilinmeyen token kimliği (unk): {unk}.",
              "Not: Tek bir Türkçe harf birden çok tokena bölünüyorsa (ör. 2), model bu harfi "
              "yazabilir ama öğrenmesi daha zordur; ince ayar verisinde bu harflerin bol olması gerekir."]
    return rapor


def satir_resmi(metin: str):
    """Bir satırı beyaz zemine siyah yazıyla çizer (bilgisayar yazısı, el yazısı değil)."""
    from PIL import Image, ImageDraw, ImageFont

    for yol in ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf"]:
        if Path(yol).is_file():
            font = ImageFont.truetype(yol, 40)
            break
    else:
        font = ImageFont.load_default()
    genislik = int(font.getlength(metin)) + 40
    resim = Image.new("RGB", (genislik, 70), "white")
    ImageDraw.Draw(resim).text((20, 12), metin, font=font, fill="black")
    return resim


def model_testi(processor) -> list[str]:
    from transformers import VisionEncoderDecoderModel

    model = VisionEncoderDecoderModel.from_pretrained(MODEL_ADI)
    rapor = ["", "## Model testi (eğitilmemiş, bilgisayar yazısı satırlar)", "",
             "| Doğru metin | Model çıktısı | CER |", "|---|---|---|"]
    for metin in SATIRLAR:
        piksel = processor(images=satir_resmi(metin), return_tensors="pt").pixel_values
        uretilen = model.generate(piksel, max_new_tokens=64)
        tahmin = processor.batch_decode(uretilen, skip_special_tokens=True)[0]
        hata = cer(metin, tahmin)
        rapor.append(f"| {metin} | {tahmin} | %{hata*100:.1f} |")
        print(f"{metin!r} -> {tahmin!r} (CER %{hata*100:.1f})")
    return rapor


def main() -> None:
    ayr = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayr.add_argument("--model", action="store_true", help="modeli de indirip satır okut")
    args = ayr.parse_args()

    from transformers import TrOCRProcessor

    processor = TrOCRProcessor.from_pretrained(MODEL_ADI)
    rapor = [f"# TrOCR Türkçe testi ({MODEL_ADI})", ""] + tokenizer_testi(processor.tokenizer)
    if args.model:
        rapor += model_testi(processor)

    cikti = Path("data/trocr_tokenizer_raporu.md")
    cikti.parent.mkdir(exist_ok=True)
    cikti.write_text("\n".join(rapor) + "\n", encoding="utf-8")
    print(f"\nRapor kaydedildi: {cikti}")


if __name__ == "__main__":
    main()
