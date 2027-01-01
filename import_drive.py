#!/usr/bin/env python3
"""ড্রাইভ থেকে নামানো ছবির ফোল্ডারগুলো images/gallery/ তে সাজিয়ে কপি করে।
রিপোর ফোল্ডারে রেখে চালান:  python import_drive.py
দরকার:  pip install pillow pillow-heif
"""
import re
import sys
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("আগে চালান:  pip install pillow pillow-heif")
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()  # আইফোনের HEIC ছবি
except ImportError:
    pass

EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
OUT = Path(__file__).resolve().parent / "images" / "gallery"
BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def find_date(name, photos):
    s = name.translate(BN)
    for pat, order in ((r"(20\d\d)[-._ ](\d{1,2})[-._ ](\d{1,2})", (0, 1, 2)),
                       (r"(\d{1,2})[-._ ](\d{1,2})[-._ ](20\d\d)", (2, 1, 0))):
        m = re.search(pat, s)
        if m:
            try:
                return date(*(int(m.groups()[i]) for i in order)).isoformat()
            except ValueError:
                pass
    for p in photos:  # নামে তারিখ না থাকলে ছবি তোলার তারিখ
        try:
            ex = Image.open(p).getexif()
            v = ex.get_ifd(0x8769).get(36867) or ex.get(306)
            if v:
                return date(*map(int, v[:10].split(":"))).isoformat()
        except Exception:
            pass
    # কোনো তথ্য না থাকলে ফাইলের তারিখ
    return date.fromtimestamp(min(p.stat().st_mtime for p in photos)).isoformat()


def main():
    src = Path(input("আপনার ছবির মূল ফোল্ডারটি এখানে টেনে আনুন, তারপর Enter: ").strip().strip("\"'"))
    if not src.is_dir():
        sys.exit("ফোল্ডার পাওয়া যায়নি।")
    OUT.mkdir(parents=True, exist_ok=True)
    done = {t.read_text(encoding="utf-8").strip() for t in OUT.glob("*/title.txt")}
    skipped = []

    for folder in [src] + sorted(p for p in src.rglob("*") if p.is_dir()):
        photos = sorted(f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in EXT)
        if not photos:
            continue
        title = " – ".join(folder.relative_to(src).parts).strip() or folder.name
        if title in done:
            print("আগেই আছে, বাদ:", title)
            continue
        day = find_date(title, photos)
        n = 1
        while (dest := OUT / f"{day}-event-{n:02d}").exists():
            n += 1
        dest.mkdir()
        count = 0
        for p in photos:
            try:
                im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
                im.thumbnail((1400, 1400))
                im.save(dest / f"{count + 1:03d}.jpg", quality=80, optimize=True)
                count += 1
            except Exception:
                skipped.append(str(p))
        if count:
            print("তারিখ:", day)
            (dest / "title.txt").write_text(title, encoding="utf-8")
            done.add(title)
            print(f"{title}: {count} টি ছবি")
        else:
            dest.rmdir()

    mb = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6
    print(f"\nশেষ। গ্যালারির মোট আকার {mb:.0f} MB")
    if skipped:
        print("এই ফাইলগুলো পড়া যায়নি:", *skipped, sep="\n  ")


if __name__ == "__main__":
    main()
