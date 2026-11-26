"""Sound design + orchestral score + final mix for keyframe films
(companion to keyframe_film.py).

Why designed sounds: the story's key sounds must be EXACT, not whatever the
video model improvises — e.g. in "The Night the Whales Sang" the whales sing a
3-note QUESTION (mi-sol-la) and baby Mira answers with the 2 notes that resolve
the melody home (re-do). Those notes are synthesized here at exact pitches (in
the key detected from the score, so they never clash with it) and placed at
exact timestamps listed in the film JSON "cues". Seedance's native audio is
kept for foley/dialogue; the ElevenLabs score is generated with per-section
durations that match the beats.

Usage:
  python pipeline/film_audio.py score FILM.json     # ElevenLabs composition plan → score.mp3
  python pipeline/film_audio.py key   FILM.json     # detect score key → tonic used for cues
  python pipeline/film_audio.py mix   FILM.json     # native + designed cues + score → film_mix.wav
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

SR = 48000
SEMI = {"do": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "ti": 11}
PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
RNG = np.random.default_rng(7)


def base(film: dict) -> Path:
    return config.OUT / "films" / film["slug"]


# ── helpers ───────────────────────────────────────────────────────────────
def _bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def _lp(x, hi, order=2):
    return sosfilt(butter(order, hi, btype="low", fs=SR, output="sos"), x)


def _hp(x, lo, order=2):
    return sosfilt(butter(order, lo, btype="high", fs=SR, output="sos"), x)


def _reverb_ir(rt60: float, predelay: float = 0.03, damp_hz: float = 6000) -> np.ndarray:
    n = int((rt60 * 1.2 + predelay) * SR)
    t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    pd = int(predelay * SR)
    for ch in range(2):
        noise = RNG.standard_normal(n - pd)
        noise = _lp(noise, damp_hz)
        ir[pd:, ch] = noise * np.exp(-6.9 * t[: n - pd] / rt60)
    ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True))
    return ir


IRS: dict = {}


def reverb(mono: np.ndarray, rt60: float, wet: float, predelay=0.03, damp=6000) -> np.ndarray:
    key = (rt60, predelay, damp)
    if key not in IRS:
        IRS[key] = _reverb_ir(rt60, predelay, damp)
    ir = IRS[key]
    out = np.zeros((len(mono) + len(ir) - 1, 2))
    for ch in range(2):
        out[:, ch] = fftconvolve(mono, ir[:, ch]) * wet
    out[: len(mono), 0] += mono * (1 - wet * 0.5)
    out[: len(mono), 1] += mono * (1 - wet * 0.5)
    return out


def note_hz(tonic_pc: int, degree: str, octave: int) -> float:
    midi = 12 * (octave + 1) + tonic_pc + SEMI[degree]
    return 440.0 * 2 ** ((midi - 69) / 12)


# ── instruments ───────────────────────────────────────────────────────────
def whale(f: float, dur: float, scoop=2.0, vib_cents=18, fall=0.0) -> np.ndarray:
    """Deep, warm whale 'song' note: scoop up into pitch, vibrato, 'oo/oh'
    formants, breath, sub-octave body. fall = semitones to glide down at the end."""
    n = int((dur + 0.7) * SR)
    t = np.arange(n) / SR
    semis = -scoop * np.exp(-t / 0.07)
    semis += vib_cents / 100 * np.sin(2 * np.pi * 4.6 * t) * np.clip((t - 0.3) / 0.4, 0, 1)
    if fall:
        semis -= fall * np.clip((t - dur * 0.6) / (dur * 0.5), 0, 1) ** 2
    inst = f * 2 ** (semis / 12)
    ph = 2 * np.pi * np.cumsum(inst) / SR
    sig = np.zeros(n)
    for h in range(1, 16):
        fh = f * h
        if fh > 7000:
            break
        w = (1 / h ** 1.15) * (1 + 2.6 * np.exp(-((fh - 400) / 190) ** 2)
                               + 1.6 * np.exp(-((fh - 800) / 280) ** 2)
                               + 0.35 * np.exp(-((fh - 2500) / 600) ** 2))
        sig += w * np.sin(h * ph)
    sig += 0.35 * np.sin(0.5 * ph)  # sub-octave body
    env = np.clip(t / 0.25, 0, 1) ** 1.6 * np.where(t < dur, 1.0, np.exp(-(t - dur) / 0.22))
    env *= 0.85 + 0.15 * np.sin(np.pi * np.clip(t / dur, 0, 1))
    breath = _bp(RNG.standard_normal(n), 250, 1600) * 0.05
    out = (sig + breath) * env
    return out / (np.abs(out).max() + 1e-9)


def glock(f: float, dur: float = 2.2) -> np.ndarray:
    """Toy glockenspiel/xylophone bar: free-free bar partials + mallet click."""
    t = np.arange(int(dur * SR)) / SR
    parts = [(1.0, 1.0, 1.3), (2.756, 0.32, 0.42), (5.404, 0.13, 0.2), (8.933, 0.05, 0.09)]
    sig = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in parts)
    k = int(0.004 * SR)
    sig[:k] += _hp(RNG.standard_normal(k), 2000) * np.hanning(k) * 0.25
    att = np.clip(t / 0.002, 0, 1)
    out = sig * att
    return out / (np.abs(out).max() + 1e-9)


def chime(f: float) -> np.ndarray:
    """Magic touch: bell + shimmering cluster + soft sub boom."""
    dur = 5.0
    t = np.arange(int(dur * SR)) / SR
    bell_r = [(0.5, 0.35, 2.5), (1.0, 1.0, 3.5), (1.183, 0.45, 2.2), (1.506, 0.35, 1.8),
              (2.0, 0.3, 1.4), (2.514, 0.2, 1.0), (3.011, 0.12, 0.7)]
    bell = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in bell_r)
    shimmer = np.zeros_like(t)
    for k in range(14):
        fk = f * 2 * (1 + RNG.uniform(-0.5, 0.9))
        shimmer += np.sin(2 * np.pi * fk * t + RNG.uniform(0, 6)) * np.exp(-t / RNG.uniform(1, 3)) \
            * np.clip((t - k * 0.04) / 0.3, 0, 1) * 0.08
    boom = np.sin(2 * np.pi * 48 * t) * np.exp(-t / 1.2) * np.clip(t / 0.03, 0, 1) * 0.9
    out = bell + shimmer + boom
    return out / (np.abs(out).max() + 1e-9)


def squeak(f: float) -> np.ndarray:
    dur = 0.26
    t = np.arange(int(dur * SR)) / SR
    contour = 0.86 + 0.3 * np.sin(np.pi * t / dur) - 0.08 * (t / dur)
    ph = 2 * np.pi * np.cumsum(f * contour) / SR
    sig = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)
    sig *= 1 + 0.35 * np.sin(2 * np.pi * 38 * t)
    env = np.sin(np.pi * t / dur) ** 0.6
    out = sig * env
    return out / (np.abs(out).max() + 1e-9)


def ringtone() -> np.ndarray:
    """Cheesy pop phone ringtone (marimba-ish, deliberately in a clashing key,
    band-limited like a tiny phone speaker) — for the 'wrong answer' gag."""
    seq = [76, 79, 83, 88, 83, 79, 81, 84, 88, 93, 88, 84]  # E5 G5 B5 E6 … off-key vs D major
    step = 0.11
    n = int((len(seq) * step + 0.5) * SR)
    out = np.zeros(n)
    for k, m in enumerate(seq):
        f = 440 * 2 ** ((m - 69) / 12) * 1.03  # slightly sharp = cheap speaker
        t = np.arange(int(0.25 * SR)) / SR
        tone = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 4 * f * t)) * np.exp(-t / 0.06)
        i = int(k * step * SR)
        out[i:i + len(tone)] += tone
    out = _bp(out, 600, 4500, 3)
    return out / (np.abs(out).max() + 1e-9)


def rumble(dur: float = 1.4) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    sub = np.sin(2 * np.pi * 38 * t + 2 * np.sin(2 * np.pi * 3 * t)) * 0.8
    noise = _lp(RNG.standard_normal(len(t)), 160, 4) * 3
    env = np.clip(t / 0.15, 0, 1) * np.exp(-np.clip(t - 0.4, 0, None) / 0.35)
    out = (sub + noise) * env
    return out / (np.abs(out).max() + 1e-9)


def render_cue(cue: dict, tonic_pc: int) -> np.ndarray:
    """Returns stereo array for one cue."""
    kind = cue["type"]
    gain = 10 ** (cue.get("db", 0) / 20)
    if kind in ("whale", "whale_far", "whale_muffled"):
        f = note_hz(tonic_pc, cue["note"], cue.get("octave", 3))
        mono = whale(f, cue.get("dur", 0.9), fall=cue.get("fall", 0.0))
        if kind == "whale_muffled":
            mono = _lp(mono, 700, 4)
        if kind == "whale_far":
            mono = _lp(mono, 1400, 2)
        st = reverb(mono, rt60=3.8 if kind != "whale_muffled" else 1.6,
                    wet=0.55 if kind == "whale" else 0.8, predelay=0.05, damp=4500)
    elif kind == "whale_choir":
        f = note_hz(tonic_pc, cue["note"], cue.get("octave", 3))
        d = cue.get("dur", 0.9)
        mono = whale(f, d) + 0.45 * whale(f * 2, d, scoop=1.5) + 0.35 * whale(f / 2, d, scoop=1.0)
        mono /= np.abs(mono).max() + 1e-9
        st = reverb(mono, rt60=4.2, wet=0.6, predelay=0.06, damp=5000)
    elif kind == "glock":
        f = note_hz(tonic_pc, cue["note"], cue.get("octave", 6))
        st = reverb(glock(f), rt60=cue.get("rt60", 1.6), wet=cue.get("wet", 0.3))
    elif kind == "chime":
        st = reverb(chime(note_hz(tonic_pc, "do", cue.get("octave", 6))), rt60=3.0, wet=0.45)
    elif kind == "squeak":
        st = reverb(squeak(note_hz(tonic_pc, cue["note"], cue.get("octave", 6))), rt60=0.8, wet=0.15)
    elif kind == "ringtone":
        st = reverb(ringtone(), rt60=0.6, wet=0.12)
    elif kind == "rumble":
        st = reverb(rumble(cue.get("dur", 1.4)), rt60=1.2, wet=0.3, damp=800)
    else:
        raise ValueError(kind)
    pan = cue.get("pan", 0.0)  # -1 left … +1 right
    st[:, 0] *= np.sqrt((1 - pan) / 2) * np.sqrt(2)
    st[:, 1] *= np.sqrt((1 + pan) / 2) * np.sqrt(2)
    return st * gain


# ── score ─────────────────────────────────────────────────────────────────
def cmd_score(film: dict, args) -> None:
    import fal_client
    import requests
    plan = film["score"]
    sections = [{"section_name": s["section_name"], "positive_local_styles": s["positive_local_styles"],
                 "negative_local_styles": s["negative_local_styles"], "duration_ms": s["duration_ms"],
                 "lines": []} for s in plan["sections"]]
    total = sum(s["duration_ms"] for s in sections) / 1000
    print(f"[score] {len(sections)} sections, {total:.0f}s → ~${0.6 * total / 60:.2f}")
    res = fal_client.subscribe("fal-ai/elevenlabs/music", arguments={
        "composition_plan": {"positive_global_styles": plan["positive_global_styles"],
                             "negative_global_styles": plan["negative_global_styles"],
                             "sections": sections},
        "respect_sections_durations": True,
        "output_format": "mp3_44100_192"}, with_logs=False)
    url = res.get("audio", {}).get("url") or next(v["url"] for v in res.values()
                                                  if isinstance(v, dict) and "url" in v)
    out = base(film) / (args.out or "score.mp3")
    out.write_bytes(requests.get(url, timeout=300).content)
    print(f"[score] → {out}")


# ── key detection (chroma + Krumhansl profiles) ───────────────────────────
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def load_audio(path: Path) -> np.ndarray:
    raw = subprocess.check_output([config.FFMPEG, "-v", "error", "-i", str(path), "-f", "f32le",
                                   "-ac", "2", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def detect_key(x: np.ndarray, t0=0.0, t1=None) -> tuple[str, int, float]:
    mono = x.mean(axis=1)[int(t0 * SR): int(t1 * SR) if t1 else None]
    n = 8192
    chroma = np.zeros(12)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    valid = (freqs > 60) & (freqs < 2000)
    midi = 69 + 12 * np.log2(freqs[valid] / 440)
    pcs = np.round(midi).astype(int) % 12
    win = np.hanning(n)
    for i in range(0, len(mono) - n, n // 2):
        mag = np.abs(np.fft.rfft(mono[i:i + n] * win))[valid]
        np.add.at(chroma, pcs, mag)
    best = (-9, "C", 0)
    for pc in range(12):
        for name, prof in (("major", MAJOR), ("minor", MINOR)):
            r = np.corrcoef(np.roll(prof, pc), chroma)[0, 1]
            if r > best[0]:
                best = (r, name, pc)
    return best[1], best[2], best[0]


def cmd_key(film: dict, args) -> None:
    x = load_audio(base(film) / "score.mp3")
    mode, pc, r = detect_key(x)
    print(f"[key] whole score: {PITCH_CLASSES[pc]} {mode} (r={r:.2f})")
    t = 0.0
    for s in film["score"]["sections"]:
        d = s["duration_ms"] / 1000
        m2, pc2, r2 = detect_key(x, t, t + d)
        print(f"   {s['section_name']:18s} {t:6.1f}s  {PITCH_CLASSES[pc2]} {m2} (r={r2:.2f})")
        t += d


# ── mix ───────────────────────────────────────────────────────────────────
def lufs(path: Path) -> float:
    out = subprocess.run([config.FFMPEG, "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    line = [l for l in out.splitlines() if l.strip().startswith("I:")][-1]
    return float(line.split()[1])


def _write(path: Path, x: np.ndarray) -> None:
    wavfile.write(str(path), SR, np.clip(x, -1, 1).astype(np.float32))


def _load_timeline(film: dict) -> dict:
    tl = json.loads((base(film) / "timeline.json").read_text())
    starts = {b["id"]: b["start"] for b in tl}
    end = tl[-1]["start"] + tl[-1]["dur"]
    starts["END"] = end  # the end-title segment starts here
    return starts


def _gt(spec, starts: dict) -> float:
    """Global time from either a number (global seconds) or [beat_id, local_s]."""
    if isinstance(spec, (int, float)):
        return float(spec)
    return starts[spec[0]] + float(spec[1])


def _automation(points: list, n: int, starts: dict) -> np.ndarray:
    """points: [[time, dB], ...] where time = global seconds or [beat, local_s]."""
    if not points:
        return np.ones(n)
    pts = sorted((_gt(p[0], starts), float(p[1])) for p in points)
    ts = np.array([p[0] for p in pts]) * SR
    db = np.array([p[1] for p in pts])
    return 10 ** (np.interp(np.arange(n), ts, db) / 20)


def _ranges_db(ranges: list, n: int, starts: dict, ramp: float = 0.08) -> np.ndarray:
    """ranges: [[beat, t0, t1, dB], ...] (beat-local seconds; dB default -60).
    Returns a linear gain curve that dips to dB inside each range (deepest
    wins where ranges overlap) with short linear ramps — used to mute stray
    speech in the native track and to duck the score under lines/notes."""
    grid = 1000  # Hz
    m = int(n / SR * grid) + 2
    db = np.zeros(m)
    for r in ranges:
        g0, g1 = _gt([r[0], r[1]], starts), _gt([r[0], r[2]], starts)
        depth = r[3] if len(r) > 3 else -60.0
        t = np.arange(m) / grid
        shape = np.clip(np.minimum((t - (g0 - ramp)) / ramp, ((g1 + ramp) - t) / ramp), 0, 1)
        db = np.minimum(db, depth * shape)
    return 10 ** (np.interp(np.arange(n) / SR, np.arange(m) / grid, db) / 20)


def cmd_mix(film: dict, args) -> None:
    b = base(film)
    mixcfg = film.get("mix", {})
    native = load_audio(b / "native_audio.wav")
    n_film = len(native)
    tail = mixcfg.get("tail_s", 4.0)
    n = n_film + int(tail * SR)
    tonic_pc = PITCH_CLASSES.index(mixcfg.get("tonic", "D"))
    starts = _load_timeline(film)

    # designed cues
    designed = np.zeros((n + 8 * SR, 2))
    for cue in film.get("cues", []):
        st = render_cue(cue, tonic_pc)
        t = _gt([cue["beat"], cue["t"]] if "beat" in cue else cue["t"], starts)
        i = int(t * SR)
        designed[i: i + len(st)] += st[: len(designed) - i]
    designed = designed[:n]

    # score
    score = load_audio(b / "score.mp3")[:n]
    score = np.pad(score, ((0, max(0, n - len(score))), (0, 0)))
    native = np.pad(native, ((0, n - n_film), (0, 0)))

    # stem normalisation to reference loudness, then automation
    for name, arr in (("native", native), ("designed", designed), ("score", score)):
        _write(b / f"stem_{name}.wav", arr)
    ref = {"native": mixcfg.get("native_lufs", -20.0), "designed": mixcfg.get("designed_lufs", -19.0),
           "score": mixcfg.get("score_lufs", -21.0)}
    stems = {}
    for name, arr in (("native", native), ("designed", designed), ("score", score)):
        g = 10 ** ((ref[name] - lufs(b / f"stem_{name}.wav")) / 20)
        stems[name] = arr * g
    stems["native"] *= _automation(mixcfg.get("native_auto", []), n, starts)[:, None]
    stems["score"] *= _automation(mixcfg.get("score_auto", []), n, starts)[:, None]
    stems["designed"] *= _automation(mixcfg.get("designed_auto", []), n, starts)[:, None]
    stems["native"] *= _ranges_db(mixcfg.get("native_mute", []), n, starts)[:, None]
    stems["score"] *= _ranges_db(mixcfg.get("score_duck", []), n, starts, ramp=0.35)[:, None]
    for name, arr in stems.items():  # processed stems, for level QC
        _write(b / f"proc_{name}.wav", arr / 4.0)
    # fade out at the very end
    fade = np.ones(n)
    fl = int(1.5 * SR)
    fade[-fl:] = np.linspace(1, 0, fl)
    mix = (stems["native"] + stems["designed"] + stems["score"]) * fade[:, None]
    pre = b / "film_mix_pre.wav"
    _write(pre, mix / max(1.0, np.abs(mix).max() / 0.98))
    out = b / "film_mix.wav"
    subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-i", str(pre), "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=14", "-ar", str(SR), str(out)], check=True)
    print(f"[mix] {out}  ({n / SR:.1f}s)  final LUFS={lufs(out):.1f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["score", "key", "mix"])
    ap.add_argument("film")
    ap.add_argument("--out")
    args = ap.parse_args()
    film = json.loads(Path(args.film).read_text())
    {"score": cmd_score, "key": cmd_key, "mix": cmd_mix}[args.cmd](film, args)


if __name__ == "__main__":
    main()
