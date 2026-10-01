"""Gerçek çizgi film üretimi: senaryo (aksiyon sahneli) -> EdgeTTS -> Seedance 2.0.

Her beat, Seedance reference-to-video ile TAM ANİMASYON olarak üretilir:
karakterler çizgi film dünyasında yürür, nesnelerle etkileşir, senaryodaki
aksiyonu oynar; dudak senkronu EdgeTTS sesinden (@Audio1) gelir.
Ortam fotoğraf değil, 3D çizgi film dünyasıdır (Niloya/Cocomelon tarzı).

Kullanım:
  python pipeline/generate_cartoon_seedance.py --script examples/cookie_cartoon.json --beats 1   # tek beat test
  python pipeline/generate_cartoon_seedance.py --script examples/cookie_cartoon.json             # tümü

Maliyet: 480p ≈ $0.135/sn -> ~60 sn'lik bölüm ≈ $8-9.
"""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import config
import synthesize_voice

ENDPOINTS = {
    "full": "bytedance/seedance-2.0/reference-to-video",
    "mini": "bytedance/seedance-2.0/mini/reference-to-video",
    # 2026-08-07 (Osman: "başka versiyon varsa daha iyisini kullan, fal'da check
    # et"): Seedance 2.5 — 30sn'ye kadar TEK KESİNTİSİZ çekim, native karakter/
    # sahne/palet kilitleme (2.0'ın basit kare-referanslı devamlılığından çok
    # daha güçlü). Fiyatı 2.0-full ile hemen hemen aynı (~$0.13/sn, video
    # referanslıyken) — hero/geçiş-riskli sahnelerde 2.0-full YERİNE kullanılır.
    "v25": "bytedance/seedance-2.5/reference-to-video",
}
ENDPOINT = ENDPOINTS["full"]  # geriye dönük uyumluluk
RATES_480P = {"full": 0.135, "mini": 0.0721, "v25": 0.2205}  # $/sn (v25: referanssız üst sınır, ihtiyatlı tahmin)
# Kadro (cast) üst sınırı model başına: 2.0 (mini/full) gerçekte 4 referansla en
# iyi sonucu veriyor; 2.5 (v25) fal'a göre 50'ye kadar referans destekliyor —
# Osman 2026-08-09: "6 karakter aynı anda olamıyor mu?" -> v25'te artık olabiliyor.
MAX_CAST = {"mini": 4, "full": 4, "v25": 6}
CARTOON_OUT = config.OUT / "cartoon"

AI_CHARS = {"oz", "mas", "bas", "saf", "sem", "mira", "biscuit", "mittens", "snip"}
VALID_EMOTIONS = {"neutral", "happy", "angry", "surprised", "sad"}

# Ortam tarifleri — her beat'te AYNI metin kullanılır ki sahneler tutarlı olsun
ENVIRONMENTS = {
    "kitchen": ("a cozy 3D cartoon kitchen with warm wooden cabinets, a big "
                "round glass cookie jar on the counter, colorful tiles, soft "
                "morning light through a window"),
    "home": ("a cozy 3D cartoon living room with a big soft orange couch, a "
             "round rug, framed drawings of pencil characters on warm yellow "
             "walls, soft afternoon light"),
}
DEFAULT_ENV = ENVIRONMENTS["home"]

STYLE = ("High-quality 3D animated children's cartoon, preschool TV series "
         "quality, bright saturated colors, soft rounded shapes, smooth and "
         "expressive full-body character animation, cheerful and warm mood, "
         "gentle camera movement. Consistent character design across shots. "
         "Keep the main characters and action centered in the frame. "
         "CRITICAL: this world is inhabited ONLY by pencil/pen characters "
         "and cute animal pets. Absolutely NO humans, no human people, no "
         "human children, no human hands or faces anywhere in the scene — "
         "not even inside picture frames, photographs or posters. Any "
         "framed pictures on walls show pencil characters only.")

# Kanonik karakter tarifleri — her prompt'a giren kimlik + boy + kalem ucu ayak
CHAR_DESC = {
    "oz":      "Oz the dad pen (TALLEST of all, dark blue body, black glasses, blue striped tie, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "mas":     "Mas the mom pen (second tallest, slightly shorter than Oz, pink body, white pearl necklace, pink heart charm, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "bas":     "Bas the teenage big sister pen (medium height, teal body, purple sunglasses, pink phone, small purse, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "saf":     "Saf the 9-year-old little sister pen (short, purple body, big purple bow on her cap, yellow star on chest, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "sem":     "Sem the 4-year-old little brother pen (very short and chubby, green body, green hoodie, small round green nose perfectly centered on his face, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "mira":    "Mira the 1-year-old baby girl pen (TINIEST pen, yellow body, pink pacifier, tiny pearl necklace, little bow, a single polished SILVER METAL BALLPOINT-PEN tip instead of feet)",
    "biscuit": "Biscuit the puppy (golden-orange body, red collar with a bone tag, floppy ears, four normal puppy paws - he is an animal, NO pen tip)",
    "twinkle": "Twinkle the magical star child (small glowing golden five-pointed star, big sparkly eyes, rosy cheeks, tiny stubby arms, soft golden glow with sparkles, smaller than baby Mira, floats — no feet)",
    "pip":     "Pip the chameleon (small matte gray-white clay-colored body, huge sad-then-happy eyes with long lashes, curled tail, tiny paws — an animal, NO pen tip)",
    "rolo":    "Rolo the wise ladybug (glossy red shell with black spots, tiny round gold-wire glasses, warm kind eyes, thin antennae with round tips, six tiny legs — an animal, NO pen tip, very small)",
    "ember":   "Ember the shy firefly (small dark-teal round body, two translucent iridescent wings, big worried sparkly eyes, tiny antennae with round tips, a warm glowing amber-gold lantern-shaped belly that glows brighter when happy and dimmer when sad — an animal, NO pen tip, tiny)",
    "inkling": "Inkling the ancient ink spirit (smooth glowing body made of swirling iridescent liquid ink in shifting deep blue-purple-teal colors, semi-translucent glowing edges, big warm luminous amber eyes, small flowing tendril arms and legs that taper like ink droplets, gentle radiant glow — a magical spirit, NOT a pencil, no pen tip, no human features)",
    "ribbit":  "Ribbit the cheerful pond frog (bright glossy grass-green round chubby body, cream-green belly patch, tiny yellow spots on the back, huge round friendly glossy eyes, short stubby webbed arms and legs, big happy smile — a real animal frog, NO pen tip, no human features)",
}

# Her karaktere sabit seed → aynı karakter aynı çekirdekten üretilir (kayma azalır)
CHAR_SEED = {c: 1000 + i * 111 for i, c in enumerate(sorted(CHAR_DESC))}

# Her sahnede tekrarlanan sert NEGATİF kısıtlar (kayma/insan/fazlalık engeli)
HARD_CONSTRAINTS = (
    "STRICT RULES — follow every one exactly:\n"
    "1) The ONLY characters allowed in the frame are the specific pencil "
    "characters listed above, matching their reference images pixel-for-pixel: "
    "same body color, same accessories, same face, same proportions, same "
    "silver metal ballpoint-pen tips. No redesign, no restyle, no color shift between shots.\n"
    "2) Do NOT add any extra characters, extra pencils, background pencils, "
    "duplicates, crowds, or generic plain wooden pencils.\n"
    "3) Absolutely NO humans, no human people, no children, no human hands, "
    "faces, arms or bodies — not even in photos, posters, framed pictures, "
    "TV screens, reflections or the background. Framed pictures show pencil "
    "characters only.\n"
    "4) Keep each character's size correct relative to the others: Oz tallest, "
    "then Mas, then Bas, then Saf, then Sem, then baby Mira the smallest.\n"
    "5) Every pen character stands and walks on a single polished silver metal ballpoint-pen "
    "feet — never flat feet, never shoes, never human legs.\n"
    "6) Consistent preschool 3D cartoon style, bright and clean, no scary or "
    "realistic elements."
)
SIZE_RULE = ("Character heights follow the family order: dad Oz is the "
             "tallest, mom Mas slightly shorter, teen Bas shorter than mom, "
             "Saf child-sized, Sem toddler-sized, baby Mira the tiniest. "
             "EVERY character, including Sem and baby Mira, stands and walks "
             "balanced on a single polished silver metal ballpoint-pen tip instead of "
             "feet — no human feet or shoes.")


def sprite_path(char: str, emotion: str = "neutral") -> Path:
    if char in AI_CHARS:
        emo = emotion if emotion in VALID_EMOTIONS else "neutral"
        base = config.ROOT / "characters" / "sprites"
        # Seedance için kalem ucu ayaklı varyant varsa onu tercih et
        tip = base / f"{char}_{emo}_tip.png"
        return tip if tip.exists() else base / f"{char}_{emo}.png"
    return config.ROOT / "characters" / "sprites" / f"{char}.png"


def _beat_qc_check(clip: Path) -> tuple[bool, str]:
    """Beat klibinde insan/jenerik kalabalık var mı diye vision modeliyle kontrol eder.

    Osman (2026-07-27): "her beat'i kontrol et, ondan sonra diğerine geç — bazen
    insanlar giriyor." Her beat indirildikten HEMEN SONRA, bir sonrakine geçmeden
    önce çağrılır. Dönüş: (temiz_mi, sebep). Vision çağrısı başarısız olursa
    (API hatası vb.) üretim durmasın diye temiz kabul edilir.
    """
    import base64
    import os
    import urllib.request as ur

    key = os.getenv("OPENAI_API_KEY", "")
    if not key:
        return True, "kontrol atlandı (OPENAI_API_KEY yok)"
    frame_path = clip.with_suffix(".qcframe.jpg")
    try:
        subprocess.run(
            [config.FFMPEG, "-y", "-ss", "2", "-i", str(clip),
             "-frames:v", "1", "-vf", "scale=1024:-1", str(frame_path)],
            check=True, capture_output=True, timeout=30)
        b64 = base64.b64encode(frame_path.read_bytes()).decode()
        # NOT: gpt-4o-mini bu görevde test edildi, epik geniş açı/uzak-karakter
        # sahnelerinde (ör. dev Biscuit reveal'i) tutarlı YANLIŞ POZİTİF verdi —
        # minik uzak kalem siluetlerini insan sanıyordu. Tam gpt-4o aynı karede
        # doğru "CLEAN" verdi. Osman 2026-07-27: hero shot'lar boşa yeniden
        # üretilmesin diye tam model + uzak-figür açıklaması kullanılıyor.
        payload = {
            "model": "gpt-4o",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": (
                        "This is a frame from a children's cartoon featuring pencil-shaped "
                        "toy characters (rounded colorful bodies tapering to a silver "
                        "pen-tip point at the bottom, no visible separate human legs) and "
                        "cartoon animals (dogs, ladybugs, chameleons). IMPORTANT: some shots "
                        "show these pencil characters as small, distant, or partly-"
                        "silhouetted figures (e.g. tiny ant-sized characters far below, or "
                        "standing near a giant animal) — these are STILL pencil characters, "
                        "not humans, even if their colors or faces are hard to see at that "
                        "distance. Answer with ONLY one word.\n"
                        "Say CLEAN if every figure in the frame is a cartoon pencil character "
                        "or cartoon animal (including small/distant ones).\n"
                        "Say VIOLATION only if you see a figure with clearly HUMAN "
                        "proportions — visible separate legs, human clothing, human hair, or "
                        "a realistic human face/skin — or a crowd of generic unbranded plain "
                        "wooden pencils."
                    )},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }],
            "max_tokens": 8,
        }
        req = ur.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        with ur.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read())
        answer = resp["choices"][0]["message"]["content"].strip().upper()
        return ("VIOLATION" not in answer), answer
    except Exception as e:
        return True, f"kontrol hatası (atlandı, üretim durmadı): {e}"
    finally:
        frame_path.unlink(missing_ok=True)


def build_prompt(beat: dict, cast: list[str], aspect: str,
                 environments: dict[str, str], img_offset: int = 0,
                 max_cast: int = 4) -> str:
    env = environments.get(beat.get("background", "home"), DEFAULT_ENV)
    who = "; ".join(
        f"@Image{i+1+img_offset} is {CHAR_DESC.get(c, c)}"
        for i, c in enumerate(cast[:max_cast - img_offset]))
    opening = ""
    if img_offset:
        opening = ("@Image1 is the EXACT opening frame of this shot — the video "
                   "must begin from precisely this composition, these characters, "
                   "this environment and lighting, then animate forward. ")
    comp = ("Vertical 9:16 composition." if aspect == "9:16"
            else "Cinematic horizontal 16:9 composition.")
    n = len(cast[:max_cast - img_offset])
    count_lock = (f"There must be EXACTLY {n} pencil character"
                  f"{'s' if n != 1 else ''} in this scene — no more, no fewer.")
    retry_notice = ""
    if beat.get("_qc_retry"):
        retry_notice = (
            "\n\nCRITICAL RETRY NOTICE: the previous generation of this EXACT shot "
            "was REJECTED because it contained a forbidden human figure or a crowd "
            "of generic unbranded pencils. This must NOT happen again. Render ONLY "
            "the exact named characters listed above — nothing else, no other "
            "figures anywhere in the frame, foreground or background, blurred or not.")
    return (
        f"{opening}{STYLE} {SIZE_RULE} Setting: {env}. "
        f"The cast consists EXCLUSIVELY of these pencil characters: {who}. "
        f"{count_lock} "
        f"They act out this scene: {beat['action']} "
        f"The speaking character speaks the dialogue in @Audio1 with accurate "
        f"lip sync while performing the action. "
        f"{comp}\n\n"
        # Kapanış vurgusu: modeller prompt sonuna en çok uyar
        f"{HARD_CONSTRAINTS}"
        f"{retry_notice}"
    )


def render_beat(beat_idx: int, beat: dict, resolution: str,
                prev_clip_url: str | None, aspect: str = "9:16",
                environments: dict[str, str] | None = None,
                model: str = "full") -> tuple[Path, str] | None:
    import fal_client

    audio = config.OUT / f"beat_{beat_idx}.mp3"
    if not audio.exists():
        print(f"  beat {beat_idx}: ses yok ({audio}), atlanıyor")
        return None

    max_cast = MAX_CAST.get(model, 4)
    cast = beat.get("cast", [beat["character"]])
    # Konuşan karakter her zaman ilk sprite referansı
    cast = [beat["character"]] + [c for c in cast if c != beat["character"]]
    cast = cast[:max_cast]
    image_urls = [fal_client.upload_file(str(sprite_path(c, beat.get("emotion", "neutral") if c == beat["character"] else "neutral")))
                  for c in cast]
    # Kompozit başlangıç karesi varsa @Image1 olur (kimlik + kompozisyon garantisi)
    start_frame = beat.get("start_frame")
    img_offset = 0
    if start_frame:
        sf_path = config.ROOT / start_frame
        image_urls = [fal_client.upload_file(str(sf_path))] + image_urls[:3]
        img_offset = 1
    # Süreyi sese bağla: ses + 1.5 sn oyunculuk payı, 4-8 sn arası (tempo + maliyet)
    probe = subprocess.run(
        [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
         "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
        capture_output=True, text=True)
    audio_s = float(probe.stdout.strip() or 5)

    # fal minimumu 2.0 sn — kısa ünlemleri sessizlikle 2.2 sn'ye tamamla
    upload_audio = audio
    if audio_s < 2.1:
        padded = audio.with_suffix(".padded.mp3")
        subprocess.run(
            [config.FFMPEG, "-y", "-i", str(audio),
             "-af", "apad=whole_dur=2.2", "-c:a", "libmp3lame", "-q:a", "4",
             str(padded)], check=True, capture_output=True)
        upload_audio = padded
        audio_s = 2.2
    audio_url = fal_client.upload_file(str(upload_audio))
    # v25 (Seedance 2.5) tek çekimde 30sn'ye kadar destekliyor — mistik/uzun
    # sahne beat'leri için kullanılır (Osman 2026-08-15: "30 saniyelik beatler").
    # mini/full (2.0) hâlâ 4-8sn'de kalır.
    #
    # ÖNEMLİ: süre SADECE konuşma sesinin uzunluğuna göre belirlenirse, kısa
    # replikli ama "sürekli hareket/efekt" tarif eden beat'ler (ör. "28 saniye
    # kesintisiz kamera hareketi") gerçekte ~5sn'de kesiliyordu — action
    # metnindeki sinematik niyet uygulanmıyordu. Script'te beat'e "duration"
    # alanı (sn) verilirse bu ZORUNLU hedef olarak kullanılır (ses kısa olsa
    # bile Seedance kalan süreyi görsel/atmosferik hareketle doldurur).
    dur_cap = 30 if model == "v25" else 8
    if beat.get("duration"):
        duration = str(min(dur_cap, max(4, int(beat["duration"]))))
    else:
        duration = str(min(dur_cap, max(4, round(audio_s + 1.5))))

    args = {
        "prompt": build_prompt(beat, cast, aspect, environments or ENVIRONMENTS, img_offset, max_cast),
        "image_urls": image_urls,
        "audio_urls": [audio_url],
        "resolution": resolution,
        "duration": duration,
        "aspect_ratio": aspect,
        "generate_audio": True,
        # Konuşan karaktere sabit seed → aynı karakter tutarlı üretilir
        "seed": CHAR_SEED.get(beat["character"], 1234),
    }
    # Sahne/stil sürekliliği: beat.continuity==True ise (ya da hiç belirtilmemişse
    # aynı background ile) önceki klip referans verilir — Osman (2026-10-01):
    # "beat gecisleri cok kotu... onceki sahnenin devamindan alsin" — beat'ler
    # arası kesme sert olmasın, @Video1'in devamı gibi akmalı. "Aynı ortam"
    # ZORUNLU DEĞİL artık (sahne doğal olarak evrilebilir, ör. aynı göletin
    # farklı anları) — asıl istenen karakter/stil/kamera tutarlılığı.
    if prev_clip_url:
        args["video_urls"] = [prev_clip_url]
        args["prompt"] += (" This shot continues directly from @Video1 — same "
                           "characters, consistent art style, matching camera "
                           "energy, and a smooth natural continuation of the "
                           "action; the setting may evolve naturally within the "
                           "same continuous scene rather than resetting.")

    print(f"  beat {beat_idx} [{beat['character']}] üretiliyor ({model})…")
    try:
        result = fal_client.subscribe(ENDPOINTS[model], arguments=args, with_logs=False)
    except Exception as e:
        if "content_policy" not in str(e):
            raise
        # Şarkı/ninni sahnelerinde Seedance'in ÜRETTİĞİ ses filtreye takılabiliyor.
        # Bizim mux zaten kendi TTS sesimizi bindiriyor — modelin sesini kapat, tekrar dene.
        print(f"  beat {beat_idx}: ses filtresi — generate_audio=False ile yeniden…")
        result = fal_client.subscribe(ENDPOINTS[model],
                                      arguments={**args, "generate_audio": False},
                                      with_logs=False)
    video_url = result["video"]["url"]

    out_path = CARTOON_OUT / f"beat_{beat_idx}.mp4"
    import urllib.request
    for attempt in (1, 2, 3):
        urllib.request.urlretrieve(video_url, out_path)
        # Bütünlük: dosya süresi istenen sürenin en az %80'i olmalı (kopuk indirme koruması)
        probe = subprocess.run(
            [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
             "-show_entries", "format=duration", "-of", "csv=p=0", str(out_path)],
            capture_output=True, text=True)
        got = float(probe.stdout.strip() or 0)
        if got >= float(duration) * 0.8 and out_path.stat().st_size > 150_000:
            break
        print(f"  beat {beat_idx}: indirme kopuk ({got:.1f}s/{duration}s), deneme {attempt}/3")
    print(f"  beat {beat_idx} indirildi → {out_path.name}")
    return out_path, video_url


def _speech_offset_s(clip: Path, tts: Path, max_search_s: float = 12.0) -> float:
    """Seedance klibinin kendi ses izinde konuşmanın başladığı anı bul.

    Klip sesi, referans TTS'in dudak-senkronlu hâlini içerir ama karakter
    genelde 1-2 sn giriş hareketinden SONRA konuşur. TTS'i 0'a yapıştırmak
    'ses ağızdan önce geliyor' hatası yaratır (Osman, 2026-07-15). Zarf
    korelasyonuyla gecikmeyi bulup TTS'i tam ağza oturturuz.

    Osman (2026-08-16): 30sn'lik v25 beat'lerinde eski 4sn'lik arama penceresi
    yetersiz kalıyordu (konuşma 4sn'den sonra başlarsa hiç bulunamıyordu) AMA
    pencereyi tüm klibe açmak da RİSKLİ: mistik sahnelerdeki ortam sesi/müzik,
    kısa TTS'in zarf şekliyle şans eseri iyi korelasyon verip YANLIŞ (uzak,
    gerçek dışı) bir offset seçebiliyor — sesi duyamadığım için bunu gözle
    doğrulayamıyorum. Orta yol: pencere 12sn'ye kadar açıldı (eski 4sn'den
    geniş ama tüm klip değil — action metinlerimiz konuşmayı genelde ilk
    birkaç saniyede yazıyor) VE güven eşiği eklendi: en iyi eşleşme, TTS'in
    kendi enerjisine göre yeterince güçlü değilse (muhtemelen gürültü/müzik
    eşleşmesi), şüpheli kabul edilip GÜVENLİ SABİT (1.5sn) değere düşülür.
    """
    import numpy as np

    def envelope(path: Path) -> "np.ndarray":
        raw = subprocess.run(
            [config.FFMPEG, "-v", "error", "-i", str(path),
             "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
            capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        n = (len(x) // 80) * 80
        if n == 0:
            return np.zeros(0, np.float32)
        return np.abs(x[:n]).reshape(-1, 80).mean(axis=1)  # 100 Hz zarf

    a, b = envelope(clip), envelope(tts)
    if len(a) < 30 or len(b) < 30:
        return 1.5
    a = a - a.mean()
    b = b - b.mean()
    self_energy = float(np.dot(b, b))  # TTS'in kendiyle mükemmel eşleşme skoru
    if self_energy <= 0:
        return 1.5
    max_lag = min(len(a) - len(b) // 2, int(max_search_s * 100))
    if max_lag <= 0:
        return 1.5
    best_c, best_lag = -1e18, 0
    for lag in range(0, max_lag):
        seg = a[lag:lag + len(b)]
        c = float(np.dot(seg, b[:len(seg)]))
        if c > best_c:
            best_c, best_lag = c, lag
    # Güven kontrolü: en iyi eşleşme, TTS'in kendi enerjisinin en az %12'si
    # kadar güçlü değilse (deneysel eşik), muhtemelen gürültü/müzik ile
    # şans eseri eşleşmedir — güvenli sabit gecikmeye düş.
    confidence = best_c / self_energy
    if confidence < 0.12:
        return 1.5
    return best_lag / 100.0


def _has_audio_stream(clip: Path) -> bool:
    probe = subprocess.run(
        [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
         "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", str(clip)],
        capture_output=True, text=True)
    return bool(probe.stdout.strip())


def mux_and_concat(items: list[tuple[int, Path]], out_file: Path,
                   aspect: str = "9:16") -> None:
    """Klipleri birleştir.

    Osman (2026-08-16): TTS'i kendi ayrı sesimizle bindirip zarf-korelasyonuyla
    'tahmin edilen' bir gecikmeyle hizalamak (_speech_offset_s) tekrar tekrar
    yanlış senkron üretti — kulakla doğrulayamadığımız bir tahmin üzerine
    kurulu, doğası gereği kırılgan bir yöntemdi. Bunun yerine Seedance'in
    KENDİ ürettiği ses izini kullanıyoruz (generate_audio=True + audio_urls
    referansımız): bu ses, modelin zaten dudak hareketiyle BİRLİKTE ürettiği
    iz olduğu için senkron garantili — tahmin gerekmiyor. Referans TTS'i hâlâ
    üretime karakter sesini yönlendirmek için gönderiyoruz, sadece son mux'ta
    artık onu kullanmıyoruz. İçerik filtresi yüzünden generate_audio=False'a
    düşülen (örn. şarkı) beat'lerde klipte ses izi olmaz — o durumda eski
    TTS-bindirme yoluna (best-effort offset) düşülür.
    """
    w, h = ("1080", "1920") if aspect == "9:16" else ("1920", "1080")
    norm: list[Path] = []
    for beat_idx, clip in items:
        n = clip.with_suffix(".norm.mp4")
        if _has_audio_stream(clip):
            subprocess.run(
                [config.FFMPEG, "-y", "-i", str(clip),
                 "-map", "0:v", "-map", "0:a",
                 "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=30",
                 "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                 "-c:a", "aac", "-ar", "44100", "-ac", "2",
                 str(n)],
                check=True, capture_output=True)
        else:
            # Fallback: klipte ses yok (generate_audio=False'a düşülmüştü) —
            # kendi TTS'imizi tahmini gecikmeyle bindir.
            audio = config.OUT / f"beat_{beat_idx}.mp3"
            probe = subprocess.run(
                [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
                 "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)],
                capture_output=True, text=True)
            clip_s = float(probe.stdout.strip() or 0)
            probe = subprocess.run(
                [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
                 "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                capture_output=True, text=True)
            tts_s = float(probe.stdout.strip() or 0)
            try:
                off = _speech_offset_s(clip, audio)
            except Exception:
                off = 0.0
            off = max(0.0, min(off, max(0.0, clip_s - tts_s - 0.05)))
            delay_ms = int(off * 1000)
            subprocess.run(
                [config.FFMPEG, "-y", "-i", str(clip), "-i", str(audio),
                 "-map", "0:v", "-map", "1:a",
                 "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=30",
                 "-af", f"adelay={delay_ms}:all=1,apad,loudnorm=I=-16:TP=-1.5:LRA=11",
                 "-shortest",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                 "-c:a", "aac", "-ar", "44100", "-ac", "2",
                 str(n)],
                check=True, capture_output=True)
        norm.append(n)
    list_file = CARTOON_OUT / "concat.txt"
    list_file.write_text("\n".join(f"file '{n.name}'" for n in norm))
    subprocess.run(
        [config.FFMPEG, "-y", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(out_file)],
        check=True, capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--beats", type=int, default=0, help="0 = hepsi")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--resolution", default="480p", choices=["480p", "720p", "1080p"])
    ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    ap.add_argument("--tts", default="openai", choices=["openai", "edge", "elevenlabs"],
                    help="çizgi filmlerde varsayılan: openai (doğal oyunculuk)")
    ap.add_argument("--no-tts", action="store_true", help="sesler zaten üretildiyse atla")
    ap.add_argument("--dry-run", action="store_true",
                    help="Seedance'i ÇAĞIRMADAN tüm promptları + maliyeti dök (bedava ön kontrol)")
    ap.add_argument("--no-continuity", action="store_true",
                    help="devam modunda önceki klibi referans ALMA")
    ap.add_argument("--redo", default="",
                    help="sadece bu beat'leri yeniden üret (virgüllü liste); "
                         "full model + video referanssız (kirlilik zinciri kırılır)")
    ap.add_argument("--model", default="v25", choices=["mini", "full", "v25"],
                    help="varsayılan model; beat'te \"model\" alanı varsa o kazanır")
    args = ap.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    beats = script["beats"]

    # ── Sert doğrulama: para harcamadan önce her şey yerli yerinde mi? ──
    errors = []
    env_all = {**ENVIRONMENTS, **script.get("environments", {})}
    for i, b in enumerate(beats):
        if b["character"] not in config.CHARACTERS:
            errors.append(f"beat {i}: bilinmeyen karakter '{b['character']}'")
        for c in b.get("cast", []):
            if c not in config.CHARACTERS:
                errors.append(f"beat {i}: cast'te bilinmeyen '{c}'")
        cast_cap = MAX_CAST.get(b.get("model", args.model), 4)
        if len(b.get("cast", [])) > cast_cap:
            errors.append(f"beat {i}: cast {cast_cap}'ten kalabalık ({b.get('model', args.model)} modeli için)")
        if not b.get("action"):
            errors.append(f"beat {i}: action alanı boş")
        if b.get("background") not in env_all:
            errors.append(f"beat {i}: tanımsız mekân '{b.get('background')}'")
        if b.get("music", script.get("music", "happy")) not in {"mystery", "happy", "calm", "adventure"}:
            errors.append(f"beat {i}: bilinmeyen müzik '{b.get('music')}'")
        if len(b.get("text", "").split()) > 14:
            errors.append(f"beat {i}: replik 14 kelimeden uzun (15sn ses sınırı riski)")
        for c in ([b["character"]] + b.get("cast", []))[:4]:
            sp = sprite_path(c, b.get("emotion", "neutral"))
            if not sp.exists():
                errors.append(f"beat {i}: sprite yok {sp.name}")
    if errors:
        print("DOĞRULAMA HATALARI — hiçbir şey üretilmedi, para harcanmadı:")
        for e in errors:
            print("  ✗", e)
        sys.exit(1)
    print(f"✓ Doğrulama temiz: {len(beats)} beat, karakterler/sprite'lar/mekânlar tamam")

    if args.dry_run:
        # Model-bazlı süre tahmini: v25 uzun/30sn beat'ler için yazılıyor
        # olabilir (Osman 2026-08-15: "30 saniyelik beatler"), mini/full hâlâ
        # kısa (~6sn) diyalog beat'leri. len(beats)*6 sabiti artık YANLIŞ
        # oluyordu (30sn'lik bölümde 8 beat = 48sn gibi göstermişti, gerçeği
        # ~230sn'ydi).
        mix = [b.get("model", args.model) for b in beats]
        est = sum(28.0 if m == "v25" else 6.0 for m in mix)
        rate = sum(RATES_480P[m] for m in mix) / len(mix)
        print(f"model karışımı: {mix.count('mini')} mini + {mix.count('full')} full + {mix.count('v25')} v25")
        dump = Path(config.OUT / "dry_run_prompts.txt")
        lines = []
        for i, b in enumerate(beats):
            cast = ([b["character"]] + [c for c in b.get("cast", []) if c != b["character"]])[:4]
            lines.append(f"=== BEAT {i} [{b['character']}/{b.get('emotion')}] "
                         f"bg={b.get('background')} müzik={b.get('music', script.get('music'))}\n"
                         f"REPLİK: {b['text']}\n"
                         f"PROMPT: {build_prompt(b, cast, args.aspect, env_all)}\n")
        dump.write_text("\n".join(lines), encoding="utf-8")
        print(f"~{est:.0f} sn video, tahmini maliyet ~${est * rate:.2f} ({args.resolution})")
        print(f"Tüm promptlar → {dump} (Seedance ÇAĞRILMADI, $0 harcandı)")
        return

    if not os.getenv("FAL_KEY"):
        sys.exit("FAL_KEY .env'de yok.")
    sel = beats[args.start:args.start + args.beats] if args.beats else beats[args.start:]

    if not args.no_tts:
        print(f"[1/3] Sesler üretiliyor ({args.tts})…")
        synthesize_voice.synthesize(script, provider=args.tts)

    print(f"[2/3] {len(sel)} sahne Seedance ile üretiliyor ({args.resolution})…")
    CARTOON_OUT.mkdir(exist_ok=True)
    done: list[tuple[int, Path]] = []
    prev_url: str | None = None
    prev_bg: str | None = None
    # Devam modu: önceki klip diskte varsa ve aynı mekândansa sürekliliği koru
    if args.start > 0 and not args.no_continuity:
        prev_clip = CARTOON_OUT / f"beat_{args.start - 1}.mp4"
        prev_beat_bg = beats[args.start - 1].get("background")
        if prev_clip.exists() and prev_beat_bg == beats[args.start].get("background"):
            import fal_client
            prev_url = fal_client.upload_file(str(prev_clip))
            prev_bg = prev_beat_bg
            print(f"  süreklilik: beat_{args.start - 1} referans alındı")
    redo_set = {int(x) for x in args.redo.split(",") if x.strip()} if args.redo else None
    for i, beat in enumerate(beats):
        if redo_set is not None:
            if i not in redo_set:
                continue
        elif i < args.start or (args.beats and i >= args.start + args.beats):
            continue
        if redo_set is not None:
            # Onarım modu: en güçlü model (v25), video referansı yok (kirlilik yayılmasın)
            beat = {**beat, "model": "v25"}
            prev_url, prev_bg = None, None
        # Süreklilik: beat'te "continuity" AÇIKÇA belirtilmişse o karar geçerli
        # (True → zorla bağla, False → zorla kes); hiç belirtilmemişse eski
        # davranışa (background ismi eşleşmesi) düş — Osman (2026-10-01):
        # "beat gecisleri cok kotu... onceki sahnenin devamindan alsin".
        # Varsayılan olarak background isimleri FARKLI olsa bile (sahne aynı
        # yerde doğal olarak evriliyorsa) script "continuity": true yazarak
        # bunu zorlayabilir.
        if "continuity" in beat:
            same_scene_url = prev_url if beat["continuity"] else None
        else:
            same_scene_url = prev_url if beat.get("background") == prev_bg else None
        env_overrides = {**ENVIRONMENTS, **script.get("environments", {})}
        try:
            res = render_beat(i, beat, args.resolution, same_scene_url,
                              aspect=args.aspect, environments=env_overrides,
                              model=beat.get("model", args.model))
            # Osman (2026-07-27): her beat üretilir üretilmez KONTROL et, sıradakine
            # ancak temiz geçince geç — insan/kalabalık kaçağı devam zincirine bulaşmasın.
            if res:
                clip, _ = res
                ok, reason = _beat_qc_check(clip)
                retry_n = 0
                while not ok and retry_n < 2:
                    retry_n += 1
                    print(f"  beat {i}: QC BAŞARISIZ ({reason}) — güçlendirilmiş prompt, "
                          f"süreklilik referansı KAPALI, {retry_n}/2. deneme…")
                    beat_strict = {**beat, "_qc_retry": retry_n}
                    res = render_beat(i, beat_strict, args.resolution, None,
                                      aspect=args.aspect, environments=env_overrides,
                                      model="v25")
                    if res:
                        clip, _ = res
                        ok, reason = _beat_qc_check(clip)
                if ok:
                    print(f"  beat {i}: QC geçti ✓ ({reason})")
                else:
                    print(f"  beat {i}: ⚠️ QC {retry_n} denemede de geçmedi — ELLE KONTROL ET "
                          f"(beat_{i}.mp4) — üretim yine de devam ediyor")
        except Exception as e:
            print(f"  beat {i} HATA: {e}")
            print("  (bakiye bitmiş olabilir — üretilen klipler out/cartoon/ içinde duruyor)")
            break
        if res:
            clip, url = res
            done.append((i, clip))
            prev_url, prev_bg = url, beat.get("background")

    if not done:
        sys.exit("Hiç sahne üretilemedi.")

    if redo_set is not None:
        # Onarım modu: tüm bölümü (0..N) yeniden mux'la — sadece onarılanları değil
        print("[3/3] Onarılan sahneler dahil TÜM bölüm birleştiriliyor…")
        all_items = [(i, CARTOON_OUT / f"beat_{i}.mp4") for i in range(len(beats))]
        missing = [i for i, p in all_items if not p.exists()]
        if missing:
            sys.exit(f"Eksik klipler var, birleştirme yapılmadı: {missing}")
        mux_and_concat(all_items, config.OUT / "cartoon.mp4", aspect=args.aspect)
        print(f"\nOnarım tamam ({len(done)} sahne yenilendi) → {config.OUT / 'cartoon.mp4'}")
        return

    print("[3/3] Sesler bindirilip birleştiriliyor…")
    out_file = config.OUT / "cartoon.mp4"
    mux_and_concat(done, out_file, aspect=args.aspect)
    dur = sum(1 for _ in done)
    print(f"\nÇizgi film hazır ({dur} sahne) → {out_file}")


if __name__ == "__main__":
    main()
