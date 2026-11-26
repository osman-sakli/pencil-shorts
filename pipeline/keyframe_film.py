"""Keyframe-chain film production.

Osman (2026-11-21): "once ilk ve son sahneleri yaratacaksin ki beat
gecislerinde karakter an kaymasi olmasin" — the FIRST and LAST frame of every
beat are generated up front as still keyframes (Nano Banana Pro, with the
character sprites as references) and reviewed; each beat is then rendered
image-to-video FROM its start keyframe TO its end keyframe. Beat N's end
keyframe is beat N+1's start keyframe ("match" cut), so a transition can't
drift: both sides of the boundary are pinned to the same approved image.

Beat model: Kling 4.0 by default (Osman 2026-11-25: "kling4.0 kullanalim daha
ucuz"); Seedance 2.5 stays selectable — film JSON "model", per-beat "model",
or --model (which overrides both). A beat may also list "middle" keyframes
(Kling only, max 8) to pin a long beat in between.

Film JSON: examples/films/<slug>.json (tokens / images / beats / score).
Outputs:   out/films/<slug>/{refs,images,beats}/

Usage:
  python pipeline/keyframe_film.py refs     FILM.json
  python pipeline/keyframe_film.py images   FILM.json --only A1,A2 --variants 2
  python pipeline/keyframe_film.py sheet    FILM.json --only K3,K4      # contact sheet for review
  python pipeline/keyframe_film.py pick     FILM.json K3=2 K4=1
  python pipeline/keyframe_film.py beats    FILM.json --only B1 --dry-run   # args + cost, $0
  python pipeline/keyframe_film.py beats    FILM.json --only B1 [--parallel 3] [--model seedance25]
  python pipeline/keyframe_film.py assemble FILM.json                 # silent master + native audio + timeline
  python pipeline/film_audio.py score|key|mix FILM.json              # score, designed cues, final mix
  python pipeline/keyframe_film.py finish   FILM.json                 # 1080p 16:9 master + end title + 9:16
  python pipeline/keyframe_film.py clips    FILM.json                 # daily vertical clips
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402  (loads .env → FAL_KEY)
import fal_client  # noqa: E402
import requests  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = config.ROOT
SPRITES = ROOT / "characters" / "sprites"
IMG_EDIT = "fal-ai/nano-banana-pro/edit"
IMG_T2I = "fal-ai/nano-banana-pro"
# Beat video models. rate = fal list price per output second (checked 2026-11-25).
I2V_MODELS = {
    # Kling 4.0: start + end (+ up to 8 middle) keyframes, 3-30 s, native audio
    # always on (no flag); fps varies (fal examples 30, our B4 test 24) and the
    # frame follows the keyframe's aspect (2752x1536 → 1280x716). 720p costs
    # 1/3 of Seedance 2.5's 720p. B4 tests 2026-11-25: boundaries pinned far
    # tighter than Seedance; spell out each line's acting ("clearly calls out
    # ... mouth opens wide") or it barely articulates; middle keyframes are
    # pinned but Kling picks WHEN; a ~180° camera change between keyframes
    # becomes an orbit/whip → keep ≤ ~90° per pair (docs/SYSTEM.md §4d).
    "kling4": {"endpoint": "kling/v4/image-to-video",
               "rate": {"720p": 0.157, "1080p": 0.235, "4k": 0.549}},
    "seedance25": {"endpoint": "bytedance/seedance-2.5/image-to-video",
                   "rate": {"480p": 0.2205, "720p": 0.4730, "1080p": 1.164, "4k": 1.840}},
}
DEFAULT_I2V = "kling4"

# Canonical (feet-fixed, 2026-07-15) sprites as transparent cut-outs →
# composited on white for references. NOT the bare <id>.png files: sem.png
# still has the old stubby legs (violates the pen-tip rule) and mira.png has
# closed eyes.
CHAR_SPRITE = {
    "oz": "nursery/oz_neutral_transparent.png",
    "mas": "nursery/mas_neutral_transparent.png",
    "bas": "nursery/bas_happy_transparent.png",
    "saf": "nursery/saf_neutral_transparent.png",
    "sem": "nursery/sem_neutral_transparent.png",
    "mira": "nursery/mira_happy_transparent.png",
}
CHAR_HEIGHT_CM = {"oz": 18.5, "mas": 17, "bas": 15, "saf": 10.5, "sem": 7.5, "mira": 5}
CHAR_LABEL = {"oz": "OZ (dad)", "mas": "MAS (mom)", "bas": "BAS (teen)",
              "saf": "SAF (9)", "sem": "SEM (4)", "mira": "MIRA (baby)"}
REF_DEFAULT_NOTE = {
    "lineup": ("the official Pen Family lineup sheet — each character's exact "
               "design with their NAME written under them, at their correct "
               "relative heights"),
}


def film_dirs(film: dict) -> dict:
    base = config.OUT / "films" / film["slug"]
    d = {k: base / k for k in ("refs", "images", "beats")}
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    d["base"] = base
    return d


def expand(text: str, tokens: dict) -> str:
    for _ in range(2):  # tokens may reference other tokens
        for k, v in tokens.items():
            text = text.replace("{" + k + "}", v)
    return text


# ── references ────────────────────────────────────────────────────────────
def _alpha_crop(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    return im.crop(bbox) if bbox else im


def cmd_refs(film: dict, d: dict, args) -> None:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 44)
    crops = {c: _alpha_crop(SPRITES / f) for c, f in CHAR_SPRITE.items()}
    # individual refs: centered on white with margin
    for c, im in crops.items():
        side = int(max(im.size) * 1.15)
        canvas = Image.new("RGB", (side, side), "white")
        canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
        canvas.resize((1024, 1024), Image.LANCZOS).save(d["refs"] / f"{c}.png")
    # lineup: true relative heights, names underneath
    W, H, base_y, top_h = 2400, 1150, 1000, 900
    px_per_cm = top_h / CHAR_HEIGHT_CM["oz"]
    scaled = {}
    for c, im in crops.items():
        h = int(CHAR_HEIGHT_CM[c] * px_per_cm)
        scaled[c] = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    gap = (W - sum(s.width for s in scaled.values())) // (len(scaled) + 1)
    sheet = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(sheet)
    x = gap
    for c, s in scaled.items():
        sheet.paste(s, (x, base_y - s.height), s)
        label = CHAR_LABEL[c]
        tw = draw.textlength(label, font=font)
        draw.text((x + s.width / 2 - tw / 2, base_y + 40), label, fill="black", font=font)
        x += s.width + gap
    sheet.save(d["refs"] / "lineup.png")
    print(f"[refs] {len(crops)} sprites + lineup → {d['refs']}")


# ── uploads (cached) ──────────────────────────────────────────────────────
def _upload(path: Path, d: dict) -> str:
    cache_f = d["base"] / "upload_cache.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    key = f"{path}:{path.stat().st_mtime_ns}"
    if key not in cache:
        cache[key] = fal_client.upload_file(str(path))
        cache_f.write_text(json.dumps(cache, indent=1))
    return cache[key]


def _download(url: str, dest: Path) -> None:
    r = requests.get(url, timeout=600)
    r.raise_for_status()
    dest.write_bytes(r.content)


# ── keyframes / design images ─────────────────────────────────────────────
def _ref_path(ref: str, d: dict) -> Path:
    if ref == "lineup" or ref in CHAR_SPRITE:
        return d["refs"] / f"{ref}.png"
    p = d["images"] / f"{ref}.png"
    if not p.exists():
        raise SystemExit(f"reference {ref} has no picked image yet ({p}) — run pick first")
    return p


def build_image_prompt(item: dict, film: dict) -> tuple[str, list[str]]:
    tokens = film["tokens"]
    lines, refs = [], []
    for i, r in enumerate(item.get("refs", []), 1):
        r = r if isinstance(r, dict) else {"ref": r}
        name = r["ref"]
        note = r.get("note") or REF_DEFAULT_NOTE.get(name) or (
            f"{name.upper()} — exact character design reference (copy precisely)"
            if name in CHAR_SPRITE else "approved earlier frame — keep consistent")
        lines.append(f"Image {i}: {note}.")
        refs.append(name)
    header = ("REFERENCE IMAGES (in order):\n" + "\n".join(lines) + "\n\n") if lines else ""
    return header + expand(item["prompt"], tokens), refs


def _gen_image(item: dict, film: dict, d: dict, variants: int, resolution: str) -> list[Path]:
    prompt, refs = build_image_prompt(item, film)
    args = {"prompt": prompt, "num_images": variants, "aspect_ratio": "16:9",
            "resolution": resolution, "output_format": "png"}
    if refs:
        args["image_urls"] = [_upload(_ref_path(r, d), d) for r in refs]
    endpoint = IMG_EDIT if refs else IMG_T2I
    t0 = time.time()
    res = fal_client.subscribe(endpoint, arguments=args, with_logs=False)
    outs = []
    existing = len(list(d["images"].glob(f"{item['id']}_v*.png")))
    for k, im in enumerate(res.get("images", []), existing + 1):
        dest = d["images"] / f"{item['id']}_v{k}.png"
        _download(im["url"], dest)
        outs.append(dest)
    (d["images"] / f"{item['id']}_prompt.txt").write_text(prompt)
    print(f"[images] {item['id']}: {len(outs)} variant(s) in {time.time()-t0:.0f}s → "
          + ", ".join(p.name for p in outs))
    return outs


def cmd_images(film: dict, d: dict, args) -> None:
    want = set(args.only.split(",")) if args.only else None
    items = [it for it in film["images"] if not want or it["id"] in want]
    print(f"[images] {len(items)} item(s) × {args.variants} → ~${0.15*len(items)*args.variants:.2f}")
    with ThreadPoolExecutor(max_workers=min(6, len(items) or 1)) as ex:
        futs = {ex.submit(_gen_image, it, film, d, args.variants, args.resolution): it["id"]
                for it in items}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # keep the others going
                print(f"[images] ❌ {futs[f]}: {e}")


def cmd_sheet(film: dict, d: dict, args) -> None:
    ids = args.only.split(",")
    tiles = []
    for i in ids:
        for p in sorted(d["images"].glob(f"{i}_v*.png")):
            tiles.append((p.stem, Image.open(p).convert("RGB")))
    if not tiles:
        raise SystemExit("no variants found")
    tw, th = 960, 540
    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 40)), "black")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
    for n, (name, im) in enumerate(tiles):
        x, y = (n % cols) * tw, (n // cols) * (th + 40)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 40))
        draw.text((x + 10, y + 4), name, fill="yellow", font=font)
    out = d["base"] / f"sheet_{'_'.join(ids)}.jpg"
    sheet.save(out, quality=88)
    print(out)


def cmd_pick(film: dict, d: dict, args) -> None:
    for spec in args.picks:
        iid, v = spec.split("=")
        src = d["images"] / f"{iid}_v{v}.png"
        shutil.copy(src, d["images"] / f"{iid}.png")
        print(f"[pick] {iid} ← {src.name}")


# ── beats (image-to-video, start → end keyframe) ──────────────────────────
def _beat_plan(beat: dict, film: dict, args) -> tuple[str, str]:
    """(model, resolution) for one beat. A resolution the model doesn't offer
    (e.g. the 480p of a Seedance-era film on Kling) falls back to the model's
    cheapest one."""
    model = args.model or beat.get("model") or film.get("model") or DEFAULT_I2V
    rates = I2V_MODELS[model]["rate"]
    res = args.resolution or film.get("resolution") or next(iter(rates))
    return model, (res if res in rates else next(iter(rates)))


def _beat_args(beat: dict, film: dict, model: str, resolution: str, url) -> dict:
    """fal arguments; url(ref_id) → image URL (or a local path for --dry-run)."""
    prompt = beat["prompt"].rstrip() + " " + film["tokens"]["VIDEO_RULES"]
    if model == "kling4":
        if not 3 <= int(beat["duration"]) <= 30:
            raise SystemExit(f"{beat['id']}: Kling 4.0 takes 3-30 s, got {beat['duration']}")
        args = {"prompt": prompt, "start_image_url": url(beat["start"]),
                "end_image_url": url(beat["end"]), "duration": int(beat["duration"]),
                "resolution": resolution}
        if beat.get("middle"):
            if len(beat["middle"]) > 8:
                raise SystemExit(f"{beat['id']}: Kling 4.0 takes at most 8 middle keyframes")
            args["middle_image_urls"] = [url(r) for r in beat["middle"]]
        return args
    return {"prompt": prompt, "image_url": url(beat["start"]), "end_image_url": url(beat["end"]),
            "duration": str(beat["duration"]), "resolution": resolution, "generate_audio": True}


def _render_beat(beat: dict, film: dict, d: dict, model: str, resolution: str) -> Path:
    m = I2V_MODELS[model]
    args = _beat_args(beat, film, model, resolution, lambda ref: _upload(_ref_path(ref, d), d))
    t0 = time.time()
    res = fal_client.subscribe(m["endpoint"], arguments=args, with_logs=False)
    dest = d["beats"] / f"{beat['id']}.mp4"
    if dest.exists():  # keep previous take
        dest.rename(d["beats"] / f"{beat['id']}_prev_{int(time.time())}.mp4")
    _download(res["video"]["url"], dest)
    (d["beats"] / f"{beat['id']}.json").write_text(json.dumps(
        {"model": model, "endpoint": m["endpoint"], "seed": res.get("seed"), "args": args,
         "cost_usd": round(int(beat["duration"]) * m["rate"][resolution], 3),
         "elapsed_s": round(time.time() - t0)}, indent=1))
    print(f"[beats] ✅ {beat['id']} {model} {resolution} ({beat['duration']}s) "
          f"in {time.time()-t0:.0f}s → {dest.name}")
    return dest


def cmd_beats(film: dict, d: dict, args) -> None:
    want = set(args.only.split(",")) if args.only else None
    beats = [b for b in film["beats"] if not want or b["id"] in want]
    plans = {b["id"]: _beat_plan(b, film, args) for b in beats}
    total = 0.0
    for b in beats:
        model, res = plans[b["id"]]
        cost = int(b["duration"]) * I2V_MODELS[model]["rate"][res]
        total += cost
        print(f"[beats] {b['id']:4s} {model:10s} {res:5s} {b['duration']:>2}s  ~${cost:.2f}")
        if args.dry_run:
            local = _beat_args(b, film, model, res, lambda ref: str(_ref_path(ref, d)))
            print("        " + json.dumps(local, ensure_ascii=False)[:1500])
    print(f"[beats] {len(beats)} beat(s), {sum(int(b['duration']) for b in beats)}s → ~${total:.2f}"
          + ("  (dry run — nothing sent, $0)" if args.dry_run else ""))
    if args.dry_run:
        return
    with ThreadPoolExecutor(max_workers=args.parallel) as ex:
        futs = {ex.submit(_render_beat, b, film, d, *plans[b["id"]]): b["id"] for b in beats}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:
                print(f"[beats] ❌ {futs[f]}: {e}")


# ── assemble (silent master + native audio, no re-timing) ─────────────────
def _probe(path: Path, count: bool = True) -> dict:
    """Video stream facts: frames (decoded count), fps, w, h."""
    st = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", *(["-count_frames"] if count else []), "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames,r_frame_rate,width,height", "-of", "json",
         str(path)]))["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return {"frames": int(st["nb_read_frames"]) if count else None,
            "fps": int(num) / int(den), "w": int(st["width"]), "h": int(st["height"])}


def cmd_assemble(film: dict, d: dict, args) -> None:
    """Concats beats at the first beat's native size and frame rate (Seedance
    24 fps; Kling 24 or 30; film JSON "fps" overrides). Per-beat optional
    trim_start_frames / trim_end_frames, counted in that beat's own source
    frames (e.g. B1 opens with a few static frames before the model's own cut).
    Writes film_silent.mp4, native_audio.wav (sample-exact to the video) and
    timeline.json (global start time of every beat — the cue sheet is written
    against this)."""
    probes = {}
    for b in film["beats"]:
        c = d["beats"] / f"{b['id']}.mp4"
        if not c.exists():
            raise SystemExit(f"missing beat {c.name}")
        probes[b["id"]] = _probe(c)
    first = probes[film["beats"][0]["id"]]
    fps = film.get("fps") or round(first["fps"])
    W, H = first["w"] // 2 * 2, first["h"] // 2 * 2
    parts_v, parts_a, timeline, t = [], [], [], 0.0
    for b in film["beats"]:
        c = d["beats"] / f"{b['id']}.mp4"
        p = probes[b["id"]]
        n, src_fps = p["frames"], p["fps"]
        s, e = b.get("trim_start_frames", 0), n - b.get("trim_end_frames", 0)
        dur = (e - s) / src_fps
        v = d["beats"] / f"{b['id']}_norm.mp4"
        subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-i", str(c), "-an", "-vf",
                        f"trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS,fps={fps},"
                        f"scale={W}:{H}:flags=lanczos,setsar=1",
                        "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p",
                        str(v)], check=True)
        a = d["beats"] / f"{b['id']}_native.wav"
        subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-i", str(c), "-vn", "-af",
                        f"atrim=start={s / src_fps}:end={e / src_fps},asetpts=PTS-STARTPTS,apad,"
                        f"atrim=0:{dur},afade=t=in:d=0.01,afade=t=out:st={dur - 0.02}:d=0.02",
                        "-ar", "48000", "-ac", "2", str(a)], check=True)
        parts_v.append(v)
        parts_a.append(a)
        timeline.append({"id": b["id"], "start": round(t, 4), "dur": round(dur, 4)})
        t += dur
    lst = d["base"] / "concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts_v))
    silent = d["base"] / "film_silent.mp4"
    subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(silent)], check=True)
    alst = d["base"] / "concat_audio.txt"
    alst.write_text("".join(f"file '{p}'\n" for p in parts_a))
    subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(alst), str(d["base"] / "native_audio.wav")], check=True)
    (d["base"] / "timeline.json").write_text(json.dumps(timeline, indent=1))
    for tl in timeline:
        print(f"   {tl['id']:4s} {tl['start']:7.2f}s  +{tl['dur']:.2f}s")
    print(f"[assemble] {silent} ({t:.2f}s) + native_audio.wav + timeline.json")


# ── finish: 1080p master + end title + mix, and vertical blurfill ─────────
def cmd_finish(film: dict, d: dict, args) -> None:
    b = d["base"]
    silent, mix, card = b / "film_silent.mp4", b / "film_mix.wav", b / "title_card.png"
    vdur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(silent)]).decode())
    adur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(mix)]).decode())
    tdur = max(2.0, adur - vdur)
    fps = round(_probe(silent, count=False)["fps"])
    master = b / "final_16x9.mp4"
    grade = ("scale=1920:1080:flags=lanczos,setsar=1,unsharp=5:5:0.55:5:5:0.0,"
             "noise=alls=3:allf=t,format=yuv420p")
    fc = (f"[0:v]{grade}[main];"
          f"[1:v]scale=1920:1080,format=yuv420p,fade=t=in:st=0:d=0.8,"
          f"fade=t=out:st={tdur - 1.0:.2f}:d=1.0,setsar=1[title];"
          f"[main][title]concat=n=2:v=1:a=0[v]")
    subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-i", str(silent),
                    "-loop", "1", "-framerate", str(fps), "-t", f"{tdur:.3f}", "-i", str(card),
                    "-i", str(mix), "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-r", str(fps),
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart",
                    str(master)], check=True)
    vert = b / "final_9x16.mp4"
    fcv = ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
           "gblur=sigma=28,eq=brightness=-0.12[bg];[0:v]scale=1080:-2[fg];"
           "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]")
    subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-i", str(master),
                    "-filter_complex", fcv, "-map", "[v]", "-map", "0:a", "-c:v", "libx264",
                    "-crf", "18", "-preset", "slow", "-c:a", "copy", "-movflags", "+faststart",
                    str(vert)], check=True)
    print(f"[finish] {master}\n[finish] {vert}  (title {tdur:.1f}s)")


def cmd_clips(film: dict, d: dict, args) -> None:
    """Daily short clips (10-14 s, one coherent moment each) cut from the
    finished 16:9 master with its final mix, made vertical with blurfill.
    film["clips"] = [{"id", "from": [beat, local_s], "to": [beat, local_s], "hook"}]"""
    tl = {b["id"]: b["start"] for b in json.loads((d["base"] / "timeline.json").read_text())}
    master = d["base"] / "final_16x9.mp4"
    out_dir = d["base"] / "clips"
    out_dir.mkdir(exist_ok=True)
    fcv = ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
           "gblur=sigma=28,eq=brightness=-0.12[bg];[0:v]scale=1080:-2[fg];"
           "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]")
    for n, c in enumerate(film.get("clips", []), 1):
        t0 = tl[c["from"][0]] + c["from"][1]
        t1 = tl[c["to"][0]] + c["to"][1]
        dur = t1 - t0
        out = out_dir / f"{n:02d}_{c['id']}.mp4"
        subprocess.run([config.FFMPEG, "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", str(master),
                        "-t", f"{dur:.3f}", "-filter_complex",
                        fcv.replace("format=yuv420p[v]", f"format=yuv420p,fade=t=out:st={dur - 0.35:.2f}:d=0.35[v]"),
                        "-map", "[v]", "-map", "0:a", "-af", f"afade=t=out:st={dur - 0.5:.2f}:d=0.5",
                        "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(out)], check=True)
        print(f"[clips] {out.name}  {t0:.2f}–{t1:.2f}s ({dur:.1f}s)  “{c['hook']}”")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["refs", "images", "sheet", "pick", "beats", "assemble", "finish", "clips"])
    ap.add_argument("film")
    ap.add_argument("picks", nargs="*")
    ap.add_argument("--only")
    ap.add_argument("--variants", type=int, default=2)
    ap.add_argument("--resolution", default=None)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--model", choices=sorted(I2V_MODELS), default=None,
                    help=f"beat video model (default: film JSON 'model', else {DEFAULT_I2V})")
    ap.add_argument("--dry-run", action="store_true",
                    help="beats: print each beat's model, cost and arguments without calling fal ($0)")
    args = ap.parse_args()
    film = json.loads(Path(args.film).read_text())
    d = film_dirs(film)
    if args.cmd == "images" and not args.resolution:
        args.resolution = "2K"
    {"refs": cmd_refs, "images": cmd_images, "sheet": cmd_sheet, "pick": cmd_pick,
     "beats": cmd_beats, "assemble": cmd_assemble, "finish": cmd_finish,
     "clips": cmd_clips}[args.cmd](film, d, args)


if __name__ == "__main__":
    main()
