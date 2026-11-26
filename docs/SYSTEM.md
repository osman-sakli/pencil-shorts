# 🎬 THE PEN FAMILY — İÇERİK SİSTEMİ (v2, 2026-07-07'den geçerli)

> Osman'ın direktifi (2026-07-07): "Daha dikkat çekici 3D sahneler ve scriptler.
> Yaratıcı muhteşem konular. Görsel sahneler harika olmalı. Her hafta zorla
> yaratıcı senaryolarla gel. Karakterlerim ünlensin, tutarlı olsun, sesleri
> harika olsun. Seedance'i harika kullan, boşluk bırakma."
>
> **Bu belge kuraldır. Her yeni bölümde buna harfiyen uyulur.** Bu sistem
> **Cuma'dan (band bölümü) SONRAKİ** bölümde devreye girer.

---

## 1. YAYIN MODELİ — "haftalık (her Cuma) sinematik film"

⚠️ **KURAL (Osman 2026-08-07/08 — güncel, önceki "5 günde bir" YERİNE geçti):**
yeni bölüm **HER HAFTA CUMA GÜNÜ** yayınlanır. Bir sonraki Cuma'ya kadar YENİ
bölüm üretimi başlatılmaz (Osman ayrıca onay/talimat vermedikçe). Film, ayrı
ayrı da izlenebilen ama **birleşince tam bir film oluşturan** bölümlerden
(chapter) kurulur.

### Bölümün iç yapısı
- Film **3 adet "60-65 saniyelik chapter"e** bölünür (eskiden 4-5'ti; 2026-08-07'de
  4:00 tavanı + 60sn+ chapter kuralı çakışınca 3'e düşürüldü — bkz. aşağı).
- Her chapter **kendi içinde konu bütünlüğü** olan bir sahne dizisidir
  (kendi mini-kancası, gelişimi, mini-cliffhanger'ı var) — tek başına
  izlenince bile tatmin eder AMA sıradakini merak ettirir.
- 3 chapter × 60-70 sn ≈ 3:00–3:30 story → toplam (jingle dahil) hedef **≤4:00**.
- ⚠️ **KRİTİK (Osman 2026-07-27, sıkılaştırıldı 2026-08-07): süre sınırı JİNGLE DAHİL, master (YouTube) toplam süresi için geçerli, tavan artık 4:00 (eskiden 4:20).** Açılış jingle 15.6s + KISA kapanış jingle 3.1s (out/nursery/jingle_outro_3s.mp4) = 18.7s. Saf bölüm içeriği (story) ≤ 221s (~3:41) olmalı. 3 chapter'ın her biri 60sn+ kalacak şekilde (180s minimum) rahat payla sığar — 4 chapter'a ZORLAMA, matematik tutmuyor.

### İki ayrı short akışı
| Akış | Platform | Süre | İçerik |
|---|---|---|---|
| **A) TikTok chapter** | TikTok | **60-85 sn** | Filmin o günkü chapter'ı (60 sn+ = para) |
| **B) Sinematik highlight** | Facebook + YouTube Shorts + Instagram | **20–30 sn** | Filmin en çarpıcı tek anları |

⚠️ **KURAL (Osman 2026-09-05): "haftada bir yapacagiz ona gore bol. her gun
bir tane short olacak."** Bölüm haftalık (Cuma) çıkıyor ama içeriği (3 chapter
+ 5 highlight = 8 parça) bir SONRAKİ bölüme kadar olan günlere **GÜNDE TAM
BİR PARÇA** olacak şekilde YAYILIR — hiçbir gün 2 parça (chapter+highlight
aynı anda) düşmesin. `queue_parts.py`/`queue_highlights.py` varsayılan
olarak ikisini de "yayın günü+1'den itibaren art arda" kuyruğa aldığı için
(chapter'lar sabah/am, highlight'lar akşam/pm slotunda), bu ikisi ÇAKIŞIR —
otomatik kuyruğa aldıktan SONRA queue.json'u S3'ten çekip ilgili kayıtların
`not_before` alanlarını elle güncelleyerek chapter/highlight'ları ARDIŞIK
günlere (aynı gün değil) dağıt. Örnek (Ep10, 8 parça → 8 gün):
```
Gün 1 (am)  Chapter 1
Gün 2 (pm)  Highlight 1
Gün 3 (am)  Chapter 2
Gün 4 (pm)  Highlight 2
Gün 5 (am)  Chapter 3
Gün 6 (pm)  Highlight 3
Gün 7 (pm)  Highlight 4
Gün 8 (pm)  Highlight 5
```
8 parça haftalık döngüye tam sığmıyor (7 gün) — 8. gün bir sonraki bölümün
üretim/onay sürecine denk gelebilir, sorun değil, kuyruk otomatik yürür.
→ Ayrıca uzun film YouTube'a tam hâliyle yüklenir (bölüm çıkışında, Osman
onayı gerekir — bkz. §6 ve §7).

### Beat-bazlı otomatik QC kapısı (Osman 2026-07-27 — ZORUNLU, kodda aktif)
- "Her beat'i kontrol et, ondan sonra diğerine geç — bazen insanlar giriyor, geçişlerde sıkıntı var."
- generate_cartoon_seedance.py artık HER beat indirilir indirilmez GPT-4o-mini vision ile bir kare kontrol ediyor (insan/jenerik kalabalık var mı?). Temiz değilse: süreklilik referansı KAPATILIR (kirlilik yayılmasın), prompt'a "CRITICAL RETRY NOTICE" eklenir, full model ile 2 kez daha denenir. Ancak temiz geçen (ya da 2 denemede en iyisi) klip bir SONRAKİ beat'in süreklilik referansı olur — yani zincir asla bozuk bir kareden devam etmez.
- Fonksiyon: `_beat_qc_check()`. API hatası olursa üretim DURMAZ (temiz kabul edilir) — QC bir güvenlik ağı, tek nokta arıza değil.

### Yayın otomasyonu (GÜNCEL — Osman 2026-09-05'teki "günde 1 short" kuralıyla)
- Ek scheduler slotu YOK — mevcut am/pm 2 slot yeterli, ikisi aynı GÜNE
  düşmesin diye tarihler elle dağıtılıyor (yukarıdaki §1 kuralına bak).
- `queue_parts.py` (chapter'lar, am) ve `queue_highlights.py` (highlight'lar,
  pm) her ikisi de kendi başına ardışık günlere yazar — BİRLİKTE
  çalıştırıldıklarında çakışırlar, bu yüzden ikisi de çalıştırıldıktan SONRA
  queue.json S3'ten indirilip ilgili kayıtların `not_before` alanı elle
  ardışık/çakışmayan günlere dağıtılır, sonra geri yüklenir.

---

## 2. YARATICI STANDART — "milyonlar izlesin"

Cookie Mystery / Little Star sevimli ama **jenerik**. Milyonluk izlenme için
her konu şu 4 kancadan **en az 2'sini** taşımalı:

1. **GÖRSEL ŞOK** — ilk 2 saniyede "vay bu ne?!" dedirten bir görüntü
   (dev bir şey, parlayan bir şey, ters dönen dünya, renk patlaması).
2. **MERAK BOŞLUĞU** — cevabı geciken bir soru ("O kutudan ne çıkacak?").
3. **DUYGU** — kayıp/kavuşma, korku/güven, yalnızlık/dostluk (Little Star'ın
   işe yaraması buydu).
4. **TEKRARLANAN BÜYÜ** — çocuğun tekrar tekrar izleyeceği bir öğe (şarkı,
   dönüşüm, bir replik, bir dans).

### ⚠️ VERİYLE DOĞRULANDI (Osman 2026-10-15): izleyici 3. saniyede düşüyor
TikTok/YouTube Studio retention grafiği kontrol edildi — izleyiciler videoyu
**3. saniyede** bırakıyor. Kod tarafında kanıt bulundu: `CartoonOverlay.tsx`
ve `NurseryMusic.tsx`'teki başlık kartı TAM OLARAK bu pencerede ekranda
asılı duruyordu (80 kare / 2.67sn — kısa-form platformların "izlemeye devam
mı?" kararını verdiği pencereyle neredeyse birebir). Her ikisi de kısaltıldı
(şimdi ~0.8sn'lik hızlı bir etiket gibi geçiyor, ekranı bloklamıyor).
**Ek kural — beat 0 / açılış kesinlikle "slow push-in", "establishing shot"
gibi YAVAŞ biriken kamera talimatıyla BAŞLAMAMALI.** Kare 1'den itibaren
zaten bir şey OLUYOR olmalı (ör. "mid-roar", "mid-celebration", "mid-gasp")
— izleyicinin "bir şey olacakmış gibi" hissedip 3 saniye beklemesine asla
güvenme, ilk karede zaten olmuş/oluyor olsun. Bu hem yeni bölümler hem
nursery şarkıları için geçerli.

### ⚠️ TEKRAR YASAĞI (Osman 2026-08-26): "senaryo cok kotu, hep ayni seyler"
Ep8 ve Ep9 FARKLI temalarla yazıldı ama AYNI İSKELETİ kullandı: büyülü obje →
aile şaşkınlık/kaos → tehlike/çöküş → aile el ele/daire olup PARLAYAN SEVGİ
İLE her şeyi düzeltiyor → eve dönüş → grup sarılması finali. Osman: "hep aynı
şeyleri bir daha istemiyorum. hepsi farklı anlar mekanlar beatler olacak,
akıcı olacak" + "Oddbods'tan biraz ilham al."

**KURAL — her yeni bölümden önce kontrol et:**
1. **Çözüm mekaniği HER BÖLÜMDE FARKLI olmalı.** "Aile el ele tutuşup
   parlayarak düzeltiyor" bir daha KULLANILMASIN (Ep8+Ep9'da tüketildi).
   Alternatifler: bir karakterin kendine özgü becerisi/kişilik özelliği işi
   çözer (Saf'ın merakı bir ipucu bulur, Bas'ın telefonu/sosyal medya bilgisi
   işe yarar, Sem'in kazası kazayla çözümü tetikler), akıllıca bir hile/plan,
   komik bir yanlış anlaşılmanın düzelmesi, fiziksel komedi/slapstik bir an,
   basit pratik bir eylem (büyü/parlama GEREKMEZ).
2. **Oddbods tarzından ilham al**: hızlı tempolu, fiziksel komedi ağırlıklı,
   karakter kişiliğinden doğan mizah (her karakterin kendi tuhaflığı bir
   anın motoru olsun), sahne içi kısa çarpıcı vinyet'ler — tek uzun "büyülü
   yolculuk" yerine farklı mekân/an'lar arasında AKICI ama ÇEŞİTLİ geçişler.
   Az diyalog + çok fiziksel/görsel gag da olabilir, her beat konuşma
   gerektirmez.
3. **Beat şablonunu tekrarlama.** Ep8/Ep9'un sabit iskeleti (kurulum→şaşkınlık→
   tehlike→daire/glow→restorasyon→iniş→sarılma) bir sonraki bölümde AYNEN
   kullanılmasın — farklı sayıda beat, farklı duygu eğrisi, farklı final
   türü (illa sarılma değil — bir şaka, bir imza replik, bir küçük sürpriz
   de olabilir) denensin.
4. **Mekân çeşitliliği.** Ep8/Ep9 gibi "ev/çalışma odası → tek bir büyülü
   ortam → eve dönüş" kalıbına saplanma — bölüm içinde birden fazla FARKLI
   mekân arası akıcı geçiş (Oddbods'daki gibi sahne sahne farklı köşeler)
   dene, illa simetrik "başladığı yere dönüş" olmasın.
5. Yeni bölüm yazmadan önce, önceki 2-3 bölümün konu bankası tablosundaki
   kancasını VE gerçekte kullanılan çözüm mekaniğini gözden geçir — bir
   öncekiyle aynıysa senaryoyu YENİDEN düşün.

### Sahne görselliği (Seedance'i "harika" kullanmak)
- **Her chapter en az 1 "hero shot"** içerir: geniş açı, sinematik ışık,
  parçacık efekti (glitter/kar/ateşböceği/yaprak), full model 720p opsiyonel.
- **Kamera dili zorunlu**: her action'da kamera talimatı ("slow push-in",
  "sweeping crane up", "over-the-shoulder"). Statik plan yok.
- **Işık atmosferi**: gece=derin mavi+altın; büyü=parlayan renk; sıcak
  an=altın saat. Ortam tarifleri (`environments`) bu paleti sabitler.
- **Boşluk bırakma**: her karede ya karakter aksiyonu ya çevre hareketi
  (rüzgâr, ışık, parçacık) olsun — durağan/boş kare yasak.
- **Geçişler**: chapter sonları mini-cliffhanger + görsel kanca ile bitsin.

### Karakter kuralları (ünlensin + tutarlı) — CARTOON_PLAYBOOK.md ile birlikte
- Sertleştirilmiş prompt zorunlu: per-karakter kilit, kalem-ucu ayak, karakter
  sayı kilidi, HARD_CONSTRAINTS, sabit CHAR_SEED (bkz. generate_cartoon_seedance.py).
- Boy sırası her sahnede: Oz > Mas > Bas > Saf > Sem > Mira; Twinkle en küçük.
- İnsan ASLA (çerçeve/TV/yansıma dahil). Jenerik tahta kalem yok.
- **İmza öğeleri** karakteri ünlü yapar: Sem'in "Boom boom!", Oz'un "Family
  meeting!", Mira'nın agulaması, Twinkle'ın "Twinkle twinkle!". Her bölümde
  bu imza replikler tekrarlanır → tanınırlık.

### Ses standardı ("harika olsun")
- Şu an: eski Edge sesleri (Osman OpenAI'yi beğenmedi) + duygu modülasyonu.
- Hedef: karakter yaşına birebir uygun, doğal, tutarlı. Kalite yetmezse
  **ElevenLabs** (en doğal, premium) tek karakter bazında denenir — ama ses
  KİMLİĞİ bölümler arası ASLA değişmez.
- Şarkılı bölümlerde nakarat sabit → çocuk ezberler (tekrar izleme).

---

## 3. ÜRETİM DİSİPLİNİ (para yakmadan) — CARTOON_PLAYBOOK.md'nin özeti
1. Senaryo yaz (bu belgedeki yaratıcı + görsel standartlara uy).
2. `--dry-run` (BEDAVA): doğrulama + maliyet. Hata varsa üretme.
3. Sesleri üret + DİNLE.
4. TEK sahne testi (~$0.80) → İZLE. İyi değilse senaryoyu düzelt, tekrar.
5. Tam üretim (tek seferde, ~$25–30). **Bakiye önden yüklü olsun** (ortada
   bitmesin — Osman büyük tek yükleme yapacak).
6. QC taraması: her kareyi insan/kayma/boşluk için tara. Bozuk → `--redo "N"`.
7. Master + chapter'lar (65s, TikTok 60s+ GARANTİ) + 10 highlight (20-25s).
8. Uzun YouTube = Osman onayıyla. Chapter/highlight = otomatik kuyruk.

### Bölüm ekonomisi (2026-08-09 güncellendi: her beat v25)
- ~27-33 beat (3 chapter yapısı), TÜMÜ v25 480p → ~$30-38/bölüm.
- Haftalık döngüye yayılır. Bakiyeyi $40-50 yükle, ortada bitmesin.

---

## 4. YARATICI KONU BANKASI (sıradaki bölümler — görsel güçlü, kancalı)

Her biri 4:00-4:20 dk, 4 chapter'a bölünür. ✅ = yapıldı.

| # | Başlık | Kanca | Neden görsel bomba |
|---|---|---|---|
| ✅ | The Little Star Who Fell | Düşen yıldızı eve götürme | gece+glitter, duygu |
| ✅ | The Pencil Family Band | Yağmurlu gün → bando | şarkı, renkli notalar |
| ✅ | **The Color Thief** | Biri dünyanın renklerini çalıyor! | gri dünya → renk patlaması (görsel şok) |
| ✅ | **The Tiny Glowing Door** | Duvarda minik parlayan kapı belirir | dev/mini ölçek, büyülü dünya |
| 3 | **The Last Firefly** | Bahçenin ateşböcekleri kayboluyor | gece, parlayan sürü, kurtarma |
| 4 | **Upside-Down Day** | Yerçekimi tersine döndü, herkes uçuyor! | havada süzülen aile, kaos-komik |
| 5 | **Lost in the Toy Box** | Aile küçülüp dev oyuncak kutusunda kayboldu | devasa ölçek, macera |
| 6 | **The Rainbow Bridge** | Gökkuşağı katılaşır, bulut şatosuna tırmanış | renkli, yükseklik, keşif |
| 7 | **The Midnight Circus** | Gece bahçede büyülü sirk belirir | ışık gösterisi, gizem |
| 8 | **The Runaway Balloon** | Mira'nın balonu oyuncağıyla uçtu — kovalamaca | şehir üstü uçuş, gerilim |
| 9 | **The Glowing Egg** | Gizemli parlayan yumurta çatlıyor... | merak boşluğu, dönüşüm |
| 10 | **The Snow That Sings** | Şarkı söyleyen sihirli kar yağıyor | kar+ışık, şarkı, huzur |
| 11 | **The Wish Well** | Dilek kuyusu — ama dilekler komik ters gider | sürpriz, kahkaha, tekrar |
| 12 | **The Shrinking Puddle** | Yağmur birikintisi başka dünyaya kapı | yansıma/su efekti, keşif |

Her bölüm çıkışında bu bankadan biri seçilir, bu belgedeki standartlarla
senaryolaştırılır. Banka tükendikçe yenileri eklenir.

---

## 4b. NURSERY MÜZİK HATTI — ARTIK ANA HAT (Osman 2026-09-12/13 pivotu)

⚠️ **BÜYÜK STRATEJİ DEĞİŞİKLİĞİ (2026-09-12):** Osman: "sistemi degistirelim
sadece sarki cocuk sarkilari bebek sarkilari yapalim." Gerekçe: haftalık
sinematik bölüm formatı yeterince izlenmiyordu ("izlenmiyor"); bebek/nursery
şarkısı formatı (Cocomelon modeli) hedef yaş grubunda çok daha yüksek tekrar-
izlenme getiriyor. Haftalık sinematik bölüm üretimi DURDURULMUŞTU — ama
2026-09-27'de Osman kısa formatla YENİDEN BAŞLATTI, bkz. §4d aşağıda.
§1-3'teki (eski 3-4dk / 3-chapter format, "5 günde bir"/"Cuma" kuralı)
ARTIK GEÇERLİ DEĞİL — §4d'deki yeni haftalık+1:30dk kuralı bunun yerine geçti.

### Yayın sıklığı ve format (2026-09-13 — GÜNCEL, öncekini geçersiz kılar)
- **Her 4 günde bir** yeni nursery videosu (eskiden 3 günde birdi).
- **Uzun video 3-4 DAKİKA olabilir** (eskiden 1.5-3 dk) — Osman: "uzun olna
  3-4 dakika olabilir... harika nursery sarkilar istiyorum."
- Uzun videodan **short'lar da kesilir** (chapter/highlight mantığının
  nursery karşılığı) — aynı gün-başına-bir-parça kuralı (§1) burada da geçerli.
- ⚠️ **DÜZELTME (Osman 2026-09-26): YAYINLANAN HER ŞEY İNGİLİZCE OLACAK.**
  "kalem ailesi yazmissin turkce bu hersey ingilzce olascadi. ninileri
  turkceden ingilzceye cevirecegiz amacimiz bu ama turkce yazmana gerek
  yok." Yani: geleneksel Türkçe ninniler/çocuk şarkıları (Dandini Dandini,
  Küçük Kurbağa gibi) sadece İLHAM KAYNAĞI — sözleri İngilizceye uyarlanır
  (bkz. yukarıdaki "Türkçe şarkıları İngilizceye uyarla" stratejisi),
  YAYINLANAN video/başlık/açıklama HER ZAMAN İngilizce. Türkçe dilinde
  yayınlanmış bir video YOK ve planlanmıyor.
- **"Kalem Ailesi" marka adı KULLANILMAYACAK** — bu, "aynı kanalda hem
  İngilizce hem Türkçe içerik olacak" varsayımıyla 2026-09-13'te onaylanmıştı
  ama o varsayım 2026-09-26'da geçersiz kılındı (yukarıya bak). Video
  başlıklarında/açıklamalarında SADECE "Pen Family" kullan, "Kalem Ailesi"
  YAZMA. (Not: "Little Frog" videosunun ilk yayınında yanlışlıkla başlığa
  "Kalem Ailesi" eklendi — upload-post.com API'si yayınlanmış başlığı
  değiştiremiyor, Osman isterse her platformun kendi uygulamasından elle
  düzeltebilir, bu ondan sonraki HİÇBİR videoda tekrarlanmayacak bir hata.)

### Yöntem bölüşümü (maliyet sürdürülebilirliği için)
- **Sinematik film → Seedance** (~$28-55, yürüme/aksiyon/sinematik gerek).
- **Nursery → KOD-KUKLA (Remotion), BEDAVA.** Şarkı+dans tek ortamda geçer,
  karakter yürümesine gerek yok → kod-kuklanın zaafı burada önemsiz, üstelik
  %100 tutarlı + sıfır video-üretim maliyeti (tek maliyet: şarkı sesi).

### Şarkı sesi — SUNO (ücretli), KALİTE ÖNCELİKLİ (2026-09-13 kesinleşti)
- Osman: "hangisi iyi kaliteli olursa... ucretli olani" — **Suno tercih
  edilir**, fal DiffRhythm sadece ucuz/hızlı prototip testi için kullanılır.
  DiffRhythm resmi olarak Türkçe DESTEKLEMİYOR (İngilizce/Mandarin/İspanyolca/
  Korece dokümante edilmiş) — Türkçe ninniler için zaten Suno ZORUNLU.
- Akış: ben sözleri yazarım (İngilizce ya da Türkçe ninni sözleri), Osman
  Suno'da kendi hesabıyla üretir, bana sesi verir → Remotion'da montaj.
- Vokal + enstrüman track → Remotion'da karakterler ağız/dans senkronu +
  ekranda zıplayan karaoke şarkı sözleri.

### Karakterler — ESKİ (orijinal) tasarım kullanılıyor (2026-09-13 kararı)
- Osman önce basitleştirilmiş "bebek modu" tasarımlar denedi (aksesuarsız,
  kocaman gözlü, sade), sonra "eski karekterleri kullan... onlar uzerinde
  calis" dedi — orijinal Pen Family tasarımlarına (gözlük, kravat, güneş
  gözlüğü vb. aksesuarlarıyla) geri dönüldü.
- ⚠️ TEKNİK NOT: orijinal sprite'lar (`characters/sprites/{isim}_neutral.png`)
  OPAK BEYAZ arka planlı (Seedance referansı için böyle üretilmişti) —
  NurseryMusic şeffaflık beklediği için doğrudan kullanılınca beyaz kutu
  görünüyor. `characters/sprites/nursery/{isim}_{emotion}_transparent.png`
  altında rembg ile şeffaflaştırılmış kopyalar var, YENİ nursery içeriği hep
  BUNLARI kullanmalı, orijinalleri değil.
- ⚠️ EMOTION SEÇİMİ ÖNEMLİ: bazı karakterlerin "neutral" ifadesi kapalı/yarı
  kapalı gözlü (Mira: "sleepy peaceful eyes", Bas: "bored half-lidded eyes")
  — bebek dikkatini çekmek için AÇIK göz şart, bu ikisi için "happy" ifadesi
  kullan (mira_happy, bas_happy → transparent kopyaları). Oz/Mas/Saf/Sem'in
  neutral'ı zaten açık gözlü, onlar değişmedi.
- NurseryMusic.tsx artık `cast` alanı destekliyor (2026-09-12 eklendi):
  `{sprite, start, end, scale}` dizisi — şarkı boyunca birden fazla karakter
  arasında zamana göre geçiş yapar, her birinin `characters.yaml`'daki
  `scale` değeriyle (oz 1.05 → mira 0.70) doğru boy hiyerarşisini korur.
  Tek karakterli şarkılar (ör. sadece Twinkle) hâlâ eski `characterSprite`
  alanını kullanabilir, `cast` opsiyoneldir.

### Nursery görseli — YALNIZ yıldız değil, AİLE olsun
- Sadece Twinkle sprite'ı = cansız, Osman beğenmedi (2026-07-07).
- **Doğru yol:** mevcut Seedance kliplerinden (özellikle Yıldız bölümü ham
  klipleri out/cartoon/beat_17-47, altyazısız) şarkıya UYUMLU sahneleri
  (aile+yıldız+şarkı+gece) 9:16 blurred-fill montaj yap → NurseryMusic'in
  `videoSrc`'ine ver → üstüne karaoke sözler. Sıfır yeni maliyet.
- NurseryMusic.tsx artık videoSrc destekliyor (montaj arka plan modu).

### ⚠️ ONAY KURALI (2026-07-07): nursery/short OTOMATİK yayınlanmaz
Yeni bir nursery ya da özel short ÖNCE Osman'a gösterilir, onayıyla yayınlanır.
Sadece zaten onaylı bölümlerin kuyruğa dizili chapter/highlight'ları otomatik
gider. (star-only nursery onay alınmadan gidip beğenilmedi — bir daha olmasın.)

### Nursery yapısı (2026-09-13 güncellendi)
- **3-4 dakika** şarkı (eskiden 1.5-3 dk). Dikey (9:16) doğrudan üretilir (kırpma yok).
- Nakarat tekrarlı, sözler ekranda (öğretici + tekrar izleme).
- Kısa 20-30s "en cıvıl" bölüm(ler)i short olarak da kesilir (TikTok/FB/YT/IG)
  — 4 günlük döngüye §1'deki "günde 1 short" kuralıyla yayılır.
- İmza karakterler şarkı söyler → tanınırlık artar.

### MÜZİK KURALI (Osman 2026-07-09): GERÇEK müzik, cılız AI vokal değil
- Osman: "müzikler söylenmesin, doğal müzik olsun — gitar, dum dum davul, band
  gibi. Gerçek sesler/müzikler." AI'nın ağızdan söylediği vokal İSTENMİYOR.
- fal DiffRhythm vokali bozuk çıkıyor (ör. "Oz is"→"Houses"). Bu yüzden:
  - Şarkı stili = ZENGİN GERÇEK ENSTRÜMANTASYON (gerçek gitar, gerçek davul,
    canlı band). style_prompt bunu vurgular (generate_song_fal.py varsayılanı).
  - Vokal kalitesi kritikse SUNO tercih (daha temiz söyleyiş) ya da ağırlıklı
    enstrümantal + basit "la la" / enstrüman sesleri.
  - Karaoke sözleri her zaman DOĞRU yazılı sözlerden (transkript değil, bozuk olur).

### Nursery şarkı bankası (başlangıç)
Twinkle Twinkle (Twinkle karakteriyle birebir! — 2026-07'de ÜRETİLDİ, bir
daha yapma), Wheels on the Bus (aile gezisi), Old MacDonald (Biscuit +
hayvanlar), ABC Song (Saf okulda), Rain Rain Go Away (yağmurlu gün), Clean
Up Song, Bath Song, Colors Song (2026-09'da test edildi), Numbers Song, If
You're Happy (aile).

### ⚠️ STRATEJİ (Osman 2026-09-25): Türkçe şarkıları İngilizceye uyarla — "fenomen olur mu?"
Sadece Batı klasiklerini (Twinkle, Wheels on the Bus) kullanmak yerine,
Türkiye'de sevilen ama İngilizce dünyada HİÇ bilinmeyen çocuk şarkılarını
İngilizceye uyarlamak — birebir çeviri değil, ruhunu koruyan yeniden yazım.
Böylece İngilizce izleyici için tamamen ORİJİNAL/rakipsiz içerik çıkıyor
(her kanalın yaptığı Twinkle #47823 değil). İlk örnek: "Küçük Kurbağa" →
"Little Frog" (examples/songs/little_frog.txt) — zıplama/vırak gibi
tekrarlanabilir aksiyonlar korundu (Baby Shark'ı viral yapan mekanik aynısı).
Aday Türkçe şarkılar (henüz uyarlanmadı): Minik Serçe, Elma Şekeri, Bak
Postacı Geliyor, Papatyalar. Ali Baba'nın Bir Çiftliği Var → Old MacDonald'ın
zaten birebir Türkçe karşılığı, bu YENİLİK sağlamaz, atla.

---

## 4c. INTRO / KAPANIŞ JINGLE (Osman direktifi 2026-07-09)

Gerçek çizgi filmlerdeki (Bluey gibi) gibi **sabit, şarkılı, eğlenceli,
sinematik** açılış ve kapanış jingle'ı.

- **Açılış jingle**: HER uzun videonun başında. Pen Family'yi kısaca tanıtır.
  - Uzun video: **15 saniye**. Short: **5 saniyelik** kısa versiyon.
  - Dikkat çekici, eğlenceli, sinematik. Bluey intro havası.
- **Kapanış jingle**: SABİT (her videoda aynı). Short'larda çok kısa (5sn),
  uzunlarda 15sn olabilir.
- **Sabitlik**: bir kez üretilir, HER bölümde AYNI kullanılır (marka tanınırlığı).
- **Üretim**: şarkı = fal DiffRhythm (pipeline/generate_song_fal.py); görsel =
  aile montajı / logo animasyonu (Remotion, bedava). Karakterler karakter
  İncil'ine birebir uyar (kalem-ucu ayak dahil).
- Dosyalar: out/jingle_intro_15s.mp4, out/jingle_intro_5s.mp4,
  out/jingle_outro_15s.mp4, out/jingle_outro_5s.mp4 (üretilince).

## 4d. HAFTALIK ÇİFT HAT: 1 ninni + 1 kısa çizgi film, İKİSİ DE İKİ FORMATTA (Osman 2026-09-27)

⚠️ **KURAL:** Osman: "hafta da bir nini yayinlayalim hafta da bir kisa cizgi
film 1.30 dakikalik yeter... aslinda ikiside hem yatay hem de dik
olmamazmi." Sinematik bölümler (eski 3-4dk/3-chapter format, §1-3) YERİNE
bu iki hat geçti:

1. **Haftada 1 ninni** (İngilizceye uyarlanmış — bkz. §4b'deki "Türkçe
   şarkıları İngilizceye uyarla" stratejisi ve "her şey İngilizce" kuralı).
2. **Haftada 1 kısa çizgi film — SADECE 1:30 dakika** (eski 3-4 dakikalık
   format ARTIK YOK — çok daha ucuz/hafif: ~6-9 beat, chapter'lara bölünmez,
   tek parça olarak yayınlanır).

### İKİ FORMAT KURALI — Seedance'e SADECE BİR KEZ öde
Her iki hat da (ninni + kısa film) hem **yatay (16:9, YouTube normal video
slotu)** hem **dikey (9:16, Shorts/TikTok/IG Reels/FB Reels)** olarak
yayınlanır — AMA Seedance'i iki kez ÇAĞIRMA:
1. Videoyu SADECE 16:9 (yatay) üret — Seedance native olarak bu formatta
   üretir, bu MASTER'dır.
2. Dikey versiyonu bu masterdan **blurfill** tekniğiyle ÜCRETSİZ çıkar
   (`fitMode: "blurfill"` — CartoonOverlay'de chapter/highlight kesimi için
   zaten kullanılan aynı yöntem: üstte/altta bulanık+kararmış dolgu,
   ortada tam 16:9 görüntü net). Remotion render'ı bedava, ikinci Seedance
   ödemesi YOK.
3. Kısa filmde chapter yok ama bu blurfill mantığı chapter'lardan bağımsız
   çalışır — `build_cartoon_overlay.py` + `CartoonOverlay`'i `width:1080,
   height:1920, fitMode:"blurfill"` ile tek parça üzerinde çalıştırmak yeterli.
4. Nursery şarkıları için (NurseryMusic.tsx tabanlı, kod-kukla format)
   aynı mantık: `theme`/`width`/`height` parametreleriyle 16:9 render al,
   gerekirse blurfill benzeri bir dolgu ekle — ama eğer şarkı GERÇEK
   Seedance sahnesiyle yapılıyorsa (bkz. "Little Frog" örneği, §4b) o zaman
   zaten CartoonOverlay'deki blurfill yöntemi aynen kullanılabilir.

### ⚠️ PLATFORM SINIRI (Osman 2026-10-01): Instagram'a 20 saniyeden uzun video YOK
"instagrama 20sn dan fazla video gondermiyoruz. gerekirse sarkiyi bol bol
yayinla hergun. veya cizgi filmi tiktok da uzun olabilir." Yani:
- **TikTok**: uzunluk sorun değil — tam haftalık kısa film (1:30) veya tam
  şarkı doğrudan gidebilir, kırpmaya gerek yok.
- **YouTube**: aynı şekilde sorun değil (normal video slotu + ≤3dk ise Shorts).
- **Facebook**: ayrı bir üst sınır belirtilmedi, mevcut highlight pratiği
  (20-30sn) zaten uyumlu.
- **Instagram**: SERT SINIR 20 saniye. Haftalık kısa film/şarkı Instagram'a
  OLDUĞU GİBİ gitmez — her birinden ≤20sn'lik highlight/klip(ler) kesilip
  gönderilmeli. İhtiyaç varsa aynı içerikten BİRDEN FAZLA 20sn'lik klip
  kesip GÜNLÜK olarak Instagram'a yayılabilir (haftalık ana çıkışın dışında,
  o haftanın malzemesini günlere bölerek) — §1'deki "günde 1 short" kuralı
  burada "günde en az 1 Instagram klibi" olarak uygulanabilir.
- **Kısa klip dağıtımı netleşti (2026-10-01, TikTok eklendi/düzeltildi):**
  YouTube (uzun slot) TAM videoyu alır (yatay). Instagram+Facebook+YouTube
  Shorts+**TikTok** (dördü de) ~15sn'lik kısa klip(ler) alır — tek bölümden
  birden fazla (4-5) farklı an kesilip GÜNLÜK yayılabilir
  (`queue_highlights.py --platforms instagram,facebook,youtube,tiktok`).
  Osman ilk başta "TikTok'a tam video, kısa klip gitmesin" dedi, sonra
  fikrini değiştirdi: "tiktoka a kisalari yukleyelim" + "olursa da ikiside
  kalsin" — yani TikTok'a HEM tam video (haftalık, bir kere) HEM günlük kısa
  klipler birlikte gidebilir, biri diğerini dışlamaz, ikisi de kalır.
  `queue_highlights.py`'nin varsayılan başlangıç tarihi "yarın"dır — Osman
  "bugünden itibaren" derse queue.json'u S3'ten çekip `not_before`
  tarihlerini elle bugüne kaydır (örnek kod: Ep10 bölümünde kullanılan aynı
  patern). Zaten kuyruğa alınmış ama henüz TikTok içermeyen kayıtlara
  sonradan TikTok eklemek için: queue.json'u çek, ilgili kayıtların
  `platforms` listesine `"tiktok"` ekle, geri yükle (JSON'u elle editlemek
  yeterli, queue_highlights.py'yi tekrar çalıştırmaya gerek yok).

### ⚠️ ÜRETİM KALİTESİ (Osman 2026-10-01): beat geçişleri + eksik karakter
"beat gecisleri cok kotu... onceki sahnenin devamindan alsin... uzun sahne
kullanabilirsin 30 saniyelik üretimlerden" + "niye mira yok":
1. **Süreklilik artık `background` isim eşleşmesine bağlı DEĞİL.** Script'te
   bir beat'e `"continuity": true` yazarsan, önceki beat'in background ismi
   farklı olsa bile (sahne doğal evriliyorsa — ör. aynı göletin farklı
   anları) önceki klip referans alınır. Sahne GERÇEKTEN farklı bir yere/ana
   kesiyorsa (portal geçişi, eve dönüş gibi) `"continuity": false` yaz ya da
   hiç yazma — zorla bağlama. **Script yazarken HER beat için bilinçli karar
   ver**, varsayılana (background ismi eşleşmesi) güvenme — genelde isimler
   zaten farklı yazılıyor (sahneyi betimlemek için), bu yüzden eskiden
   hiçbir zaman tetiklenmiyordu.
2. **Daha az, daha uzun beat tercih et** — v25 tek çekimde 30sn'ye kadar
   destekliyor. Bir sahneyi 2-3 kısa beat'e bölmek yerine (geçiş riski) TEK
   uzun beat'te anlatmayı dene, özellikle aynı mekânda geçen anlar için.
3. **Karakter kadrosunu kontrol et — Mira unutulmasın.** "Aile" sahnelerinde
   varsayılan olarak Oz/Mas/Bas/Saf/Sem kullanıp Mira'yı atlamak kolay oluyor
   (özellikle onunla ilgili emotion-sprite content-policy sorunları yaşandığı
   için bilinçsizce kaçınılmış olabilir — bkz. §4b'deki fal.ai filtre notları).
   Script'i yazdıktan sonra cast listesini gözden geçir: Mira'nın dışarıda
   bırakılması bilinçli bir hikaye kararı mı, yoksa alışkanlıktan mı?

### ✅ ANAHTAR KARE ZİNCİRİ — film üretiminin YENİ STANDARDI (Osman 2026-11-21)
📘 **Tam rehber (Kling 4.0 ile senaryo yazımı, prompt şablonları, QC, bütçe):
`docs/KLING4_FILM_PLAYBOOK.md`. Yeni film senaryosu yazmadan önce oku.**
"once ilk ve son sahneleri yaratacaksin ki beat gecislerinde karakter an
kaymasi olmasin" + "tum 6 karekter olsun". İlk uygulama: "The Night the Whales
Sang" (2:04, `examples/films/the_night_the_whales_sang.json`). Akış:
1. `pipeline/keyframe_film.py refs` → etiketli, gerçek boy sıralı lineup + 6
   kanonik sprite (`characters/sprites/nursery/*_transparent.png`).
2. `images --only … --variants 2` (Nano Banana Pro edit, $0.15/görsel) →
   önce tasarım çapaları (yaratık/mekân), sonra her beat'in BAŞ ve SON
   karesi. Zincir: beat N'nin son karesi = beat N+1'in ilk karesi ("match");
   sahne değişiminde ayrı kare ("cut"). `sheet` ile HER varyantı gözle incele,
   `pick` ile seç. Elenme sebepleri (hepsi bu filmde yaşandı): insan figürü,
   bacak/ayakkabı/etek, eksik ya da çift karakter, gerçekçi tükenmez kalem,
   görselde yazı. 6 karakterin hepsi her karede görünür olmalı.
3. `beats` — **2026-11-25'ten beri varsayılan model Kling 4.0** (Osman:
   "kling4.0 kullanalim daha ucuz"): `kling/v4/image-to-video`,
   start_image_url=baş, end_image_url=son, isteğe bağlı beat `"middle": [...]`
   (en fazla 8 ara anahtar kare), 3–30 sn, kendi sesini HER ZAMAN üretir
   (bayrak yok). fps sabit değil (fal örnekleri 30, bizim test 24); kadraj
   anahtar karenin oranını izler (2752×1536 → 1280×716). fal fiyatı/sn: 720p $0.157 · 1080p $0.235 · 4K $0.549
   (Seedance 2.5: 480p $0.2205 · 720p $0.473 · 1080p $1.164). 2 dk film:
   Kling 720p $18.84 · Kling 1080p $28.20 · Seedance 480p $26.46 · Seedance
   720p $56.76. Önce `--dry-run` ($0: model, maliyet, argümanlar); Seedance
   gerekirse `--model seedance25` / film ya da beat JSON'da `"model"`. Kling
   480p sunmadığından eski 480p filmler otomatik 720p'ye düşer. `assemble`
   artık her beat'in kendi ölçülen fps'iyle çalışıyor;
   `trim_*_frames` o beat'in kaynak karesiyle sayılır. Seedance'te (balina
   filmi) beat'in ilk/son karesi anahtar kareyle birebir çıkıyordu (sınır farkı
   3–21/255, sadece ışık). Model beat içinde kendi kurgusunu (ara yakın
   planlar) yapabiliyor; sınırlar sabit kaldığı sürece sorun değil.
   **Kling 4.0 ilk testi (2026-11-25, balina B4, 8 sn, 720p, $1.256):**
   aynı K5→K6 kareleri. Çıktı ve QC: `out/films/the_night_the_whales_sang/kling_test/`
   (`qc/`). İzleme dosyası: Masaüstü "Kling 4.0 testi - B4 karsilastirma.mp4".
   - ✅ Sınırlar Seedance'ten çok daha sıkı: ilk kare–K5 farkı 3.1/255, son
     kare–K6 farkı 2.0/255 (Seedance 27.3 / 24.6). Görüntü daha keskin,
     karakter tasarımları birebir, kalem ucu kuralı tamam, insan yok.
   - ⚠️ Zamanlama: ilk ~1.5 sn ve son ~3 sn anahtar karede bekliyor. Bütün
     aksiyon 2.0–4.5 sn'ye sıkışıyor (prompt 2–6 sn diyordu), ağır hareket
     bulanıklığı ve whip-pan var. Seedance aksiyonu prompt zaman çizelgesine
     göre yayıyor.
   - ⚠️ Replik: "Mira?!" var (multilingual Whisper "Meera?" duydu, small.en
     duyamadı) ama Mas neredeyse hiç artiküle etmiyor (küçük "o" ağız, baş
     dönmesi yok). Seedance'te Mas dönüyor ve ağzı replikle açılıyor.
   **Kling 4.0 test 2 (aynı gün, $0.30 ara kare + $1.256):** B4'e `"middle":
   ["K5m"]` ve güçlü oyunculuk/kamera yönü eklendi. Çıktı:
   `out/films/the_night_the_whales_sang/kling_test2/`. Üçlü izleme dosyası:
   Masaüstü "Kling 4.0 testi 2 - B4 karsilastirma.mp4".
   - ✅ Replik ÇÖZÜLDÜ. Prompt `clearly calls out "Mira?!" — her mouth opens
     wide on the line` diyor. Whisper net "Mira!" duydu; Mas 0.75 sn'de ağzı
     kocaman açık, kollar açık, belirgin oyunculuk (Seedance'ten canlı).
   - ✅ Aksiyon 1.0 sn'de başlıyor, 1–6.5 sn'ye yayılıyor (test 1: 1.5–5).
     Bütün olaylar var: gazete, kitap, Sem+T-rex, Bas+telefon.
   - ✅ Ara kare de pinleniyor (8.3/255), ama ZAMANINI Kling seçiyor: 8 sn'lik
     beat'te K5m 2.25 sn'ye düştü, ortaya değil.
   - ⚠️ Kamera fazla hareketli. K5m ile K6 arasında kamera açısı ~180° farklı
     olduğu için Kling aileyi dolanıp yüzlerine dönüyor (3.5–4.5 sn), sonra
     arkalarına savruluyor. Hareket tepe değeri: Seedance 16.8, Kling 48.9–53.6.
   - ⚠️ Nano Banana "üç çeyrek arka açı" isteğine uymadı (v2 önden, v1
     gerçekçi kalem + yanlış set). v2'de minik Mira iki ayaklı → üretimde düzelt.
   - **KURALLAR (Kling beat'leri):**
     (1) Her replik için açık oyunculuk yaz: kim, nasıl söylüyor, ağız
         açılıyor.
     (2) Ardışık anahtar kareler arasında kamera açısı ≤ ~90° olsun; büyük
         dönüşte ara kare gerçekten arada bir açıdan çekilsin, ya da beat ikiye
         bölünüp "cut" yapılsın.
     (3) Kamera yolunu yaz: "camera stays on this side, never circles in
         front of them".
     (4) Bir beat iki denemede tutmazsa o beat'e `"model": "seedance25"`.
4. Her beat'i Whisper ile transkript et: model "Audio:" tarifindeki
   kelimeleri sesli okuyabiliyor → `mix.native_mute` ile sustur.
   0. saniyede başlangıç karesinden farklı kadraj yazarsan model sert kesme
   yapar → `trim_start_frames`.
5. `assemble` → `timeline.json`. `film_audio.py score` (ElevenLabs
   composition_plan, bölüm süreleri = beat süreleri, $0.60/dk) → `key`
   (tonik tespiti) → hikâyenin kilit sesleri (motif notaları, çan, gıcırtı…)
   `cues` ile beat-yerel zamanda birebir sentezlenir → `mix` (stem
   normalizasyonu + müzik otomasyonu + ducking, -16 LUFS). Kritik her anda
   ön plan marjını ölç (replik/nota, müziğin ≥6 dB üstünde).
6. `finish` → 1080p 16:9 master (lanczos + hafif gren) + kapanış jeneriği +
   9:16 blurfill. `clips` → 10–14 sn günlük dikey klipler.
Maliyet (2 dk, balina filmi): anahtar kareler ~$7 (reddedilenler dahil ~45
görsel), beat'ler ~$26.5 (Seedance 480p), müzik ~$1.2 → ~$35. Kling 4.0 720p
ile beat'ler ~$18.8 → toplam ~$27.

## 5. ÖZET — DEĞİŞMEZ KURALLAR
1. 5 günde bir 4:00-4:20 dk sinematik film (4 × 60-65s chapter).
2. TikTok: günde 1, sabah 06:00, 65s chapter (konu bütünlüğü).
3. FB/YT Shorts/IG: günde 2 (06:00 + 18:00), 20-25s sinematik highlight.
4. Uzun film YouTube'a (Osman onayıyla).
5. Konu bankasından yaratıcı+görsel güçlü tema. Jenerik yok.
6. Her chapter ≥1 hero shot, kamera dili, atmosfer ışık, sıfır boş kare.
7. Karakterler tutarlı (sert prompt+seed), imza replikler, insan asla.
8. Para: önden yükle, dry-run → tek test → tam üretim → QC → redo.


## 6. EP8+ DİREKTİFLERİ (Osman 2026-08-09)
1. ⚠️ **2026-11-25'te değişti:** Osman "kling4.0 kullanalim daha ucuz" dedi.
   `keyframe_film.py` artık varsayılan olarak Kling 4.0 kullanıyor (bkz. §4d
   anahtar kare zinciri). Aşağıdaki v25 kuralı, Kling'e taşınana kadar SADECE
   `generate_cartoon_seedance.py` için geçerli.
   **Seedance 2.5 (v25) HER BEAT'TE, HER ZAMAN kullanılır** (Osman 2026-08-09:
   "her zaman 2.5 sedance kullan") — mini/full artık varsayılan değil, sadece
   acil bütçe durumunda düşün. `--model` argparse varsayılanı "v25" yapıldı.
   Maliyet notu: tüm bölüm v25 ile ~$30-38'e çıkabilir (eski hibrit ~$24-27'ydi)
   — bölüm başı bakiye yüklemesini buna göre ($40-50) planla.
2. **Senaryolar daha dikkat çekici olsun** — konu bankası + görsel şok/merak/
   duygu/tekrar-büyü kancaları kuralı (bkz. §2) HER bölümde daha sıkı uygulanacak.
3. **TikTok chapter'larına jingle EKLENİR** (Osman 2026-08-09'da düzeltti: bir
   önceki "jingle kaldır" talimatı YANLIŞ anlaşılmıştı). Jingle, chapter süresi
   60sn'nin altında kalırsa onu 60sn+'a TAŞIYAN bir tampon/dolgu görevi görür —
   yani chapter kısa çıkarsa jingle ekleyerek 60sn eşiğini garantiye al.
4. **6 karakter aynı anda kadroda olabilir — ama SADECE v25 (Seedance 2.5)
   modelinde.** mini/full (2.0) hâlâ 4 ile sınırlı (referans kapasitesi düşük).
   Kod: `MAX_CAST = {"mini": 4, "full": 4, "v25": 6}` (generate_cartoon_seedance.py).
   Finale/aile-buluşması sahnelerinde artık TÜM aileyi (Oz+Mas+Bas+Saf+Sem+Mira)
   tek karede kullanabiliriz — ama bu sahneleri `"model": "v25"` işaretlemeyi UNUTMA.

## 7. EP9+ DİREKTİFLERİ (Osman 2026-08-16)

1. **Ekranda altyazı/konuşma yazısı YOK artık.** Osman: "bir daha ki sefere
   altta konuşma yazıları çıkmasın." `CartoonOverlay.tsx`'ten `<Subtitles>`
   bileşeni tamamen kaldırıldı (kod, konfigürasyon değil — bir daha eklenmesin,
   sadece başlık kartı kalır). Bu, TÜM gelecek bölüm/chapter/highlight
   render'larını otomatik kapsar.
2. **"6 karakter birlikte" bölümlerinde TUTARLILIK zorunlu.** Osman: "6
   karakteri aynı anda kullan, beatlerde aynısını yap, bazen 5 oluyor
   anlamıyorum, next week öyle yapma." Kural: bir bölüm "hep birlikte 6
   karakter" konseptiyle yazılıyorsa, senaryodaki HER TEK beat'in `"cast"`
   alanına altısı da (Oz, Mas, Bas, Saf, Sem, Mira) açıkça yazılır — bazı
   beat'lerde `"cast"` alanını boş bırakıp varsayılana (`[konuşan karakter]`
   → tek kişi) düşmek YASAK, bu 5/6 tutarsızlığının kök nedeniydi. Ayrıca
   `"model": "v25"` her beat'te sabitlenmeli (MAX_CAST=6 sadece v25'te).
3. **Fon müziği daha canlı/hareketli olsun.** Osman: "daha güzel fon
   müzikleri bul kullan hareketli olsun." `fetch_music.py`'deki QUERIES
   listesi jenerik/durgun terimlerden ("happy children", "kids funny")
   enerjik/macera temalı terimlere çevrildi ve havuzdan en alakalı (ilk 5)
   sonuçtan seçim yapılıyor (eskiden ilk 10'dan rastgele). Yine de her
   bölümde kulakla kontrol et — Pixabay'de "upbeat" etiketli her track
   gerçekten hareketli çıkmayabilir.
4. **Ses senkron mimarisi DEĞİŞTİ — artık Seedance'in KENDİ ürettiği ses
   izi kullanılıyor, bizim ayrı TTS'imizi tahmini bir gecikmeyle bindirme
   YÖNTEMİ TERK EDİLDİ.** Osman: "sesler uyuşmuyor... ayzı açıldığında ses
   çıkmıyor, önden veriyorsun, olmazsa seedance yapsın yapamaz mı." Kök
   sorun: `_speech_offset_s` zarf-korelasyonuyla TAHMİN yapıyordu ve bu
   tahmin en az 3 kez (Ep7, Ep8 ilk deneme, Ep8 ikinci deneme) yanlış çıktı
   — kulakla doğrulayamadığım için kör bir tahminceydi. Yeni yöntem:
   `generate_audio=True` ile Seedance'e ürettirdiğimiz ses izi (dudak
   hareketiyle BİRLİKTE üretildiği için senkronu garantili) doğrudan mux'ta
   kullanılıyor — offset tahmini yok. Referans TTS hâlâ karakter sesini
   yönlendirmek için Seedance'e gönderiliyor (`audio_urls`), sadece son
   videoya ARTIK bindirilmiyor. Sadece içerik filtresine takılıp
   `generate_audio=False`'a düşülen (şarkı vb.) beat'lerde eski TTS-bindirme
   yöntemine (best-effort offset) düşülüyor — bu nadir yol hâlâ eski riski
   taşıyor. **Ep9'da ilk birkaç beat'i üretir üretmez mutlaka DİNLE** (bu
   yöntem hiç test edilmedi, Osman'ın kulağıyla ilk kez Ep9'da doğrulanacak).

## 6. YAYINLAMA SIRASINDA SEO (publish/upload.py, Osman 2026-10-16/11-07)

upload-post.com'un gerçek API dokümanı kontrol edilip (tahmin edilmeden)
uygulanan kalıcı alanlar:
- **YouTube `tags[]`** (açıklamaya gömdüğümüz hashtag'lerden AYRI, YouTube'un
  kendi SEO etiket alanı) artık gönderiliyor, varsayılan hashtag listesinden
  dolduruluyor (`youtube_tags` script'te açıkça verilirse o kullanılır).
- `defaultLanguage`/`defaultAudioLanguage` = "en" (her şey İngilizce kuralı).
- ⚠️ **Dosya adı artık GERÇEK CÜMLE formatında, slug DEĞİL** (Osman
  2026-11-07: "file isimleri baslikla uyumlu gercek cumle seklinde olsun ki
  youtube da one ciksin" — "little-frog-meets-ribbit.mp4" tarzı tireli slug
  SPAM gibi okunuyormuş, gerçek bir başlık gibi değil). `_slug_filename()`
  artık sadece dosya sisteminde YASAK karakterleri (/ \ : * ? " < > | ve
  kontrol karakterleri) ve emoji'yi temizliyor, boşluk/noktalama/büyük-küçük
  harf AYNEN KALIYOR — yüklenen dosya adı video başlığıyla birebir aynı
  okunur bir cümle gibi görünüyor.
- Uygulanmayan/bekleyen maddeler (bkz. 2026-10-16 konuşması): özel thumbnail
  A/B testi (API var, kare seçimi ayrı iş), playlist linki (Osman'ın önce
  YouTube Studio'da playlist açması lazım), 24 saat unlisted-bekletme
  (`youtube_publish_at` ile mümkün ama tüm zamanlama mimarisini değiştirir —
  Osman onay vermedi, uygulanmadı). "İkinci hesaptan izleme" gibi etkileşim
  manipülasyonu KESİNLİKLE uygulanmayacak/otomatikleştirilmeyecek.

### ✅ ECS yayıncısı güncellendi (sorun 2026-11-21, çözüm 2026-11-26) + upload-post zamanlanmış gönderi
- Sorun: ECS publisher imajı GitHub `main`'den derleniyor ve Ekim'den (e0830fe)
  beri yerel commit'ler push edilmemişti → ECS'in bastığı shortlar
  `selfDeclaredMadeForKids`, YouTube `tags[]`/dil alanları OLMADAN ve
  `tmpXXXX.mp4` dosya adıyla gidiyordu.
- ÇÖZÜLDÜ 2026-11-26 (Osman: "go"): origin/main merge + push → `faeca98`.
  deploy.yml "Build & Push" ✅ → ECR `latest` = faeca98; publisher task def
  `:latest` kullanıyor → sonraki koşu yeni kodla.
- deploy.yml "Terraform Plan" Ekim'den beri HEP KIRMIZI. CI rolünde iki yetki eksik:
  SNS `GetTopicAttributes` ve S3 `GetBucketLifecycleConfiguration`. Bu yüzden
  Apply hep atlanıyor ve altyapıya dokunulmuyor. İmaj derlemesi bundan etkilenmiyor.
  ⚠️ `production` environment'ında koruma kuralı YOK. Yetki düzeltilirse Apply
  `-auto-approve` ile kendiliğinden koşar. O zaman önce plan çıktısını oku: plan,
  okuyamadığı parts bucket'ını "silinmiş" sanıyor ve yeniden yaratmak istiyor.
- Tarih hatası, ÇÖZÜLDÜ (c6a5242):
  - Eskiden: ECS container'ı UTC'de. pm slotu 19:00 ET, UTC'de ERTESİ güne denk geliyor. Bu yüzden kuyrukta boşluktan sonraki ilk kayıt bir akşam ERKEN çıkıyordu.
  - SİGORTA-1 de UTC damgalarını Mac yedek cron'unun YEREL tarihiyle karşılaştırıyordu.
  - Şimdi: `publish_queue.py` tüm gün karşılaştırmalarını New York tarihiyle yapıyor (`et_date()`). Damgalar UTC kalıyor.
  - Canlı kuyruğun kopyasıyla simüle edildi: 26 Kas–3 Ara arasında hiçbir şey basılmıyor. 2 Aralık'ta çıkması gereken pm kaydı artık 1 Aralık değil 2 Aralık'ta çıkıyor.
- Yeni: `upload.publish(..., schedule_at="YYYY-MM-DDTHH:MM:SS",
  timezone="America/New_York")` → upload-post işi sunucuda tutar, o saatte
  basar (202 + job_id). Zamanlayıcı tekrarlanan `tags[]` alanını SAKLAMIYOR →
  ardından `PATCH /api/uploadposts/schedule/<job_id>` `{"fields":{"tags":[…]}}`
  (doğrulandı: başlık/açıklama korunuyor). Liste: `GET /api/uploadposts/schedule`,
  iptal: `DELETE /api/uploadposts/schedule/<job_id>`. Zamanlanmış işte TikTok
  retry mantığı (inbox/kota) çalışmaz.
- İlk kullanım: "The Night the Whales Sang" 9 klibi (22–30 Kasım 19:00 ET,
  4 platform) — `out/films/the_night_the_whales_sang/schedule_clips.py`.
  Kuyruk kayıtlarına `published_at` = zamanlanan UTC anı + `scheduled_jobs`
  yazıldı → ECS bunları atlar, günde-tek-yayın sigortası o akşamlar pm slotunu
  kapatır (aynı akşam ikinci short çıkmaz).
