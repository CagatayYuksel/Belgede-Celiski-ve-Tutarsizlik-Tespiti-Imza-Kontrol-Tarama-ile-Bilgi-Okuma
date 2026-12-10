"""OCR karşılaştırması (bake-off) için kurgusal Türkçe belge sayfaları üretir.

Her sayfanın doğru metni (ground truth) bilindiği için OCR çıktısı ile
karşılaştırıp CER/WER hesaplayabiliriz. Tüm içerik kurgusaldır, gerçek kişi
verisi yoktur.

İki sürüm üretilir:
  temiz/  : düz, gürültüsüz tarama gibi
  bozuk/  : hafif eğik, gölgeli, gürültülü, bulanık (telefonla çekilmiş gibi)

Kullanım (proje kök klasöründen):
    python deneyler/ocr_bakeoff/sayfa_uret.py --adet 20
Çıktı: data/ocr_bakeoff/temiz/sayfa_01.png + sayfa_01.gt.txt ...
"""

import argparse
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GENISLIK, YUKSEKLIK = 1654, 2339  # A4, 200 DPI
KENAR = 140

BASLIKLAR = [
    "HİZMET SÖZLEŞMESİ",
    "KİRA SÖZLEŞMESİ",
    "TAAHHÜTNAME",
    "DİLEKÇE",
    "SATIŞ SÖZLEŞMESİ",
    "GİZLİLİK SÖZLEŞMESİ",
]

MADDELER = [
    "Teslim süresi sözleşmenin imzalanmasından itibaren {gun} gündür.",
    "Aylık kira bedeli {tutar} TL olup her ayın {ayin_gunu}. gününe kadar ödenir.",
    "Yüklenici, işi {tarih} tarihine kadar eksiksiz teslim etmekle yükümlüdür.",
    "Gecikme hâlinde her gün için sözleşme bedelinin %{yuzde} oranında ceza uygulanır.",
    "Taraflar arasındaki yazışmalar {eposta} adresi üzerinden yapılır.",
    "Kiracı, taşınmazı kiraya verenin yazılı izni olmadan devredemez.",
    "Sözleşme süresi {ay} ay olup taraflarca uzatılabilir.",
    "Ödeme, fatura tarihinden itibaren {gun} iş günü içinde yapılmalıdır.",
    "Uyuşmazlık hâlinde Çorum ve Iğdır mahkemeleri ile icra daireleri yetkilidir.",
    "Hizmet bedeli olan {tutar} TL'ye KDV dâhil değildir.",
    "Güvence bedeli {tutar} TL olarak belirlenmiş ve peşin tahsil edilmiştir.",
    "İşçi, haftalık {saat} saati aşan çalışmalar için ücret talep edebilir.",
    "Şirket, gizli bilgileri üçüncü kişilerle paylaşamaz.",
    "Fesih bildirimi en az {gun} gün önceden yazılı olarak yapılmalıdır.",
    "Ürünlerin ayıplı çıkması hâlinde değişim {gun} gün içinde ücretsiz yapılır.",
    "Bu sözleşme {tarih} tarihinde iki nüsha olarak düzenlenmiştir.",
    "Öğrenci, staj süresince işyeri kurallarına uymakla yükümlüdür.",
    "Satıcı, ürünü {tarih} tarihinde alıcının İstanbul'daki adresine gönderir.",
]

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# Windows, Linux ve macOS'ta sık bulunan Türkçe karakterli yazı tipleri.
YAZI_TIPLERI = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/times.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]


def yazi_tiplerini_bul() -> list[str]:
    bulunan = [y for y in YAZI_TIPLERI if Path(y).is_file()]
    if not bulunan:
        raise SystemExit("Türkçe destekli bir yazı tipi bulunamadı; YAZI_TIPLERI listesine ekleyin.")
    return bulunan


def rastgele_tarih(rnd: random.Random) -> str:
    gun, ay, yil = rnd.randint(1, 28), rnd.randint(1, 12), rnd.choice([2026, 2027])
    if rnd.random() < 0.5:
        return f"{gun:02d}.{ay:02d}.{yil}"
    return f"{gun} {AYLAR[ay - 1]} {yil}"


def madde_doldur(sablon: str, rnd: random.Random) -> str:
    return sablon.format(
        gun=rnd.choice([7, 10, 15, 30, 45, 60, 90]),
        tutar=f"{rnd.randint(5, 450) * 1000:,}".replace(",", "."),
        ayin_gunu=rnd.randint(1, 28),
        tarih=rastgele_tarih(rnd),
        yuzde=rnd.choice(["0,5", "1", "2", "3"]),
        eposta=rnd.choice(["destek@ornekfirma.com.tr", "hukuk@deneme.org"]),
        ay=rnd.choice([6, 12, 24, 36]),
        saat=rnd.choice([40, 45]),
    )


def satirlara_bol(metin: str, font: ImageFont.FreeTypeFont, genislik: int) -> list[str]:
    """Uzun bir cümleyi sayfa genişliğine sığacak satırlara böler."""
    satirlar, simdiki = [], ""
    for kelime in metin.split():
        deneme = f"{simdiki} {kelime}".strip()
        if font.getlength(deneme) <= genislik:
            simdiki = deneme
        else:
            satirlar.append(simdiki)
            simdiki = kelime
    if simdiki:
        satirlar.append(simdiki)
    return satirlar


def sayfa_ciz(rnd: random.Random, yazi_tipi: str) -> tuple[Image.Image, list[str]]:
    resim = Image.new("L", (GENISLIK, YUKSEKLIK), 255)
    ciz = ImageDraw.Draw(resim)
    baslik_font = ImageFont.truetype(yazi_tipi, 46)
    govde_font = ImageFont.truetype(yazi_tipi, rnd.choice([30, 32, 34]))
    satir_araligi = int(govde_font.size * 1.6)

    satirlar = [rnd.choice(BASLIKLAR)]
    y = KENAR
    ciz.text((KENAR, y), satirlar[0], font=baslik_font, fill=0)
    y += 110

    maddeler = rnd.sample(MADDELER, k=rnd.randint(7, 10))
    for no, sablon in enumerate(maddeler, start=1):
        cumle = f"Madde {no} - {madde_doldur(sablon, rnd)}"
        for satir in satirlara_bol(cumle, govde_font, GENISLIK - 2 * KENAR):
            if y > YUKSEKLIK - KENAR - satir_araligi:
                break
            ciz.text((KENAR, y), satir, font=govde_font, fill=0)
            satirlar.append(satir)
            y += satir_araligi
        y += satir_araligi // 3
    return resim, satirlar


def boz(gri: np.ndarray, rnd: random.Random) -> np.ndarray:
    """Telefonla çekilmiş gibi: eğim, gölge, bulanıklık, gürültü, JPEG sıkıştırma."""
    h, w = gri.shape
    aci = rnd.uniform(-3, 3)
    matris = cv2.getRotationMatrix2D((w / 2, h / 2), aci, 1.0)
    sonuc = cv2.warpAffine(gri, matris, (w, h), borderValue=235).astype(np.float32)

    # Soldan sağa (ya da tersi) azalan gölge
    golge = np.linspace(rnd.uniform(0.55, 0.75), 1.0, w, dtype=np.float32)
    if rnd.random() < 0.5:
        golge = golge[::-1]
    sonuc *= golge[np.newaxis, :]

    sonuc = cv2.GaussianBlur(sonuc, (3, 3), rnd.uniform(0.5, 1.2))
    np_rnd = np.random.default_rng(rnd.randint(0, 10**6))
    sonuc += np_rnd.normal(0, rnd.uniform(6, 12), sonuc.shape)
    sonuc = np.clip(sonuc, 0, 255).astype(np.uint8)

    _, jpeg = cv2.imencode(".jpg", sonuc, [cv2.IMWRITE_JPEG_QUALITY, rnd.randint(55, 75)])
    return cv2.imdecode(jpeg, cv2.IMREAD_GRAYSCALE)


def main() -> None:
    ayr = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayr.add_argument("--adet", type=int, default=20)
    ayr.add_argument("--cikti", default="data/ocr_bakeoff")
    ayr.add_argument("--tohum", type=int, default=42, help="aynı tohum = aynı sayfalar")
    args = ayr.parse_args()

    rnd = random.Random(args.tohum)
    yazi_tipleri = yazi_tiplerini_bul()
    temiz_dir, bozuk_dir = Path(args.cikti, "temiz"), Path(args.cikti, "bozuk")
    temiz_dir.mkdir(parents=True, exist_ok=True)
    bozuk_dir.mkdir(parents=True, exist_ok=True)

    for i in range(1, args.adet + 1):
        resim, satirlar = sayfa_ciz(rnd, rnd.choice(yazi_tipleri))
        ad = f"sayfa_{i:02d}"
        metin = "\n".join(satirlar) + "\n"
        resim.save(temiz_dir / f"{ad}.png")
        cv2.imwrite(str(bozuk_dir / f"{ad}.png"), boz(np.array(resim), rnd))
        for klasor in (temiz_dir, bozuk_dir):
            (klasor / f"{ad}.gt.txt").write_text(metin, encoding="utf-8")

    print(f"{args.adet} sayfa üretildi -> {temiz_dir} ve {bozuk_dir}")
    print("Kullanılan yazı tipleri:", ", ".join(Path(y).name for y in yazi_tipleri))


if __name__ == "__main__":
    main()
