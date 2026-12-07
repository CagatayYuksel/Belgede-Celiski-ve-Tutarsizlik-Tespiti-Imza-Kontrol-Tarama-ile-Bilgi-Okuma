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

## 6. Kapsam ve üretim (kararlaştırıldı)

**Belge türleri.** Çiftler altı belge türünden gelir ve eşit dağıtılır (her türden yaklaşık 250 çift):

| Grup | Belge türü |
|---|---|
| Sözleşme | Kira sözleşmesi |
| Sözleşme | İş sözleşmesi |
| Sözleşme | Hizmet veya satış sözleşmesi |
| Dilekçe | Dilekçe (talep, itiraz, şikâyet) |
| Form | Başvuru formu |
| Form | Tutanak veya taahhütname |

Raporlarda "tüm belgeler" yerine "altı belge türü" denir.

**Boyut.** Çekirdek set 1.500 çifttir (projenin taahhüdü, alt sınır). Fazlası "ek eğitim verisi" olarak ayrı raporlanır; 1.500'ün içine karıştırılmaz.

**Üretim yöntemi: karışık.**

| Parça | Çift | Nasıl |
|---|---|---|
| Eğitim | 1.050 | Büyük kısmı şablonla, bir kısmı elle |
| Doğrulama | 225 | Karışık |
| Test | 225 | Tamamen elle yazılmış, hiçbir şablondan değil |

- Şablonla üretilen her çifte bir `template_id` verilir; aynı şablondan çıkan çiftler hem eğitimde hem testte bulunmaz.
- Test seti sabittir; sonradan ek veri eklense bile test setine dokunulmaz.
- Her bölümde üç etiket ve dört çelişki türü dengeli dağıtılır (sayılar yazarken netleşecek).

## 7. Dağılım (kararlaştırıldı)

**Etiket ve bölüm.** Etiketler eşit (1:1:1) dağıtılır:

| Bölüm | Toplam | Çelişki | İçerme | Nötr |
|---|---|---|---|---|
| Eğitim | 1.050 | 350 | 350 | 350 |
| Doğrulama | 225 | 75 | 75 | 75 |
| Test (elle) | 225 | 75 | 75 | 75 |
| **Toplam** | **1.500** | **500** | **500** | **500** |

**Çelişki türü.** Çelişkiler dört türe eşit bölünür (her türden yaklaşık 125):

| Bölüm | Çelişki | Sayısal | Tarihsel | Kiplik | Anlamsal |
|---|---|---|---|---|---|
| Eğitim | 350 | ~88 | ~88 | ~87 | ~87 |
| Doğrulama | 75 | ~19 | ~19 | ~19 | ~18 |
| Test | 75 | ~19 | ~19 | ~19 | ~18 |

**Belge türü.** Her belge türü yaklaşık 250 çift alır. Test setinde bu, belge türü başına yaklaşık 38 elle yazılmış çifttir (her etiketten ~12-13).

**Zor nötr ve zor içerme.** Modelin "aynı konu = nötr değil" kısayolunu öğrenmemesi için:
- Nötr çiftlerin yarısı **aynı konuda** olup bilgi eklemeyen cümlelerdir. Örnek: "Kira her ayın 15'inde ödenir." / "Kira banka havalesiyle ödenir."
- İçerme çiftlerinin yarısı, A ile B yer değiştirince nötr olan çiftlerdir (yön kuralını sınar).

**Belirsiz set.** Belirsiz çiftler 1.500'ün dışındadır; yaklaşık **100 çift**, yalnızca ölçüm için.

**Test setinin sınırı.** 1:1:1 dengeli test, gerçek belgelerde çelişkinin ne kadar nadir olduğunu göstermez. Planda 100 belge üzerinde gerçek dağılımla ayrıca ölçüm yapılır. Raporda bu iki ölçüm ayrı yazılır.

## 8. Etiketleme ve Kappa (kararlaştırıldı)

- **Şablon çiftleri:** Etiket üretimde belli. Yaklaşık 150'si bir kişi tarafından gözden geçirilir (şablon doğru etiket veriyor mu).
- **Elle yazılan çiftler:** Yazan kişi etiketlemez. Etiketleyiciler: bir **dış kişi**, **Serra veya Okan'dan biri** ve yalnızca ilk ikisi farklı dediğinde karar veren **üçüncü bir kişi**.
- **Kapsam:** Test setinin tamamı (225) ve elle yazılan eğitim/doğrulama çiftlerinden yaklaşık 150'lik bir örnek.
- **Deneme turu:** İlk 50 çift etiketlenir ve Kappa'ya bakılır. Hedefin (0,80) altındaysa kurallar ve kılavuz düzeltilir, deneme tekrarlanır.
- **Anlaşmazlık:** Çoğunluk kazanır. Çoğunluk yoksa çift "belirsiz" sete gider.
- **Ölçüm:** Kappa üç şey için ayrı hesaplanır: etiket, çelişki türü ve net/belirsiz bayrağı. İki etiketleyici için Cohen Kappa, üç için Fleiss Kappa. Hedef Kappa ≥ 0,80.
- **Raporlama:** Serra veya Okan projeyi bildiği için tam bağımsız sayılmaz; bu sınırlılık raporda yazılır.
- Etiketleyiciye [etiketleyici kılavuzu](etiketleyici-kilavuzu.md) verilir.

## 9. Açık maddeler (karar bekliyor)
- İsteğe bağlı: bir belge türünü eğitimde hiç kullanmadan test için ayırmak.
- Olumsuzluk, "en az / en fazla", "hariç / dışında" gibi ifadeler için ek kurallar.
- Ön ince ayar verisi ve lisansı (plan: SNLI-TR / MultiNLI-TR alt örneklemi).
