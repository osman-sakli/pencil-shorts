# Pen Family × Kling 4.0 — Anahtar Kare Film Rehberi

> Senaryodan yayına kadar her adım. Fiyatlar 2026-11-25 tarihli fal.ai liste fiyatıdır. Model davranışları aynı gün iki gerçek testle ölçüldü (bkz. §10).
>
> **Sürüm 1.0 · 2026-11-25.** Ana kopya: `pencil-shorts/docs/KLING4_FILM_PLAYBOOK.md`. Başka yerlerdeki kopyalar bu dosyanın anlık görüntüsüdür.

## İçindekiler
1. [Tek sayfada özet](#1-tek-sayfada-özet)
2. [Kling 4.0 model kartı](#2-kling-40-model-kartı)
3. [Neden Kling, ne zaman Seedance](#3-neden-kling-ne-zaman-seedance)
4. [Yöntem: anahtar kare zinciri](#4-yöntem-anahtar-kare-zinciri)
5. [Senaryo yazım kuralları](#5-senaryo-yazım-kuralları)
6. [Prompt şablonları](#6-prompt-şablonları)
7. [Film JSON iskeleti](#7-film-json-iskeleti)
8. [Üretim akışı](#8-üretim-akışı)
9. [Kalite kontrol](#9-kalite-kontrol)
10. [Test kanıtları](#10-test-kanıtları-2026-11-25)
11. [Bütçe](#11-bütçe)
12. [Yayın ve klipler](#12-yayın-ve-klipler)
13. [Riskler ve açık sorular](#13-riskler-ve-açık-sorular)
14. [Değişiklik geçmişi](#14-değişiklik-geçmişi)

---

## 1. Tek sayfada özet

**Model:** Kling 4.0 image-to-video (fal.ai `kling/v4/image-to-video`), 720p. 2 dakikalık bir filmin bütün beat'leri **$18.84**.

**Yöntem:** Her beat'in ilk ve son karesi önce fotoğraf olarak üretilir ve onaylanır. Video bu iki kare arasında üretilir. Beat N'nin son karesi, beat N+1'in ilk karesidir. Böylece geçişlerde karakter kayması olmaz.

**Altın kurallar**
1. Altı karakter (Oz, Mas, Bas, Saf, Sem, Mira) her planda görünür.
   - Boy sırası: Oz > Mas > Bas > Saf > Sem > Mira.
   - İnsan yok.
   - Her kalem tek bir metal tükenmez ucu üstünde durur. Bacak, ayak, ayakkabı, etek, saç yok.
2. Yayınlanan her şey İngilizcedir ve adı "Pen Family"dir. Anlatı içeriğine altyazı basılmaz.
3. İlk kare aksiyonun ortasında açılır. "Slow push-in" ya da "establishing shot" ile açılış yasak, çünkü izleyici 3. saniyede düşüyor.
4. Konu kategorisi ve çözüm mekaniği önceki bölümleri tekrar etmez (§5.2).
5. Her beat prompt'u saniye saniye yazılır: `0-2s: … 2-5s: … 5-8s: …`.
6. Her replik için kim konuşuyor, nasıl söylüyor ve ağzı nasıl hareket ediyor, açıkça yazılır:
   `MAS … clearly calls out "Mira?!" — her mouth opens wide on the line.`
   Bu yazılmazsa Kling karakteri neredeyse hiç konuşturmuyor.
7. Ardışık iki anahtar kare arasında kamera açısı en fazla ~90° değişir. Daha büyük dönüş için gerçekten ara açıdan çekilmiş bir ara kare ya da kesmeyle ikiye bölünmüş beat gerekir.
8. Kamera yolu açıkça yazılır, dolanma ve savrulma yasaklanır: `the camera never circles in front of them — no orbit, no whip pans`.
9. Müzik Kling'e yaptırılmaz. Kling yalnızca efekt, ambiyans ve replikleri üretir. Müzik ve hikâyenin kilit sesleri post-prodüksiyonda eklenir.
10. Para harcayan her adım açık onay ister. Sıra: `--dry-run` ($0) → tek test beat'i → tam üretim → QC → yalnızca bozuk beat'leri yeniden üret.
11. Her anahtar kare varyantı gözle incelenir. Mira'nın ve Sem'in uçlarına yakınlaştırarak bak.
12. Bir beat iki Kling denemesinde de tutmazsa yalnızca o beat Seedance 2.5 ile üretilir.

---

## 2. Kling 4.0 model kartı

| Parametre | Değer | Not |
|---|---|---|
| `start_image_url` | zorunlu | İlk kare, birebir pinlenir |
| `end_image_url` | opsiyonel | Son kare, birebir pinlenir. Zincir için şart |
| `middle_image_urls` | en fazla 8 | Ara kareler. Pinlenir ama **zamanını Kling seçer** |
| `duration` | 3–30 sn, tam sayı | |
| `resolution` | `720p` · `1080p` · `4k` | 480p yok |
| `hdr` | `false` | Yalnızca 1080p/4K'da, ek ücretli |
| `prompt` | opsiyonel | ~1.100–1.800 karakter sorunsuz çalıştı |
| `multi_prompt` | opsiyonel | Çoklu çekim üretir, aralarda **kesme** olur. Tek sürekli plan için kullanma |

**Ölçülen çıktı özellikleri**
- Kadraj, anahtar karenin oranını izler: 2752×1536 → 1280×716 (720p).
- fps sabit değil: bizim iki testte 24, fal'ın örneklerinde 30. Birleştirici her beat'in fps'ini ölçerek çalışır.
- Ses her zaman açık, kapatma bayrağı yok. AAC 48 kHz stereo; Seedance'ten ~10 dB yüksek (ortalama −21 dB). Miksaj stem'leri normalize eder.
- Üretim süresi: 8 saniyelik bir beat 4–4.5 dakika.

**Fiyat (fal, saniye başına):**

| Çözünürlük | Fiyat |
|---|---|
| 720p | $0.157 |
| 1080p | $0.235 |
| 4K | $0.549 |
| HDR eki | +$0.047 (1080p) · +$0.078 (4K) |

Fiyatı doğrulamak için: `GET https://api.fal.ai/v1/models/pricing?endpoint_id=kling/v4/image-to-video` (header `Authorization: Key $FAL_KEY`).

**Kardeş uç noktalar**

| Uç nokta | Fiyat | Durum |
|---|---|---|
| `kling/v4/flash/image-to-video` | $0.094/sn, yalnızca 720p, 3–20 sn | ❌ Son kare almıyor, zincirde kullanılamaz |
| `kling/v4/reference-to-video` | i2v ile aynı | Referans görseller (`@Image1…10`), karakter elementleri (≤7), ses kimlikleri (`voice_ids` ≤3) ve başlangıç/ara/son kare alıyor. **Henüz test edilmedi.** Karakter seslerini bölümler arası sabitlemek için en güçlü aday |

---

## 3. Neden Kling, ne zaman Seedance

**2 dakikalık film (120 sn beat)**

| Model ve çözünürlük | $/sn | 2 dk beat maliyeti |
|---|---|---|
| **Kling 4.0 · 720p** | **0.157** | **$18.84** |
| Kling 4.0 · 1080p | 0.235 | $28.20 |
| Seedance 2.5 · 480p (balina filmi bununla yapıldı) | 0.2205 | $26.46 |
| Seedance 2.5 · 720p | 0.473 | $56.76 |

**Kling'in güçlü yanları** (ölçüldü, §10):
- Ucuz.
- Keskin görüntü.
- Anahtar kareye çok sadık: fark 2–3/255, Seedance'te 25–27/255.
- Oyunculuk açıkça yazılırsa canlı oynuyor.

**Kling'in zayıf yanları:**
- Yönetim yazılmazsa anahtar karelerin yakınında bekleyip aksiyonu ortaya sıkıştırıyor.
- İki kare arasında kamera açısı çok farklıysa aileyi dolanıp savruluyor.

**Seedance'e dönüş:** Bir beat iki Kling denemesinde de tutmazsa (oyunculuk ya da kamera) o beat'e `"model": "seedance25"` yazılır. Seedance'i **720p**'de kullan ($0.473/sn). 480p Seedance ile 720p Kling karışırsa beat'ler arasında keskinlik farkı görünür.

---

## 4. Yöntem: anahtar kare zinciri

```
K1 ──B1──▶ K2 ──B2──▶ K3      K4 ──B3──▶ K5 ──B4──▶ K6 …
  (open)     (match)    (cut)     (match)
```

- **match:** Beat N'nin son karesi beat N+1'in ilk karesidir, ikisi de aynı onaylı görsel. Geçiş görünmez.
- **cut:** Sahne ya da mekân değişir. Yeni beat yeni bir başlangıç karesiyle açılır.
- **Ara kare (`middle`):** Uzun ya da çok hareketli beat'lerde aksiyonun ortasını sabitler (§5.7).
- **Tasarım çapaları (A1, A2 …):** Yeni bir yaratık, mekân ya da obje önce tek başına tasarlanır, sonra anahtar karelerde referans olarak kullanılır.

**Her anahtar karenin referansları:**
- Etiketli, gerçek boy sıralı lineup.
- 6 kanonik sprite (`characters/sprites/nursery/*_transparent.png`). Çıplak `sem.png` kullanma, eski bacaklı sürüm.
- Bir önceki onaylı kare, bir notla. Örnek not: "same room seconds earlier — keep set, lighting, designs".

**Görsel modeli:** Nano Banana Pro edit (`fal-ai/nano-banana-pro/edit`), 2K, 16:9, görsel başına ~$0.15, her kare için 2 varyant.

---

## 5. Senaryo yazım kuralları

### 5.1 Değişmez Pen Family kuralları

| Karakter | Rol | Yaş | Boy | Renk | İmza detaylar |
|---|---|---|---|---|---|
| **Oz** | Baba | 35 | 18.5 cm (en uzun) | Kraliyet mavisi | Koyu mavi kapak, yuvarlak siyah gözlük, mavi çizgili kravat |
| **Mas** | Anne | 32 | 17 cm | Pembe | Kapakta kıvrık pembe klips, uzun kirpikler, beyaz inci kolye, göğüste küçük pembe kalp |
| **Bas** | Abla (genç) | 16 | 15 cm | Turkuaz | Pembe fiyonklu beyaz kapak, mor güneş gözlüğü, pembe telefon, turuncu çapraz çanta |
| **Saf** | Küçük abla | 9 | 10.5 cm | Mor | Kapakta büyük mor fiyonk, mor gözlük, göğüste sarı yıldız |
| **Sem** | Küçük erkek kardeş | 4 | 7.5 cm | Yeşil | Koyu yeşil kare kapak, yeşil kapüşonlu, pembe yanaklar, yüzün tam ortasında yuvarlak yeşil burun |
| **Mira** | Bebek | 1 | 5 cm (en küçük) | Parlak sarı | Küçük sarı fiyonk, iri kahverengi gözler, pembe emzik, minik inci kolye |

- **Uç kuralı:**
  - Hepsi tükenmez kalemdir. Uç gümüş/metal konidir, ahşap kurşun kalem ucu değildir.
  - Kollar küçük ve yuvarlaktır, gövde sert bir kalem silindiridir.
  - Duygu yüzden, kollardan ve gövde eğiminden gelir.
  - Hayvanlarda uç olmaz, normal patileri vardır.
- **İnsan asla:** çerçevede, TV'de, camda ve yansımada da.
- **Altı karakter her planda,** yakın planda arka planda flu da olsa. Mira'yı alışkanlıkla dışarıda bırakma.
- **Mira kelime söylemez:** yalnızca bebek agulaması ("Gaga!", "Ba-ba!", "Ooooh!").
- **İmza replikler tanınırlık için tekrar eder:** Sem "Boom boom!", Oz "Family meeting!", Mira'nın agulaması.

### 5.2 Hikâye, kanca, çeşitlilik
- **Dört kancadan en az ikisi:**
  - Görsel şok, ilk 2 saniyede.
  - Merak boşluğu.
  - Duygu.
  - Tekrarlanan büyü: melodi, replik ya da dans.
- **Açılış:** İlk karede aksiyon zaten oluyor ("mid-gasp", "mid-roar"). Her beat'in kendi mini kancası var.
- **Kurulum → ödeme:** Erken gösterilen bir obje sonunda anahtar olur. Balina filminde Bas, Mira'nın ksilofonuna el koyup çantasına atıyordu; finalde geri veriyor.
- **Çözüm:** Tek bir "hep birlikte parlama" anı yerine karakterlerin farklı becerileri sırayla getirir. Örnekler: Saf'ın merakı ipucu bulur, Sem'in kazası çözümü tetikler, Mira son dokunuşu yapar. "El ele / daire olup parlama" çözümü **yakıldı**, kullanma.
- **Ton:** Oddbods gibi. Hızlı tempo, karakter kişiliğinden doğan fiziksel komedi, farklı mekânlar arasında akıcı vinyetler. Her beat'te konuşma şart değil.
- **Final:** İlla grup sarılması değil. Bir şaka, bir imza replik ya da küçük bir sürpriz de olur.

**Kullanılmış konu kategorileri.** Kategoriyi tekrar etme; konunun kılığını değiştirmek yetmez.

| Bölüm | Kategori |
|---|---|
| The Great Cookie Mystery | Kim yaptı / dedektiflik |
| Grandpa Pen's Secret Treasure Map | Hazine avı, bilmeceler |
| The Little Star Who Fell From the Sky | Düşen yaratığı evine döndürme |
| The Pencil Family Band | Yağmurlu gün, grup kurma / gösteri |
| The Color Thief | Gizem: renk hırsızı (sürpriz suçlu) |
| The Tiny Glowing Door | Küçülme / ölçek değişimi |
| The Last Firefly | Doğayı kurtarma |
| The River of Living Ink | Büyülü diyara geçit |
| Upside-Down Day | Evde yerçekimi / fizik ters dönüyor |
| The Great Balloon Chase | Şehir boyu kovalamaca |
| We Traveled Back to Dinosaur Time | Zaman yolculuğu |
| Dad's Stand-Up Disaster | Komedi gösterisi (reddedildi: espriler görsel değil) |
| The Night the Whales Sang | Harika yaratıklarla karşılaşma ve iletişim (şarkı) |

**Henüz kullanılmamış alan örnekleri** (yine de kontrol et):
- Yarışma / spor günü
- Büyüyen bir yanlış anlaşılma (fars)
- Ters giden icat
- Rol değişimi (anne ile baba bir günlüğüne yer değiştirir)
- Bas'ın bebek bakıcılığı kaosu
- Kamp / doğada hayatta kalma
- Sürpriz parti planı

### 5.3 Beat tasarımı
- **Süre:** 3–30 sn arası, en verimlisi 6–13 sn. 2 dakika ≈ 10–12 beat. Az ve uzun beat, az geçiş demek.
- **Beat alanları:**
  - `id`, `start`, `end`, gerekirse `middle`, `duration`
  - `cut_in`: `open` / `match` / `cut`
  - `music`: o beat'in müzik bölümünün adı
  - `prompt`
  - `screen`: insan için Türkçe sahne kartı (ad, kamera, aksiyon, VFX). İç kullanım içindir, yayınlanmaz.
- **Zaman çizelgesi prompt'ta yazılır:** `0-2s / 2-5s / 5-8s`.
  - Son 1–2 saniyeyi son karenin pozuna yerleşme olarak yaz ("they slow down and stop …").
  - Kling son kareye erken varıp bekleme eğiliminde; bunu hikâyenin parçası yap.
- **0. saniyede başlangıç karesinden farklı bir kadraj yazma.** Model içeride sert kesme yapar; Seedance'te B1'de 6 kare sonra oldu. Gerekirse `trim_start_frames` ile kırp.
- **VFX dili her beat'te somut ve mekâna özgü olsun:** parçacıklar, ışık izleri, toz, kıvılcım, hacimsel ışık.

### 5.4 Kamera
- **Ardışık anahtar kareler arasında açı farkı ≤ ~90°.** Test 2'de ara kare ile son kare arasındaki fark ~180° idi. Kling aileyi dolanıp yüzlerine döndü, sonra arkalarına savruldu. Hareket tepe değeri Seedance'in ~3 katıydı.
- **Kamera yolunu fiille yaz:** "glides forward", "slowly cranes up", "tracks alongside at their height", "stays on this side of the room".
- **Yasakları da yaz:** "no whip pans, no orbit, no shaky camera, no heavy motion blur; the camera never circles in front of them."
- **180° dönüş gerekiyorsa:**
  - (a) İki beat'e böl, araya `cut` koy.
  - (b) ~60°'lik adımlarla 2 ara kare kullan. Bu seçenek henüz test edilmedi.
- **Hero shot:** Her filmde en az bir geniş, sinematik plan (ışık, parçacık). Açılış beat'i dışında yavaş kamera serbest.

### 5.5 Diyalog ve oyunculuk
**Şablon:**
```
<NAME>, <visual id>, <body action>; <she/he> clearly <says | calls out | whispers | gasps> "<LINE>" — <her/his> mouth opens wide on the line.
```
- Replik kısa olsun: 1–5 kelime. Bir beat'te en fazla 1–2 replik, aynı anda tek konuşan.
- Replik, prompt'un sonundaki `Audio:` listesinde tekrar edilir: `Mas's clear line "Mira?!"`.
- Konuşmayı beat'lere yay: bir beat'teki repliğe bir sonraki beat'te cevap verilsin. Konuşan karakteri değiştir.
- **Kanıt:**
  - Test 1'de `she gasps: "Mira?!"` yazılmıştı. Mas neredeyse hiç artiküle etmedi.
  - Test 2'de şablonla yazıldı. Replik net ("Mira!"), ağız replikle kocaman açılıyor, kollar açık.

### 5.6 Ses
- **Kling'in sesi kapatılamaz.** Bu yüzden ne istendiğini yaz: efekt ve ambiyans listesi artı replikler. `NO music, NO score, NO singing` kuralı VIDEO_RULES'ta var.
- **Hikâyenin kilit sesleri** (motif notaları, sihir sesi, yaratık sesi) Kling'e yaptırılmaz. Prompt'a `NO <x> sounds` yaz, post-prodüksiyonda birebir sentezle (`cues`).
- **Müzik:** ElevenLabs composition plan; bölüm süreleri beat süreleriyle aynı. 2 dakika ~$1.2. Şarkı gerekirse vokaller Suno ile.
- **Kling sesini Whisper'ın çok dilli `small` modeliyle dinle.** `small.en`, Kling'in "Mira?" repliğini "Ge O" diye duydu.
- **İstenmeyen konuşmayı** (prompt talimatını sesli okuma gibi) miksajda `native_mute` ile sustur.

### 5.7 Ara anahtar kare (`middle`)
- **Ne zaman:** Yolculuk ya da koşu içeren, büyük durum değişimi olan veya 8 saniyeden uzun beat'lerde.
- **Kaç tane:** 1, gerekirse 2. Kling en fazla 8 alır.
- **Zamanlamayı Kling seçer.** 8 saniyelik testte ara kare (K5m) 2.25. saniyeye düştü; prompt aksiyonu "2-5s" diye başlatıyordu.
  - Hipotez (test edilmedi): Kling ara kareyi, prompt zaman çizelgesinde o pozun anlatıldığı ana yerleştiriyor.
  - Bu yüzden ara karenin pozunu prompt'ta açık bir saniyeyle bağla: "at 4s they are halfway across the rug".
- **Kamera açısı gerçekten arada olmalı:** başlangıç→ara ≤ 90°, ara→son ≤ 90°. Nano Banana açı isteğine her zaman uymuyor (test 2'de önden çizdi), üretilen karede açıyı kontrol et.

### 5.8 Klip planı (günlük shortlar)
- Senaryoyu yazarken ~9 klip anını da işaretle. Her biri 10–14 sn, tek tutarlı an, kendi kancasıyla. Balina filminden örnekler: "Only the baby saw them...", "Wrong answer Dad!".
- Instagram ≤ 20 sn. Günde tek short.
- Klip başlığı gerçek bir cümle olur; yükleme dosyasının adı da aynı cümle.

### 5.9 Senaryo ön kontrol listesi
- [ ] Konu kategorisi kullanılmamış (§5.2 tablosu)
- [ ] Çözüm mekaniği farklı; karakter becerileri sırayla devreye giriyor
- [ ] Beat 0 aksiyonun ortasında açılıyor
- [ ] Dört kancadan en az ikisi var; kurulum→ödeme objesi var
- [ ] Altı karakter her planda; Mira bilinçli olarak dahil
- [ ] Her beat'te zaman çizelgesi, kamera yolu ve yasakları, replik şablonu, `Audio:` listesi var
- [ ] Ardışık kareler arası açı ≤ 90°; büyük dönüş için kesme ya da ara kare var
- [ ] Beat süreleri 3–30 sn; toplam süre hedefte
- [ ] ~9 klip anı ve gerçek cümle başlıkları işaretli
- [ ] Müzik bölümleri beat süreleriyle eşleşiyor; kilit sesler `cues`'ta
- [ ] Yayınlanacak her metin İngilizce (`screen` kartları iç kullanım, Türkçe olabilir)

---

## 6. Prompt şablonları

### 6.1 STYLE — anahtar kareler için
```
A single cinematic film frame from a premium 3D animated family feature film, widescreen 16:9. Rendered like a top Hollywood animation studio: glossy, high-detail stylized 3D characters, physically based global illumination, volumetric light shafts and soft atmospheric haze, shallow depth of field with creamy bokeh, subtle anamorphic lens flares, rich cinematic color grading — warm amber tungsten light indoors versus cool moonlit teal-blue light outdoors, in the spirit of classic 1980s family adventure films. Magical, warm, emotional, child-friendly; never scary.
```
Işık paleti filme göre değişebilir; gerisi sabit kalır.

### 6.2 CAST — anahtar kareler için
```
THE PEN FAMILY are living ballpoint pens and the only characters in this world — there are NO humans anywhere (no people, no human hands, no human faces in pictures or windows). Each family member must match the reference images EXACTLY (same colors, cap, face, eyes, accessories and body shape — no redesign, no added clothing): OZ the dad = the tallest; royal-blue pen with a darker blue cap, round black glasses, a blue striped necktie on his body. MAS the mom = slightly shorter than Oz; pink pen with a curled pink clip on her cap, long eyelashes, a white pearl necklace and a small pink heart on her chest. BAS the teen sister = shorter than Mas; teal pen with a white cap topped by a pink bow, purple sunglasses, a pink smartphone, an orange crossbody purse. SAF the 9-year-old sister = clearly shorter, about half of Oz's height; purple pen with a big purple bow on her cap, purple glasses, a yellow star on her chest. SEM the 4-year-old brother = small and chubby, well below Saf; green pen with a dark-green square cap, a green hoodie, rosy cheeks and a small round green nose centered on his face. MIRA the 1-year-old baby = the tiniest, about a quarter of Oz's height; bright yellow pen with a little yellow bow on top, big brown eyes, a pink pacifier and a tiny pearl necklace. Every pen has small rounded cartoon arms and hands and stands balanced on its single pen tip — they have NO legs, NO knees, NO feet, NO shoes, NO skirts, NO hair; their bodies stay rigid pen-shaped cylinders and all emotion comes from faces, arms and body tilt. Height order always: Oz > Mas > Bas > Saf > Sem > Mira. ALL SIX family members appear in every shot unless the shot says otherwise. Only the characters named for this shot appear — no duplicates, no extra pens. No text, letters, captions, logos or watermarks anywhere.
```

### 6.3 VIDEO_RULES — her beat prompt'unun sonuna otomatik eklenir
```
Keep every character exactly as in the start and end frames — same colors, faces, glasses, bows, accessories, proportions and height order (Oz tallest > Mas > Bas > Saf > Sem > baby Mira tiniest); every pen moves by hopping or gliding on its single pen tip — no legs, no feet, no shoes, no skirts, no hair ever appear; all six family members stay recognizable throughout. No humans anywhere, no extra characters, no text or captions. Smooth, cinematic, physically believable motion with premium 3D animated feature-film quality. AUDIO: realistic sound effects and ambience only, plus exactly the spoken lines written here — NO music, NO score, NO singing, NO whale sounds.
```
"NO whale sounds" balina filmine özeldi. Yeni filmde, o filmin post-prodüksiyonda sentezlenecek kilit sesini yaz.

### 6.4 Anahtar kare prompt'u
```
{STYLE} {CAST} SHOT: <where the camera is, its height and lens feel>. <Who stands where, left to right, with correct heights>. <Each character's exact pose and expression>. <Props and continuity details carried over from the previous frame>. <Light and VFX>. All six visible.
```
Referans notu örneği:
```json
{"ref": "K5", "note": "the same living room seconds earlier — keep the set, furniture, colors, lighting and the on-model character designs"}
```

### 6.5 Beat prompt'u — önerilen şablon
```
Continuous shot, no cuts. 0-2s: <NAME>, <visual id>, <action>; <she> clearly <calls out> "<LINE>" — <her> mouth opens wide on the line. 2-5s: <group action with concrete props>, while the camera <explicit path, e.g. glides forward and stays on this side of the room>. 5-8s: <they slow down and settle into the end-frame pose>. Smooth, steady camera — no whip pans, no orbit, no shaky camera, no heavy motion blur; the camera never circles in front of them. Audio: <SFX 1>, <NAME>'s clear line "<LINE>", <SFX 2>, <SFX 3>, then <closing sound or hush>.
```

### 6.6 Gerçek örnek — test 2'de oyunculuğu düzelten prompt (balina filmi, B4)
```
Continuous shot, no cuts. 0-2s: MAS, the pink pen mom with the pearl necklace, turns her whole body toward the empty playpen, her eyes go wide and she clearly calls out "Mira?!" — her mouth opens wide on the line. 2-5s: the whole family springs up at once — Oz's newspaper flies into the air, Saf's book drops, Sem leaps off the rug, Bas jumps up from the sofa clutching her phone — and they all hop quickly on their pen tips across the room toward the glowing glass door while the camera glides smoothly around behind them. 5-8s: they slow down and stop side by side at the threshold, frozen, staring out into the blinding blue-white light where tiny Mira stands far out on the lawn. Smooth, steady camera — no whip pans, no shaky camera, no heavy motion blur. Audio: Mas's gasp and her clear line "Mira?!", quick tapping pen-tip hops, a paper flutter, a book thud, curtains whipping in the wind, then a sudden hush.
```
Bu prompt oyunculuğu düzeltti, kamerayı düzeltmedi. Kamera için eklenecek cümle (henüz test edilmedi): "… while the camera stays on this side of the room and glides forward behind them — it never circles in front of them."

---

## 7. Film JSON iskeleti

Dosya: `examples/films/<slug>.json`.

```json
{
  "slug": "the_new_film",
  "title": "The New Film",
  "logline": "One sentence that sells the story.",
  "motif": "The repeating magic: a melody, a line or a dance.",
  "resolution": "720p",
  "model": "kling4",
  "tokens": {
    "STYLE": "see §6.1",
    "CAST": "see §6.2",
    "LIVING": "a reusable set description",
    "VIDEO_RULES": "see §6.3"
  },
  "images": [
    {"id": "A1", "kind": "design", "refs": [], "prompt": "Character design sheet ... {CREATURE} ..."},
    {"id": "K1", "kind": "keyframe",
     "refs": ["lineup", "oz", "mas", "bas", "saf", "sem", "mira"],
     "prompt": "{STYLE} {CAST} SHOT: ..."},
    {"id": "K2", "kind": "keyframe",
     "refs": ["lineup", "oz", "mas", "bas", "saf", "sem", "mira",
              {"ref": "K1", "note": "the same place seconds earlier — keep set, lighting, designs"}],
     "prompt": "{STYLE} {CAST} SHOT: ..."}
  ],
  "beats": [
    {"id": "B1", "start": "K1", "end": "K2", "middle": ["K1m"], "duration": 10,
     "cut_in": "open", "music": "Wonder",
     "prompt": "Continuous shot, no cuts. 0-2s: ...",
     "screen": {"name": "SAHNE ADI", "camera": "...", "action": "...", "vfx": "..."}}
  ],
  "score": {
    "positive_global_styles": ["cinematic orchestral film score", "..."],
    "negative_global_styles": ["drum kit", "sung lyrics", "..."],
    "sections": [{"section_name": "Wonder", "duration_ms": 10000,
                  "positive_local_styles": ["..."], "negative_local_styles": ["..."]}]
  },
  "cues": [{"beat": "B1", "t": 0.05, "type": "motif", "note": "mi", "dur": 0.75}],
  "mix": {"tonic": "D", "native_lufs": -20.0, "designed_lufs": -19.0, "score_lufs": -12.2,
          "native_mute": [["B3", 0.0, 1.65]], "score_auto": []},
  "clips": [{"id": "hook1", "from": ["B1", 0.0], "to": ["B1", 10.8], "hook": "A real sentence title"}]
}
```

- `model` alanı opsiyonel; varsayılan zaten `kling4`. Tek bir beat için `"model": "seedance25"` yazılabilir.
- `score.sections` süreleri beat süreleriyle birebir aynı olmalı.
- `cues` zamanları beat'in kendi saniyesiyle yazılır.

---

## 8. Üretim akışı

| # | Adım | Komut | Maliyet | Onay |
|---|---|---|---|---|
| 1 | Senaryo ve film JSON | `examples/films/<slug>.json` | $0 | Osman senaryoyu onaylar |
| 2 | Referanslar | `refs` | $0 | |
| 3 | Tasarım çapaları ve anahtar kareler | `images --only … --variants 2` | ~$0.15/görsel | ✅ |
| 4 | İnceleme ve seçim | `sheet`, `pick` | $0 | |
| 5 | Ön kontrol | `beats --dry-run` | $0 | |
| 6 | Tek test beat'i | `beats --only B1` | ~$1–2 | ✅ |
| 7 | Tam üretim | `beats --parallel 3` | ~$19 | ✅ |
| 8 | QC ve yeniden üretim | `beats --only Bx` | beat başına ~$1–2 | ✅ |
| 9 | Birleştirme | `assemble` | $0 | |
| 10 | Müzik, kilit sesler, miksaj | `film_audio.py score / key / mix` | ~$1.2 | ✅ |
| 11 | 16:9 master ve 9:16 dikey | `finish` | $0 | |
| 12 | Günlük klipler | `clips` | $0 | |
| 13 | Yayın | upload-post (§12) | — | Uzun film için onay |

```bash
F=examples/films/<slug>.json
python3 pipeline/keyframe_film.py refs     $F
python3 pipeline/keyframe_film.py images   $F --only A1,K1,K2 --variants 2
python3 pipeline/keyframe_film.py sheet    $F --only K1,K2
python3 pipeline/keyframe_film.py pick     $F K1=2 K2=1
python3 pipeline/keyframe_film.py beats    $F --dry-run                 # her beat'in modeli, maliyeti ve argümanları — $0
python3 pipeline/keyframe_film.py beats    $F --only B1                 # önce tek beat
python3 pipeline/keyframe_film.py beats    $F --parallel 3              # sonra hepsi
python3 pipeline/keyframe_film.py assemble $F
python3 pipeline/film_audio.py    score    $F
python3 pipeline/film_audio.py    key      $F
python3 pipeline/film_audio.py    mix      $F
python3 pipeline/keyframe_film.py finish   $F
python3 pipeline/keyframe_film.py clips    $F
```
Yalnızca bir beat'i Seedance'e almak için: `beats $F --only B7 --model seedance25 --resolution 720p`.

---

## 9. Kalite kontrol

### 9.1 Anahtar kare (her varyant)
- [ ] Altı karakter var, boy sırası doğru, tasarımlar birebir: renk, kapak, gözlük, fiyonk, aksesuar
- [ ] Her kalem tek metal uç üstünde. Mira'ya ve Sem'e yakınlaştır; test 2'nin ara karesinde Mira iki ayaklıydı
- [ ] İnsan yok (çerçeve, TV, cam dahil), yazı yok, fazladan kalem yok
- [ ] Karakterler gerçekçi tükenmez kaleme dönüşmemiş (test 2'nin ilk varyantı bu yüzden elendi)
- [ ] Set önceki kareyle aynı: kapı tipi, mobilya, ışık
- [ ] Ara karede kamera açısı gerçekten arada

### 9.2 Beat (ücretsiz ölçümler)
| Kontrol | Nasıl | Hedef |
|---|---|---|
| Sınır sadakati | İlk kare ↔ başlangıç karesi, son kare ↔ bitiş karesi; 640×360'ta ortalama mutlak fark | Kling < 5/255 (ölçülen 2–3) |
| Ara kare | Her kare ↔ ara kare; en düşük fark ve zamanı | < 10/255 (ölçülen 8.3) |
| Hareket profili | 160×90 gri kareler, 1/6 sn arayla fark, 0.5 sn ortalaması | Tepe ≤ ~25. 35'in üstündeyse savrulma/dolanma şüphesi, kareleri incele. Sezgisel eşik: Seedance 16.8, kötü Kling çekimleri 49–54 |
| Kareler | 3×3 sayfa ve 0–5 sn arası 0.5 sn'lik sık sayfa | Altı karakter, uç kuralı, insan yok, mantıklı kamera |
| Replik | Whisper `small` (çok dilli), kelime zamanlarıyla | Doğru kelimeler; prompt talimatı sesli okunmamış |
| Dudak senkronu | Konuşanın yüzü kırpılır; replik anının ±0.5 sn'si, 0.25 sn adımlarla | Ağız replikle açılıyor |
| Ses seviyesi | `volumedetect` | Bilgi amaçlı; miksaj normalize eder |

**Karar:**
- Geçti → devam.
- Prompt ya da kare düzeltilebilir → bir deneme daha.
- İki denemede de kaldı → o beat Seedance 2.5 ile, 720p'de.

### 9.3 Film
- [ ] Geçişlerde atlama yok (match kesmelerinde kare farkını ölç)
- [ ] Kilit anlarda replik ve nota, müziğin en az 6 dB üstünde
- [ ] Master −16 LUFS; kapanış jeneriği var; 9:16 blurfill çıktısı hazır
- [ ] Her klip anı kesilmeden önce izlendi

---

## 10. Test kanıtları (2026-11-25)

Balina filminin B4 beat'i (8 sn), aynı onaylı K5→K6 kareleriyle üç kez üretildi.

| | Seedance 2.5 · 480p (filmdeki) | Kling test 1 · 720p | Kling test 2 · 720p |
|---|---|---|---|
| Girdi | Başlangıç + son kare | Başlangıç + son kare | + ara kare + güçlü yönetim |
| İlk kare ↔ K5 | 27.3/255 | **3.1** | **2.9** |
| Son kare ↔ K6 | 24.6/255 | **2.0** | **2.0** |
| Ara kare ↔ K5m | — | — | 8.3, **2.25. sn'de** (ortada değil) |
| Hareketli bölüm | 1.5–6 sn | 1.5–5 sn (sıkışık) | 1.0–6.5 sn |
| Hareket tepe değeri | **16.8** | 48.9 | 53.6 |
| Replik (Whisper small) | "Mira?" | "Meera?" | **"Mira!"** |
| Mas'ın oyunculuğu | Dönüyor, ağzı açılıyor | Neredeyse kıpırtısız | **Ağız kocaman açık, kollar açık** |
| Kamera | Yumuşak dönüş | Savrulma | Dolanma ve savrulma |
| Sonuç | Referans | Replik zayıf, aksiyon sıkışık | Replik çözüldü, kamera fazla hareketli |

- Seedance'in sınır farkı kısmen 480p'nin 2K anahtar kareye göre yumuşak olmasından kaynaklanıyor. Yine de Kling açıkça daha sadık.
- **Harcama:** test 1 $1.256 · test 2 $0.30 (ara kare) + $1.256 · toplam **$2.81**.
- **Dosyalar:**
  - `out/films/the_night_the_whales_sang/kling_test/` ve `kling_test2/`, ikisinde de `qc/` alt klasörü var.
  - Masaüstü: "Kling 4.0 testi - B4 karsilastirma.mp4" ve "Kling 4.0 testi 2 - B4 karsilastirma.mp4".

---

## 11. Bütçe

2 dakikalık film, Kling 720p.

| Kalem | Tahmin |
|---|---|
| Anahtar kareler (~45 görsel, elenenler dahil) | ~$7 |
| Ara kareler (4–6 beat × 2 varyant) | ~$1–2 |
| Beat'ler (120 sn × $0.157) | $18.84 |
| Müzik (ElevenLabs) | ~$1.2 |
| **Ara toplam** | **~$28** |
| Yeniden üretim payı (~%15) | ~$3 |
| **Toplam, payla birlikte** | **~$31** |

Karşılaştırma:
- Balina filmi, Seedance 480p: ~$35.
- Aynı film Seedance 720p ile: ~$65.

---

## 12. Yayın ve klipler
- **YouTube uzun film:** 16:9 master.
  - `selfDeclaredMadeForKids=true`.
  - Yükleme dosyasının adı başlıkla aynı, gerçek bir cümle.
  - Etiketler ve dil `en`.
  - Osman'ın onayıyla yüklenir.
- **TikTok:** Tam film dikey (9:16 blurfill) ve günlük klipler.
- **Instagram:** ≤ 20 sn.
- **Günlük short:** Günde tek short, akşam 19:00 (America/New_York).
- **Zamanlama:** upload-post'ta `scheduled_date` + `timezone` alanlarıyla. Bu kural 2026-11-21'den beri geçerli, çünkü ECS yayıncısı eski kodla çalışıyor; ayrıntı `docs/SYSTEM.md` §6'da.
- Etkileşim manipülasyonu yapılmaz. "24 saat liste dışı, sonra herkese açık" yöntemi onaylı değil.

---

## 13. Riskler ve açık sorular
- **Ara karenin zamanlaması kontrol edilemiyor.** Hipotez: Kling, prompt zaman çizelgesine göre yerleştiriyor (§5.7).
- **`reference-to-video` denenmedi.** Karakter elementleri ve ses kimlikleriyle bölümler arası sabit sesler için en güçlü aday.
- **İçerik moderasyonu:** fal, Seedance döneminde (2026-08) bazı sprite'ları "gerçek insan benzerliği" diye reddetti. Kling'de görülmedi ama olabilir.
- **Değişken fps ve kadraj:** Birleştirici ölçerek çalışıyor. `finish` 1280×716'yı 1920×1080'e ölçekliyor; %0.56'lık en-boy oranı farkı gözle fark edilmiyor.
- **Ses:** Kling'in sesi yüksek ve yoğun olabilir; miksajda stem normalizasyonu şart.
- **Fiyatlar değişebilir.** Her filmden önce §2'deki fiyat sorgusuyla doğrula.

---

## 14. Değişiklik geçmişi
- **1.0 — 2026-11-25:** İlk sürüm. Kling 4.0'a geçiş (`keyframe_film.py` varsayılanı), iki B4 testi ve bu testlerden çıkan kurallar.
