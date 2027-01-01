#!/usr/bin/env python3
"""স্লাইডার আলাদা করে: images/gallery/_slider এর ছবি স্লাইডারে যাবে, আর্কাইভে সব থাকবে। একবার চালালেই হবে।"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAL = ROOT / "images" / "gallery"


def patch(text, old, new, name):
    if new in text:
        return text
    if text.count(old) != 1:
        sys.exit(f"{name} ফাইলে প্রত্যাশিত লাইন পাওয়া যায়নি। কিছু বদলানো হয়নি।")
    return text.replace(old, new)


files = {n: (ROOT / n).read_text(encoding="utf-8") for n in ("index.html", "make_gallery.py")}
h, m = files["index.html"], files["make_gallery.py"]

h = patch(h, "slides=all.slice(0,12);",
          'var base=all.length;if(d.slider){d.slider.forEach(function(p){all.push({src:p,title:"আমাদের কার্যক্রম",date:""});});slides=all.slice(base);}else{base=0;slides=all.slice(0,12);}',
          "index.html")
h = patch(h, "openLb(i);});\n        st.appendChild(s)", "openLb(base+i);});\n        st.appendChild(s)", "index.html")
h = patch(h, 'function bn(d){try{', 'function bn(d){if(!d)return "";try{', "index.html")

m = patch(m, "if not os.path.isdir(folder):", 'if name == "_slider" or not os.path.isdir(folder):', "make_gallery.py")
m = patch(m, 'data = {"events": events}',
          'sdir = os.path.join(ROOT, "_slider")\n'
          '    slider = sorted(f for f in os.listdir(sdir) if f.lower().endswith(EXT)) if os.path.isdir(sdir) else []\n'
          '    for f in slider:\n'
          '        shrink(os.path.join(sdir, f))\n'
          '    data = {"events": events, "slider": [ROOT + "/_slider/" + f for f in slider]}',
          "make_gallery.py")

(ROOT / "index.html").write_text(h, encoding="utf-8")
(ROOT / "make_gallery.py").write_text(m, encoding="utf-8")

# আগের ৪টি ছবি স্লাইডারে কপি হবে, আর্কাইভেও থাকবে
slider = GAL / "_slider"
slider.mkdir(parents=True, exist_ok=True)
for i, (name, title) in enumerate((("2026-12-16-victory-day", "মহান বিজয় দিবস"),
                                   ("2026-12-14-shaheed-buddhijibi-dibas", "শহিদ বুদ্ধিজীবী দিবস")), 1):
    old = GAL / name
    if old.is_dir():
        for f in sorted(old.glob("*.jpg")):
            shutil.copy2(f, slider / f"{i}-{f.name}")
    elif list(slider.glob(f"{i}-*.jpg")):  # আগে সরানো হয়ে থাকলে আর্কাইভে ফিরিয়ে আনা
        old.mkdir()
        for f in slider.glob(f"{i}-*.jpg"):
            shutil.copy2(f, old / f.name[2:])
        (old / "title.txt").write_text(title, encoding="utf-8")

(ROOT / "upload_photos.bat").write_bytes(
    b'@echo off\r\ncd /d "%~dp0"\r\npython -m pip install -q pillow pillow-heif\r\n'
    b'python import_drive.py\r\npython make_gallery.py\r\npause\r\n')
subprocess.run([sys.executable, "make_gallery.py"], cwd=ROOT, check=True)
print("\nSlider ready. Photos in slider:", len(list(slider.glob('*.*'))))
print("Now: Commit and Push in GitHub Desktop.")
