#!/usr/bin/env python3
"""BOU Khulna: take the latest flash notices from bou.ac.bd and save them to notices.json.

Runs on GitHub Actions every hour. If the BOU site cannot be read, or no notices
are found, the existing notices.json is left untouched (the web page keeps working).
"""
import html
import json
import re
import ssl
import sys
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urljoin

URLS = [
    "https://bou.ac.bd/RC/Khulna",
    "https://www.bou.ac.bd/RC/Khulna",
    "https://bou.ac.bd/public/RC/Khulna",
]
OUT = "notices.json"
MAX_ITEMS = 8
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; BOU-Khulna-notice-bot/1.0)"}

ANCHOR = re.compile(
    r'<a\b[^>]*?href\s*=\s*["\']([^"\']*upload/notice/flashnews/[^"\']+)["\'][^>]*>(.*?)</a>',
    re.I | re.S,
)


def fetch(url, verify=True):
    ctx = None if verify else ssl._create_unverified_context()
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=40, context=ctx) as r:
        return r.read().decode("utf-8", errors="replace")


def get_page():
    for url in URLS:
        for verify in (True, False):  # second try only if the site's certificate chain is broken
            try:
                return url, fetch(url, verify)
            except Exception as e:  # noqa: BLE001
                print(f"fetch failed ({url}, verify={verify}): {e}", file=sys.stderr)
    return None, None


def parse(page, base):
    items, seen = [], set()
    for href, inner in ANCHOR.findall(page):
        title = html.unescape(re.sub(r"<[^>]+>", " ", inner))
        title = re.sub(r"\s+", " ", title).strip()
        link = urljoin(base, html.unescape(href.strip()))
        if not title or link in seen:
            continue
        seen.add(link)
        items.append({"title": title, "url": link})
        if len(items) >= MAX_ITEMS:
            break
    return items


def main():
    base, page = get_page()
    if not page:
        print("Could not read the BOU page. Keeping the old notices.")
        return 0
    items = parse(page, base)
    if not items:
        print("No notices found on the page. Keeping the old notices.")
        return 0
    try:
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
    except Exception:  # noqa: BLE001
        old = {}
    if old.get("items") == items:
        print("No change.")
        return 0
    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": items}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Saved {len(items)} notices.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
