"""Ses-ağız hizalama: TTS sesini, fal klibinin kendi konuşma başlangıcına kaydırır.

Sorun: Seedance klipte karakter konuşmaya ~1-2sn gecikmeli başlar (önce giriş
hareketi yapar) ama biz TTS'i 0:00'a koyuyorduk → ses ağızdan ÖNCE geliyordu.

Çözüm: fal klibinin KENDİ ses izi ağızla senkron (Seedance @Audio1'e lip-sync
yapıp sesi de o hizada üretir). O izdeki konuşma başlangıcını (silencedetect)
bulur, TTS'i aynı noktaya geciktirerek mux'larız → ses ağza oturur.

Kullanım: rebuild akışı içinden çağrılır:
  from align_voice import voice_onset, aligned_mux
"""
from __future__ import annotations
import re
import subprocess
from pathlib import Path

import config


def _ffmpeg() -> str:
    return config.FFMPEG


def voice_onset(media: Path, noise_db: int = -32, min_sil: float = 0.15) -> float:
    """Medyanın ses izinde ilk konuşma başlangıcını (sn) döndürür.

    silencedetect ile: dosya sessizlikle başlıyorsa ilk silence_end = konuşma
    başlangıcıdır. Hiç sessizlik yoksa 0.0 (ses hemen başlıyor).
    """
    r = subprocess.run(
        [_ffmpeg(), "-i", str(media), "-af",
         f"silencedetect=noise={noise_db}dB:d={min_sil}", "-f", "null", "-"],
        capture_output=True, text=True)
    out = r.stderr
    # Dosya başında sessizlik var mı? (silence_start ~0)
    starts = [float(m) for m in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(m) for m in re.findall(r"silence_end: ([\d.]+)", out)]
    if starts and starts[0] < 0.05 and ends:
        return ends[0]
    return 0.0


def aligned_mux(clip: Path, tts: Path, out: Path, aspect: str = "16:9",
                max_delay: float = 3.5) -> float:
    """TTS'i fal klibindeki konuşma onset'ine hizalayıp mux'lar (+loudnorm).

    Dönüş: uygulanan gecikme (sn). Klip sonunu taşırmamak için gecikme,
    (klip_süresi - tts_süresi) ile sınırlanır.
    """
    def dur(p: Path) -> float:
        r = subprocess.run(
            [_ffmpeg().replace("ffmpeg", "ffprobe"), "-v", "error",
             "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
            capture_output=True, text=True)
        return float(r.stdout.strip() or 0)

    clip_d, tts_d = dur(clip), dur(tts)
    onset_clip = voice_onset(clip)   # ağzın açıldığı an (fal sesinden)
    onset_tts = voice_onset(tts)     # TTS'in kendi baştaki boşluğu
    delay = max(0.0, onset_clip - onset_tts)
    delay = min(delay, max_delay, max(0.0, clip_d - tts_d - 0.05))
    delay_ms = int(delay * 1000)

    scale = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
             "pad=1080:1920:(ow-iw)/2:(oh-ih)/2" if aspect == "9:16" else
             "scale=1920:1080:force_original_aspect_ratio=decrease,"
             "pad=1920:1080:(ow-iw)/2:(oh-ih)/2")
    subprocess.run(
        [_ffmpeg(), "-y", "-i", str(clip), "-i", str(tts),
         "-map", "0:v", "-map", "1:a",
         "-vf", f"{scale},fps=30,setsar=1",
         "-af", f"adelay={delay_ms}|{delay_ms},apad,"
                f"loudnorm=I=-18:TP=-1.5:LRA=11",
         "-shortest",
         "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
         str(out)],
        check=True, capture_output=True)
    return delay
