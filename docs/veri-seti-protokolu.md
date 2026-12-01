# Çelişki Veri Seti: Etiketleme Protokolü (taslak)

Tarih: 2026-12-01. Sahibi: Çağatay. Durum: taslak, tartışılan kurallar yazıldı, açık maddeler en altta.

Her örnek bir **cümle çifti**dir: A ve B. Çiftlerde gerçek kişi adı, kimlik numarası veya gerçek belgeden alınmış cümle kullanılmaz; cümleler uydurmadır.

## 1. Etiketler

| Etiket | Anlamı |
|---|---|
| **çelişki** | A ve B aynı anda doğru olamaz |
| **içerme** | A doğruysa B de doğrudur |
| **nötr** | A doğruysa B hakkında bir şey söyleyemeyiz |

**Yön kuralı:** Etiketi şu soruyla ver: *A doğruysa B için ne söyleyebilirim?* Yön önemlidir; A ile B yer değiştirince etiket değişebilir.

- A: "Maaşlar ayın 15'inde yatar." B: "Maaşlar her ay yatar." → **içerme**
- A: "Maaşlar her ay yatar." B: "Maaşlar ayın 15'inde yatar." → **nötr**
- A: "Teslim süresi en fazla 30 gündür." B: "Teslim 20 günde yapılır." → **nötr**

## 2. Çelişki türü (yalnızca çelişki etiketli çiftlerde)

Tür, çelişkiyi doğuran **farka** göre belirlenir. Sırayla bak:

1. Fark bir **tarih** ise → **tarihsel**
2. Fark bir **sayı, tutar, yüzde veya süre** ise → **sayısal**
3. Cümlelerden birinde **açık bir kip ifadesi** varsa (-malı/-meli, zorunda, yasak, -abilir, -emez/-amaz) → **kiplik**
4. Diğer her durum (bir şeyin var/yok olması, farklı yöntem, doğrudan olumsuzlama) → **anlamsal**

| Çift | Etiket | Tür |
|---|---|---|
| "Ödemeler 21'inde yapılır." / "Ödemeler 15'inde yapılır." | çelişki | tarihsel |
| "Gecikme cezası aylık %2'dir." / "Gecikmede aylık %5 ceza uygulanır." | çelişki | sayısal |
| "Yarın ödeme yapılmalıdır." / "Yarın ödeme yapılmak zorunda değildir." | çelişki | kiplik |
| "Ödeme peşin yapılır." / "Ödeme 12 taksitle yapılır." | çelişki | anlamsal |
| "Kiracı depozito öder." / "Kiracıdan depozito alınmaz." | çelişki | anlamsal (açık kip ifadesi yok) |
| "Aidat kira bedeline dahildir." / "Aidatı kiracı ayrıca öder." | çelişki | anlamsal |

## 3. Net / belirsiz bayrağı

Her çifte bir bayrak konur.

- **net:** Etiket yalnızca bu iki cümleye bakarak belirlenebilir.
- **belirsiz:** Etiket yalnızca bu iki cümleden belirlenemez. İki neden olabilir:
  - **Konu belli değil.** İki cümlenin aynı şeyden söz ettiği açık değil. Örnek: "Ödemeler 21'inde yapılır." / "Ödemeler 15'inde yapılır." (iki farklı ödeme olabilir)
  - **Koşul var.** Cümlelerden biri, gerçekleşip gerçekleşmediğini bilmediğimiz bir koşula bağlı. Örnek: "Kira artışı yılda bir kez yapılır." / "Enflasyon %50'yi aşarsa kira artışı altı ayda bir yapılabilir."

Konuyu net yapmak için çift yazarken konu cümlede açık söylenir: "Kira ödemesi her ayın 15'inde yapılır." / "Kira ödemesi her ayın 21'inde yapılır."

## 4. Belirsiz çiftlerin kullanımı

- **Eğitim ve test setine girmezler.**
- Ayrı, küçük bir sette tutulur ve yalnızca ölçüm için kullanılır.

## 5. Sistemde karşılığı

Bu protokol veri içindir. Sistem çelişki bildirirken iki seviye kullanır:
- **Kesin çelişki:** İki cümlenin ortak bir konusu (varlığı) var ve değerleri farklı.
- **Olası çelişki:** Değerler farklı ama ortak konu kesin değil; düşük güvenle, "bakmanız önerilir" diye gösterilir.

## 6. Açık maddeler (karar bekliyor)

- 1.500 çiftin nasıl üretileceği (şablon, elle yazma, karışık) ve dağılımı (etiket ve tür başına kaç çift).
- Kaç kişinin etiketleyeceği ve Kappa'nın nasıl ölçüleceği.
- Olumsuzluk, "en az / en fazla", "hariç / dışında" gibi ifadeler için ek kurallar.
- Ön ince ayar verisi ve lisansı (plan: SNLI-TR / MultiNLI-TR alt örneklemi).
