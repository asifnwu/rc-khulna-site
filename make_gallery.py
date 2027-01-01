#!/usr/bin/env python3
"""BOU Khulna photo gallery builder.

Scans images/gallery/<event-folder>/*.jpg, shrinks big photos in place
(max 1400 px wide, about 200 KB) and writes photos.json for the web page.

Folder name: YYYY-MM-DD-any-english-words  (example: 2026-12-14-ssc-orientation)
Optional: put a title.txt (Bangla title) inside the folder.
"""
import json
import os
import re
import sys

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

ROOT = "images/gallery"
OUT = "photos.json"
EXT = (".jpg", ".jpeg", ".png", ".webp")
MAX_W = 1400
BIG = 350 * 1024  # shrink only files bigger than this


def shrink(path):
    if Image is None or os.path.getsize(path) <= BIG:
        return
    try:
        im = ImageOps.exif_transpose(Image.open(path))
        if im.width > MAX_W:
            im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
        if path.lower().endswith(".png"):
            im.save(path, optimize=True)
        else:
            im.convert("RGB").save(path, "JPEG", quality=80, optimize=True, progressive=True)
        print("shrunk", path, os.path.getsize(path) // 1024, "KB")
    except Exception as e:  # noqa: BLE001
        print("could not shrink", path, e, file=sys.stderr)


def title_of(folder, name):
    t = os.path.join(folder, "title.txt")
    if os.path.exists(t):
        with open(t, encoding="utf-8") as f:
            v = f.read().strip()
        if v:
            return v
    return re.sub(r"^\d{4}-\d{2}-\d{2}-?", "", name).replace("-", " ").replace("_", " ").strip().title()


def main():
    events = []
    if os.path.isdir(ROOT):
        for name in sorted(os.listdir(ROOT), reverse=True):
            folder = os.path.join(ROOT, name)
            if name == "_slider" or not os.path.isdir(folder):
                continue
            files = sorted(f for f in os.listdir(folder) if f.lower().endswith(EXT))
            if not files:
                continue
            for f in files:
                shrink(os.path.join(folder, f))
            m = re.match(r"(\d{4}-\d{2}-\d{2})", name)
            events.append({
                "folder": name,
                "date": m.group(1) if m else "",
                "title": title_of(folder, name),
                "photos": [ROOT + "/" + name + "/" + f for f in files],
            })
    events.sort(key=lambda e: e["date"] or e["folder"], reverse=True)
    sdir = os.path.join(ROOT, "_slider")
    slider = sorted(f for f in os.listdir(sdir) if f.lower().endswith(EXT)) if os.path.isdir(sdir) else []
    for f in slider:
        shrink(os.path.join(sdir, f))
    data = {"events": events, "slider": [ROOT + "/_slider/" + f for f in slider]}
    old = None
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as f:
                old = json.load(f)
        except Exception:  # noqa: BLE001
            old = None
    if old == data:
        print("No change.")
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Saved", sum(len(e["photos"]) for e in events), "photos in", len(events), "events.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
