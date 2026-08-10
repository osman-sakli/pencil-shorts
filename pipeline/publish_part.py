"""Bölüm part'ını short platformlarına yayınlar (cron-güvenli, çift yayın korumalı).

Kullanım: python3 pipeline/publish_part.py --script examples/treasure_map.json --part 2 --of 2
Marker dosyası (out/.published_<slug>_partN) varsa hiçbir şey yapmaz.

ÖNEMLİ (2026-08-10 dersi): yerel marker dosyası SADECE bu makinede bilinir —
bulut zamanlayıcısı S3'teki queue.json'u okur, yerel marker'dan HABERSİZDİR.
Bu yüzden burada elle yayınlanan part, S3 kuyruğunda da published_at olarak
işaretlenir — yoksa zamanlayıcı ertesi gün AYNI part'ı tekrar yayınlar
(2026-08-09/10'da art arda iki gün yaşandı).
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import config

sys.path.insert(0, str(config.ROOT / "publish"))
import upload


def _sync_s3_queue(key: str, results: dict) -> None:
    """S3 kuyruğundaki eşleşen kaydı published_at ile işaretler — bulut
    zamanlayıcısının aynı part'ı ertesi gün tekrar seçmesini önler."""
    try:
        import boto3
        bucket = "pencil-shorts-parts-339712706640"
        s3 = boto3.client("s3")
        raw = s3.get_object(Bucket=bucket, Key="queue.json")["Body"].read()
        queue = json.loads(raw)
        found = False
        for it in queue:
            if it.get("key") == key:
                it["published_at"] = dt.datetime.utcnow().isoformat() + "Z"
                it["results"] = str(results) + " (publish_part.py ile elle yayınlandı)"
                found = True
        if found:
            s3.put_object(Bucket=bucket, Key="queue.json",
                          Body=json.dumps(queue, ensure_ascii=False, indent=2).encode())
            print(f"  S3 kuyruğu senkronize edildi ({key} işaretlendi).")
        else:
            print(f"  UYARI: S3 kuyruğunda '{key}' bulunamadı — senkronize edilemedi "
                  f"(kuyrukta hiç yoksa sorun değil, ama anahtar farklıysa kontrol et).")
    except Exception as e:
        print(f"  UYARI: S3 kuyruğu senkronize edilemedi ({e}). "
              f"Elle kontrol et — yoksa yarın aynı part tekrar yayınlanabilir.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--part", type=int, required=True)
    ap.add_argument("--of", type=int, required=True)
    ap.add_argument("--platforms", default="tiktok,instagram,facebook,youtube")
    args = ap.parse_args()

    script = json.loads((config.ROOT / args.script).read_text(encoding="utf-8"))
    slug = "".join(c for c in script["title"].lower() if c.isalnum())[:24]
    marker = config.OUT / f".published_{slug}_part{args.part}"
    if marker.exists():
        print(f"Part {args.part} zaten yayınlanmış ({marker.name}), atlanıyor.")
        return

    video = config.OUT / f"cartoon_part_{args.part}.mp4"
    if not video.exists():
        sys.exit(f"{video} yok!")

    tag = f" — Part {args.part}/{args.of}"
    extra = (f"Part {args.part} of {args.of}! The adventure continues! 🎬\n\n"
             if args.part > 1 else
             f"Part 1 of {args.of}! Part 2 tomorrow! ⏰\n\n")
    meta = {"title": script["title"] + tag,
            "description": extra + script.get("description", ""),
            "hashtags": script.get("hashtags", []) + [f"part{args.part}"]}

    results = upload.publish(args.platforms.split(","),
                             video_path=video, manifest_data=meta)
    marker.write_text(json.dumps(str(results), ensure_ascii=False), encoding="utf-8")
    print(f"Part {args.part} yayınlandı, marker yazıldı.")

    s3_key = f"parts/{slug}_part_{args.part}.mp4"
    _sync_s3_queue(s3_key, results)


if __name__ == "__main__":
    main()
