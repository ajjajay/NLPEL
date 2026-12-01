"""Step 2 - Convert every raw source into plain UTF-8 text, one paragraph per line.

Inputs  (raw/ and text/*_extract produced by WikiExtractor)
Outputs text/<source>.txt   for source in wikipedia, wikisource, news, indiccorp

What is removed here is *markup and headers only*; nothing is filtered by
content yet.  That way the "dirty" analysis (03_analyze.py --stage raw) shows
what a naive corpus really looks like.

  wikipedia / wikisource : WikiExtractor already turned wikitext into text.
                           We drop the <doc ...> / </doc> wrappers and the
                           article-title line that follows every <doc> tag.
  news                   : trafilatura pulls the article body out of the HTML
                           (menus, ads, scripts, footers are discarded).
  indiccorp              : 8 byte-range slices of IndicCorp v2 (kn).  A byte
                           range can start/end in the middle of a line (even
                           in the middle of a multi-byte character), so the
                           first and last line of every slice are discarded.

For every source, HTML entities left behind by the extractors (&amp; &lt;
&gt; &#39; ...) are decoded, and markup tags with ASCII names that appear
after decoding (<ref>, <chem>, <templatestyles .../>, <pages index=.../>)
are deleted.  Angle brackets around Kannada text (<ಮಂಕುತಿಮ್ಮನ ಕಗ್ಗ>) are
quotation marks, not tags, and are kept.  Counts go to results/to_text_stats.json.
"""
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "text"
DOC_OPEN = re.compile(r'^<doc id="[^"]*" url="[^"]*" title="[^"]*">$')
ENTITY = re.compile(r"&(?:[A-Za-z]{2,8}|#\d{1,7}|#[xX][0-9A-Fa-f]{1,6});")
TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?/?>")
STATS = Counter()


INLINE_TAGS = {"sub", "sup", "b", "i", "u", "s", "small", "big", "span", "font", "abbr", "dfn", "code", "tt", "em", "strong"}


def _tag_repl(m):
    """Inline formatting tags vanish (H<sub>2</sub>O -> H2O); others leave a space."""
    name = re.match(r"</?([A-Za-z0-9]+)", m.group(0)).group(1).lower()
    return "" if name in INLINE_TAGS else " "


def strip_markup(name, line):
    if "&" in line and ENTITY.search(line):
        line = html.unescape(line)
        STATS[f"{name}:lines_with_entities"] += 1
    if "<" in line:
        line, k = TAG.subn(_tag_repl, line)
        if k:
            STATS[f"{name}:lines_with_tags"] += 1
    return line


def write_lines(name, lines):
    out = TEXT / f"{name}.txt"
    n = 0
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            line = strip_markup(name, line).strip()
            if line:
                f.write(line + "\n")
                n += 1
    print(f"{name:11s} {n:>10,} lines  {out.stat().st_size / 1e6:8.1f} MB", flush=True)


def wiki_lines(folder):
    for path in sorted((TEXT / folder).rglob("wiki_*")):
        skip_title = False
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if DOC_OPEN.match(line):
                    skip_title = True
                    continue
                if line == "</doc>":
                    continue
                if skip_title:          # first line after <doc> is the title
                    skip_title = False
                    continue
                yield line


PAGE_TIMEOUT = 30   # seconds


def _extract_page(path):
    import trafilatura
    html = Path(path).read_text(encoding="utf-8", errors="replace")
    return trafilatura.extract(html, include_comments=False, include_tables=False, favor_precision=True)


def news_lines():
    """Article bodies in file order.

    trafilatura is run in worker processes because (a) one page in our crawl
    sends it into an endless loop, so every page gets a timeout, and (b) it
    slows down steadily inside a long-lived process (internal caches), so
    workers are recycled every 150 pages.  Pages that time out are skipped and
    listed in results/news_skipped.txt."""
    from multiprocessing import Pool, TimeoutError as MPTimeout
    files = [str(p) for p in sorted((ROOT / "raw" / "news").rglob("*.html"))]
    skipped, i, done = [], 0, 0
    while i < len(files):
        with Pool(6, maxtasksperchild=150) as pool:
            pending = [pool.apply_async(_extract_page, (f,)) for f in files[i:]]
            for k, res in enumerate(pending):
                try:
                    body = res.get(timeout=PAGE_TIMEOUT)
                except MPTimeout:
                    skipped.append(files[i + k])
                    i += k + 1          # restart the pool after the stuck page
                    break
                done += 1
                if body:
                    # trafilatura puts the headline as the first line - drop it (header)
                    yield from body.split("\n")[1:]
                if done % 500 == 0:
                    print(f"  news {done}/{len(files)}", flush=True)
            else:
                i = len(files)
    (ROOT / "results" / "news_skipped.txt").write_text(
        "".join(f + "\n" for f in skipped), encoding="utf-8")
    print(f"  news: {done} pages extracted, {len(skipped)} skipped after {PAGE_TIMEOUT}s timeout", flush=True)


def indiccorp_lines():
    for path in sorted((ROOT / "raw" / "indiccorp").glob("chunk_*.txt")):
        with open(path, "rb") as f:
            lines = f.read().split(b"\n")
        for raw in lines[1:-1]:     # first/last line may be cut mid-way
            yield raw.decode("utf-8", errors="strict").rstrip("\r")


if __name__ == "__main__":
    TEXT.mkdir(exist_ok=True)
    wanted = sys.argv[1:] or ["wikipedia", "wikisource", "news", "indiccorp"]
    if "wikipedia" in wanted:
        write_lines("wikipedia", wiki_lines("wiki_extract"))
    if "wikisource" in wanted:
        write_lines("wikisource", wiki_lines("wikisource_extract"))
    if "news" in wanted:
        write_lines("news", news_lines())
    if "indiccorp" in wanted:
        write_lines("indiccorp", indiccorp_lines())
    # merge with counts from earlier runs of other sources
    stats_path = ROOT / "results" / "to_text_stats.json"
    old = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}
    old = {k: v for k, v in old.items() if k.split(":")[0] not in wanted}
    old.update(STATS)
    stats_path.write_text(json.dumps(dict(sorted(old.items())), indent=1), encoding="utf-8")
    print("markup cleanup:", dict(STATS))
