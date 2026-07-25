"""Ses-ağız hizalama: TTS sesini, fal klibinin GERÇEK konuşma ritmine kaydırır.

v2 (2026-07-16, Osman: "her sahneyi tek tek kontrol et"): önceki sessizlik-eşiği
yöntemi (silencedetect) arka plan müziği olan klarda yanılabiliyordu. Bunun
yerine ÇAPRAZ KORELASYON kullanıyoruz: Seedance'in kendi ses izi (bizim TTS
metnimize lip-sync yapılmış) ile bizim TTS'imizin ses zarfı (RMS envelope)
karşılaştırılır; TTS zarfının klip içinde EN İYİ eşleştiği kayma bulunur.
Bu yöntem müzik/gürültüden çok daha az etkilenir çünkü sabit bir dB eşiğine
değil, konuşmanın ritim desenine dayanır.

Kullanım: rebuild akışı içinden çağrılır:
  from align_voice import find_delay, aligned_mux
"""
from __future__ import annotations
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import config


def _envelope(path: Path, sr: int = 8000, window_ms: float = 20.0) -> np.ndarray:
    """Ses dosyasını mono PCM'e çevirip pencere-bazlı RMS zarfı çıkarır."""
    with tempfile.NamedTemporaryFile(suffix=".raw") as f:
        subprocess.run(
            [config.FFMPEG, "-y", "-i", str(path), "-ac", "1", "-ar", str(sr),
             "-f", "s16le", f.name],
            check=True, capture_output=True)
        raw = np.fromfile(f.name, dtype=np.int16).astype(np.float64)
    win = max(1, int(sr * window_ms / 1000))
    n = len(raw) // win
    if n == 0:
        return np.zeros(1)
    raw = raw[: n * win].reshape(n, win)
    return np.sqrt(np.mean(raw ** 2, axis=1) + 1e-9)


def _normalize(x: np.ndarray) -> np.ndarray:
    x = x - x.mean()
    s = x.std()
    return x / s if s > 1e-6 else x


def find_delay(clip_video: Path, tts_audio: Path, max_delay: float = 3.5,
              window_ms: float = 20.0) -> tuple[float, float]:
    """TTS'in klip ses izinde en iyi eşleştiği kaymayı (sn) ve güven skorunu döndürür.

    Yüksek skor = TTS'in konuşma ritmi klipte net şekilde bulundu (güvenilir).
    Düşük/negatif skor = eşleşme belirsiz — çağıran taraf fallback kullanmalı.
    """
    clip_env = _envelope(clip_video, window_ms=window_ms)
    tts_env = _normalize(_envelope(tts_audio, window_ms=window_ms))
    step_s = window_ms / 1000.0
    max_shift = max(1, int(max_delay / step_s))

    best_score, best_shift = -1e18, 0
    for shift in range(0, min(max_shift, max(1, len(clip_env) - 4))):
        seg = clip_env[shift: shift + len(tts_env)]
        if len(seg) < len(tts_env) * 0.5:
            break
        seg_n = _normalize(seg)
        m = min(len(seg_n), len(tts_env))
        score = float(np.dot(seg_n[:m], tts_env[:m]) / m)
        if score > best_score:
            best_score, best_shift = score, shift
    return best_shift * step_s, best_score


def aligned_mux(clip: Path, tts: Path, out: Path, aspect: str = "16:9",
                max_delay: float = 3.5, fallback_delay: float = 0.8,
                confidence_floor: float = 0.15) -> tuple[float, bool]:
    """TTS'i klibin gerçek konuşma ritmine hizalayıp mux'lar (+loudnorm).

    Dönüş: (uygulanan gecikme sn, güvenilir_mi). Güven düşükse fallback_delay
    kullanılır — çağıran bunu loglayıp elle kontrol edebilir.
    """
    def dur(p: Path) -> float:
        r = subprocess.run(
            [config.FFMPEG.replace("ffmpeg", "ffprobe"), "-v", "error",
             "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True)
        return float(r.stdout.strip() or 0)

    clip_d, tts_d = dur(clip), dur(tts)
    delay, score = find_delay(clip, tts, max_delay=max_delay)
    reliable = score >= confidence_floor
    if not reliable:
        delay = fallback_delay
    delay = min(delay, max_delay, max(0.0, clip_d - tts_d - 0.05))
    delay_ms = int(delay * 1000)

    scale = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
             "pad=1080:1920:(ow-iw)/2:(oh-ih)/2" if aspect == "9:16" else
             "scale=1920:1080:force_original_aspect_ratio=decrease,"
             "pad=1920:1080:(ow-iw)/2:(oh-ih)/2")
    subprocess.run(
        [config.FFMPEG, "-y", "-i", str(clip), "-i", str(tts),
         "-map", "0:v", "-map", "1:a",
         "-vf", f"{scale},fps=30,setsar=1",
         "-af", f"adelay={delay_ms}|{delay_ms},apad,"
                f"loudnorm=I=-18:TP=-1.5:LRA=11",
         "-shortest",
         "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
         str(out)],
        check=True, capture_output=True)
    return delay, reliable
