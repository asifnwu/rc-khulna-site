"""বাউবির ৪টি নোটিশ বিভাগের সব পাতা পড়ে board.json বানায়।"""
import json, re, time, html, datetime, subprocess, urllib.request
from urllib.parse import urljoin

CATS = ["Admission", "Registration", "Examination", "Result"]
BASE = "https://www.bou.ac.bd/NoticeBoard/"

def fetch(url):
    for n in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
        except Exception:
            if n == 2: raise
            time.sleep(5)

def date_of(t):
    m = re.search(r"\d{4}-\d{2}-\d{2}", t)
    if m: return m[0]
    m = re.search(r"\d{1,2} [A-Z][a-z]{2} \d{4}", t)
    return datetime.datetime.strptime(m[0], "%d %b %Y").date().isoformat() if m else ""

def parse(page, url):
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S | re.I):
        link = re.search(r"""href=["']([^"']*/upload/[^"']+)["']""", row, re.I)
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
        if link and len(cells) > 1:
            out.append({"title": cells[1], "url": urljoin(url, link[1].strip()),
                        "date": date_of(" ".join(cells[2:]))})
    return out

def history():
    """notices.json-এর আগের সংস্করণগুলো থেকে পুরোনো ফ্ল্যাশ নিউজ (নতুনটা আগে)।"""
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, check=True, encoding="utf-8").stdout
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        git("fetch", "--unshallow")
    old = {}
    for h in git("log", "--format=%H", "--", "notices.json").split():
        try:
            for x in json.loads(git("show", f"{h}:notices.json"))["items"]:
                old.setdefault(x["url"], x)
        except Exception:
            pass
    return list(old.values())

def main():
    try:
        data = json.load(open("board.json", encoding="utf-8"))
    except FileNotFoundError:
        data = {"cats": {}, "complete": []}
    failed = []
    before = json.dumps([data["cats"], data.get("flash")], sort_keys=True)
    if not data.get("seeded"):   # একবারই
        try:
            have = {x["url"] for x in data.get("flash", [])}
            data["flash"] = data.get("flash", []) + [x for x in history() if x["url"] not in have]
            data["seeded"] = True
        except Exception as e:
            failed.append(f"history: {e}")
    try:   # ফ্ল্যাশ নিউজ আর্কাইভ: নতুনগুলো ওপরে, পুরোনো মোছে না
        now = json.load(open("notices.json", encoding="utf-8"))["items"]
        seen = {x["url"] for x in now}
        data["flash"] = now + [x for x in data.get("flash", []) if x["url"] not in seen]
    except Exception as e:
        failed.append(f"notices.json: {e}")
    for cat in CATS:
        items = {x["url"]: x for x in data["cats"].get(cat, [])}
        full = cat not in data["complete"]   # প্রথমবার সব পাতা
        try:
            for p in range(1, 301):
                url = f"{BASE}{cat}?page={p}"
                rows = parse(fetch(url), url)
                if p == 1 and not rows: raise ValueError("কোনো নোটিশ পাওয়া যায়নি")
                new = [r for r in rows if r["url"] not in items]
                items.update({r["url"]: r for r in rows})
                if not rows or (not full and not new): break
                time.sleep(1)
            if full: data["complete"].append(cat)
        except Exception as e:
            failed.append(f"{cat}: {e}")
        data["cats"][cat] = sorted(items.values(), key=lambda x: x["date"], reverse=True)
        print(cat, len(items))
    if json.dumps([data["cats"], data.get("flash")], sort_keys=True) != before:   # বদল না হলে নতুন commit নয়
        data["updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        json.dump(data, open("board.json", "w", encoding="utf-8"), ensure_ascii=False)
    if failed: raise SystemExit("; ".join(failed))

if __name__ == "__main__":
    main()
