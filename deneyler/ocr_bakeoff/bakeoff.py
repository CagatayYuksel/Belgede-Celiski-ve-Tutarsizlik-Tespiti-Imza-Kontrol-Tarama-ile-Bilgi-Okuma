"""Matbu OCR karşılaştırması: Tesseract / EasyOCR / PaddleOCR.

Her motoru aynı sayfalarda, istenen önişleme hatlarıyla çalıştırır,
CER/WER hesaplar ve rapor yazar.
Kurulu olmayan motor atlanır (hata vermez), raporda "kurulu değil" yazar.

Önce sayfaları üretin:
    python deneyler/ocr_bakeoff/sayfa_uret.py --adet 20
Sonra:
    python deneyler/ocr_bakeoff/bakeoff.py
    python deneyler/ocr_bakeoff/bakeoff.py --motorlar tesseract easyocr
    python deneyler/ocr_bakeoff/bakeoff.py --onisleme ham median clahe golge golge_otsu

Çıktı: data/ocr_bakeoff/sonuclar.csv ve data/ocr_bakeoff/rapor.md
"""

import argparse
import csv
import shutil
import sys
import time
from pathlib import Path

import cv2
import numpy as np

# Script doğrudan çalıştırıldığında proje kökünü bulabilsin
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from vision.metrics import cer, duzenleme_uzakligi, normalize, wer  # noqa: E402
from vision.onisleme import HATLAR, uygula  # noqa: E402

WINDOWS_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


# ---------------------------------------------------------------- motorlar
def tesseract_hazirla():
    import pytesseract

    if not shutil.which("tesseract") and WINDOWS_TESSERACT.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_TESSERACT)
    if "tur" not in pytesseract.get_languages():
        raise RuntimeError("Tesseract Türkçe dil paketi (tur) kurulu değil")

    def oku(gri: np.ndarray) -> str:
        # --psm 6: sayfayı tek bir metin bloğu kabul et
        return pytesseract.image_to_string(gri, lang="tur", config="--psm 6")

    return oku


def easyocr_hazirla():
    import easyocr

    okuyucu = easyocr.Reader(["tr"], gpu=False, verbose=False)

    def oku(gri: np.ndarray) -> str:
        # paragraph=False: her satır ayrı; yukarıdan aşağı sıralı gelir
        return "\n".join(okuyucu.readtext(gri, detail=0, paragraph=False))

    return oku


def paddleocr_hazirla():
    from paddleocr import PaddleOCR

    try:  # PaddleOCR 3.x
        motor = PaddleOCR(lang="tr", use_doc_orientation_classify=False,
                          use_doc_unwarping=False, use_textline_orientation=False)
    except TypeError:  # PaddleOCR 2.x
        motor = PaddleOCR(lang="tr", show_log=False)

    def oku(gri: np.ndarray) -> str:
        renkli = cv2.cvtColor(gri, cv2.COLOR_GRAY2BGR)  # PaddleOCR 3 kanal bekler
        if hasattr(motor, "predict"):
            sonuc = motor.predict(renkli)
            return "\n".join(t for s in sonuc for t in s["rec_texts"])
        sonuc = motor.ocr(renkli)
        return "\n".join(satir[1][0] for sayfa in sonuc if sayfa for satir in sayfa)

    return oku


MOTORLAR = {
    "tesseract": tesseract_hazirla,
    "easyocr": easyocr_hazirla,
    "paddleocr": paddleocr_hazirla,
}


# ---------------------------------------------------------------- ölçüm
def toplu(satirlar: list[dict], anahtar_ref: str, anahtar_tah: str, **ayar) -> tuple[float, float]:
    """Tüm sayfalar üzerinden toplam CER ve WER (uzun sayfa daha çok ağırlık taşır)."""
    c_hata = c_top = w_hata = w_top = 0
    for s in satirlar:
        r, t = normalize(s[anahtar_ref], **ayar), normalize(s[anahtar_tah], **ayar)
        c_hata += duzenleme_uzakligi(r, t)
        c_top += len(r)
        w_hata += duzenleme_uzakligi(r.split(), t.split())
        w_top += len(r.split())
    return c_hata / max(c_top, 1), w_hata / max(w_top, 1)


def bir_deney(oku, motor_adi: str, set_adi: str, hat: str, sayfalar: list[Path], veri: Path) -> list[dict]:
    """Tek motor + tek set + tek önişleme hattı için tüm sayfaları okur ve ölçer."""
    satirlar = []
    cikti_dir = veri / "ciktilar" / motor_adi / set_adi / hat
    cikti_dir.mkdir(parents=True, exist_ok=True)
    for yol in sayfalar:
        ref = yol.with_suffix(".gt.txt").read_text(encoding="utf-8")
        gri = uygula(cv2.imread(str(yol), cv2.IMREAD_GRAYSCALE), hat)
        bas = time.perf_counter()
        tah = oku(gri)
        sure = time.perf_counter() - bas
        satir = {
            "motor": motor_adi, "set": set_adi, "onisleme": hat, "sayfa": yol.name,
            "cer": round(cer(ref, tah), 4), "wer": round(wer(ref, tah), 4),
            "sure_sn": round(sure, 2), "ref": ref, "tahmin": tah,
        }
        satirlar.append(satir)
        print(f"[{motor_adi}/{set_adi}/{hat}] {yol.name}: CER={satir['cer']:.3f} "
              f"WER={satir['wer']:.3f} ({sure:.1f} sn)")
        (cikti_dir / f"{yol.stem}.txt").write_text(tah, encoding="utf-8")
    return satirlar


def main() -> None:
    ayr = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayr.add_argument("--veri", default="data/ocr_bakeoff")
    ayr.add_argument("--motorlar", nargs="+", default=list(MOTORLAR), choices=list(MOTORLAR))
    ayr.add_argument("--setler", nargs="+", default=["temiz", "bozuk"])
    ayr.add_argument("--onisleme", nargs="+", default=["ham", "golge"], choices=list(HATLAR),
                     help="vision/onisleme.py içindeki hat adları")
    args = ayr.parse_args()

    veri = Path(args.veri)
    tum_satirlar, ozet, notlar = [], [], []

    for motor_adi in args.motorlar:
        try:
            oku = MOTORLAR[motor_adi]()
        except Exception as hata:  # kurulu değil ya da başlatılamadı
            print(f"[{motor_adi}] atlandı: {hata}")
            notlar.append(f"- **{motor_adi}** çalıştırılamadı: `{hata}`")
            continue

        for set_adi in args.setler:
            sayfalar = sorted((veri / set_adi).glob("sayfa_*.png"))
            if not sayfalar:
                raise SystemExit(f"{veri / set_adi} içinde sayfa yok. Önce sayfa_uret.py çalıştırın.")
            for hat in args.onisleme:
                satirlar = bir_deney(oku, motor_adi, set_adi, hat, sayfalar, veri)
                kati = toplu(satirlar, "ref", "tahmin")
                gevsek = toplu(satirlar, "ref", "tahmin", kucuk_harf=True, noktalama_sil=True)
                ozet.append({
                    "motor": motor_adi, "set": set_adi, "onisleme": hat, "sayfa": len(satirlar),
                    "cer": kati[0], "wer": kati[1], "cer_gevsek": gevsek[0], "wer_gevsek": gevsek[1],
                    "sure": sum(s["sure_sn"] for s in satirlar) / len(satirlar),
                })
                tum_satirlar.extend(satirlar)

    with open(veri / "sonuclar.csv", "w", newline="", encoding="utf-8-sig") as f:
        alanlar = ["motor", "set", "onisleme", "sayfa", "cer", "wer", "sure_sn"]
        yazici = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        yazici.writeheader()
        yazici.writerows(tum_satirlar)

    rapor = ["# OCR karşılaştırma sonucu", "",
             "Katı: büyük/küçük harf ve noktalama hata sayılır. "
             "Gevşek: Türkçe küçük harf + noktalama silinmiş.", "",
             "| Motor | Set | Önişleme | Sayfa | CER | WER | CER (gevşek) | WER (gevşek) | sn/sayfa |",
             "|---|---|---|---|---|---|---|---|---|"]
    for o in ozet:
        rapor.append(f"| {o['motor']} | {o['set']} | {o['onisleme']} | {o['sayfa']} | %{o['cer']*100:.2f} | %{o['wer']*100:.2f} "
                     f"| %{o['cer_gevsek']*100:.2f} | %{o['wer_gevsek']*100:.2f} | {o['sure']:.1f} |")
    if notlar:
        rapor += ["", "## Çalıştırılamayan motorlar", *notlar]
    rapor += ["", "Hedef (öneri formu): matbu CER < %3."]
    (veri / "rapor.md").write_text("\n".join(rapor) + "\n", encoding="utf-8")
    print("\n".join(rapor))
    print(f"\nKaydedildi: {veri / 'sonuclar.csv'} ve {veri / 'rapor.md'}")


if __name__ == "__main__":
    main()
