"""Step 1c - Polite news scraper (Kannada Prabha).

Reads each site's public sitemap (allowed by robots.txt), downloads article
HTML with a fixed delay between requests, and stores the raw HTML untouched
in raw/news/<site>/.  Text extraction happens later in 02_to_text.py, so the
raw data is kept exactly as downloaded.

Udayavani was evaluated and dropped: its article pages are rendered
client-side (Next.js), so the article body is not present in the HTML.

Usage:  python scripts/01_scrape_news.py [max_per_site]
"""
import hashlib
import re
import sys
import threading
import time
from pathlib import Path
from urllib import robotparser

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "raw" / "news"
UA = "Mozilla/5.0 (compatible; student-corpus-bot/1.0; academic NLP project)"
DELAY = 1.0  # seconds between requests to the same site
MAX_PER_SITE = int(sys.argv[1]) if len(sys.argv) > 1 else 2000

SITES = {
    "kannadaprabha": {
        "robots": "https://www.kannadaprabha.com/robots.txt",
        "sitemaps": ["https://www.kannadaprabha.com/news_sitemap.xml",
                     "https://www.kannadaprabha.com/sitemap.xml"],
        "keep": lambda u: re.search(r"/20\d\d/[A-Z][a-z]{2}/\d\d/", u) is not None,
    },
}

LOC_RE = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*(\S+?)\s*(?:\]\]>)?\s*</loc>", re.S)


def get(session, url):
    r = session.get(url, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def collect_urls(session, cfg, rp, limit):
    """Walk sitemaps (following sitemap indexes one level down)."""
    urls, queue, seen_maps = [], list(cfg["sitemaps"]), set()
    while queue and len(urls) < limit:
        sm = queue.pop(0)
        if sm in seen_maps:
            continue
        seen_maps.add(sm)
        try:
            xml = get(session, sm)
        except Exception as e:  # noqa: BLE001
            print(f"  sitemap failed {sm}: {e}", flush=True)
            continue
        time.sleep(DELAY)
        for loc in LOC_RE.findall(xml):
            if loc.endswith(".xml"):
                queue.append(loc)
            elif cfg["keep"](loc) and rp.can_fetch(UA, loc) and loc not in urls:
                urls.append(loc)
    return urls[:limit]


def scrape(site, cfg):
    out = OUT / site
    out.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    # Fetch robots.txt with our own session (urllib's default UA gets a 403,
    # which RobotFileParser.read() silently turns into "disallow everything").
    rp = robotparser.RobotFileParser()
    rp.parse(get(s, cfg["robots"]).splitlines())
    urls = collect_urls(s, cfg, rp, MAX_PER_SITE)
    print(f"[{site}] {len(urls)} article URLs", flush=True)
    ok = fail = 0
    with open(out / "_urls.tsv", "a", encoding="utf-8") as log:
        for i, u in enumerate(urls, 1):
            f = out / (hashlib.md5(u.encode()).hexdigest() + ".html")
            if f.exists():
                ok += 1
                continue
            try:
                f.write_text(get(s, u), encoding="utf-8")
                log.write(f"{f.name}\t{u}\n")
                ok += 1
            except Exception as e:  # noqa: BLE001
                fail += 1
                print(f"  [{site}] fail {u}: {e}", flush=True)
            if i % 100 == 0:
                print(f"[{site}] {i}/{len(urls)} ok={ok} fail={fail}", flush=True)
            time.sleep(DELAY)
    print(f"[{site}] DONE ok={ok} fail={fail}", flush=True)


if __name__ == "__main__":
    threads = [threading.Thread(target=scrape, args=(k, v)) for k, v in SITES.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
