"""Steps 4 & 5 - Type-token analysis and coverage analysis.

    python scripts/04_analyze.py raw      # text/<source>.txt , whitespace tokens
    python scripts/04_analyze.py clean    # clean/<source>.txt, Kannada word tokens

raw   : the naive definition the assignment starts with - a token is anything
        between whitespace.  Every token is also classified (pure Kannada,
        Kannada+punctuation, number, English, mixed script, ...) so we can SEE
        what is wrong with the data.
clean : a token is a run of Kannada letters only (punctuation split off,
        numbers / English / mixed tokens / orthographically invalid strings
        excluded - see 05_clean.py).

Outputs (results/<stage>/):
    freq_<source>.tsv   rank, type, frequency, cumulative coverage %
    summary.json        all numbers used by the report and the dashboard
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import kn

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]
COVERAGE_POINTS = [10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99]


def coverage_table(freqs_desc, total):
    """Types needed (most frequent first) to reach each coverage level."""
    out, cum, i = {}, 0, 0
    targets = iter(COVERAGE_POINTS)
    t = next(targets)
    for i, f in enumerate(freqs_desc, 1):
        cum += f
        while t is not None and cum * 100 >= t * total:
            out[str(t)] = i
            t = next(targets, None)
        if t is None:
            break
    return out


def coverage_curve(freqs_desc, total, n_points=120):
    """(types, coverage%) at log-spaced type counts - for plotting."""
    n = len(freqs_desc)
    marks = sorted({min(n, max(1, round(10 ** (k * math.log10(n) / n_points)))) for k in range(n_points + 1)})
    out, cum, j = [], 0, 0
    for i, f in enumerate(freqs_desc, 1):
        cum += f
        if i == marks[j]:
            out.append([i, round(100 * cum / total, 4)])
            j += 1
            if j == len(marks):
                break
    return out


def zipf_points(freqs_desc, n_points=150):
    n = len(freqs_desc)
    ranks = sorted({min(n, max(1, round(10 ** (k * math.log10(n) / n_points)))) for k in range(n_points + 1)})
    return [[r, freqs_desc[r - 1]] for r in ranks]


def zipf_slope(freqs_desc, lo=10, hi=10000):
    """Least-squares slope of log f vs log r over ranks lo..hi (Zipf exponent)."""
    hi = min(hi, len(freqs_desc))
    xs = [math.log10(r) for r in range(lo, hi + 1)]
    ys = [math.log10(freqs_desc[r - 1]) for r in range(lo, hi + 1)]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    return round(sxy / sxx, 4)


def summarize(counter, heaps=None, categories=None):
    items = counter.most_common()
    freqs = [f for _, f in items]
    total = sum(freqs)
    types = len(freqs)
    fof = Counter(freqs)
    s = {
        "tokens": total,
        "types": types,
        "ttr": round(types / total, 6),
        "hapax": fof[1],
        "hapax_pct_of_types": round(100 * fof[1] / types, 2),
        "dis_legomena": fof[2],
        "freq_of_freq": {str(k): fof[k] for k in range(1, 11)} | {">10": sum(v for k, v in fof.items() if k > 10)},
        "coverage": coverage_table(freqs, total),
        "coverage_curve": coverage_curve(freqs, total),
        "zipf": zipf_points(freqs),
        "zipf_slope_r10_10k": zipf_slope(freqs) if types > 10000 else None,
        "top100": [[w, f] for w, f in items[:100]],
    }
    if heaps:
        s["heaps"] = heaps
    if categories:
        s["categories"] = categories
    return s, items


def write_freq(path, items, total):
    cum = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("rank\ttype\tfrequency\tcumulative_coverage_pct\n")
        for r, (w, c) in enumerate(items, 1):
            cum += c
            f.write(f"{r}\t{w}\t{c}\t{100 * cum / total:.4f}\n")


def tokens_raw(line):
    return line.split()


def tokens_clean(line):
    return [t for t in kn.wordlike_tokens(line)
            if kn.RE_KN_WORD.match(t) and kn.is_valid_kannada(t)]


def main(stage):
    src_dir = ROOT / ("text" if stage == "raw" else "clean")
    out_dir = ROOT / "results" / stage
    out_dir.mkdir(parents=True, exist_ok=True)
    tokenize = tokens_raw if stage == "raw" else tokens_clean

    total = Counter()
    summary = {"stage": stage, "sources": {}}

    for src in SOURCES:
        path = src_dir / f"{src}.txt"
        if not path.exists():
            print(f"skip {src} (missing)")
            continue
        c = Counter()
        cats = {}          # category -> [tokens, Counter(types)]
        with open(path, encoding="utf-8") as f:
            for line in f:
                c.update(tokenize(line))
        if stage == "raw":
            for w, f_ in c.items():
                cat = kn.raw_token_class(w)
                rec = cats.setdefault(cat, [0, 0, []])
                rec[0] += f_
                rec[1] += 1
                rec[2].append((f_, w))
            for rec in cats.values():
                rec[2] = [w for _, w in sorted(rec[2], reverse=True)[:12]]
        s, items = summarize(c, categories=(
            {k: {"tokens": v[0], "types": v[1], "examples": v[2]} for k, v in cats.items()} if cats else None))
        s["lines"] = sum(1 for _ in open(path, encoding="utf-8"))
        s["bytes"] = path.stat().st_size
        summary["sources"][src] = s
        write_freq(out_dir / f"freq_{src}.tsv", items, s["tokens"])
        total.update(c)
        print(f"[{stage}] {src:11s} tokens={s['tokens']:>12,} types={s['types']:>10,} "
              f"hapax={s['hapax_pct_of_types']}%", flush=True)
        del c

    s, items = summarize(total)
    if stage == "raw":
        # category totals over the combined corpus (types counted on the merged vocabulary)
        cats = {}
        for w, f_ in items:
            cat = kn.raw_token_class(w)
            rec = cats.setdefault(cat, [0, 0, []])
            rec[0] += f_
            rec[1] += 1
            if len(rec[2]) < 15:
                rec[2].append(w)
        s["categories"] = {k: {"tokens": v[0], "types": v[1], "examples": v[2]} for k, v in cats.items()}
    s["heaps"] = heaps_curve(src_dir, tokenize)
    s["lines"] = sum(v["lines"] for v in summary["sources"].values())
    s["bytes"] = sum(v["bytes"] for v in summary["sources"].values())
    summary["total"] = s
    write_freq(out_dir / "freq_all.tsv", items, s["tokens"])
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{stage}] TOTAL       tokens={s['tokens']:>12,} types={s['types']:>10,} "
          f"hapax={s['hapax_pct_of_types']}%  coverage={s['coverage']}", flush=True)


def heaps_curve(src_dir, tokenize):
    """Vocabulary growth V(N) over a round-robin interleave of all sources,
    so the curve is not dominated by whichever source happens to come first."""
    files = [open(src_dir / f"{s}.txt", encoding="utf-8") for s in SOURCES if (src_dir / f"{s}.txt").exists()]
    seen, n, mark, pts = set(), 0, 1000, []
    live = list(files)
    while live:
        for fh in list(live):
            line = fh.readline()
            if not line:
                live.remove(fh)
                continue
            for t in tokenize(line):
                n += 1
                seen.add(t)
                if n >= mark:
                    pts.append([n, len(seen)])
                    mark = int(mark * 1.2) + 1
    pts.append([n, len(seen)])
    for fh in files:
        fh.close()
    return pts


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "raw")
