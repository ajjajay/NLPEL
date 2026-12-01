"""Step 10a - Bundle every result into the dashboard (web/index.html).

Reads results/*.json, trims them to what the page shows, and inlines the data
and web/observations.js into web/template.html, producing

  web/index.html      complete HTML document - works offline, double-click it
  web/artifact.html   the same page without the <html>/<head> wrapper, for
                      publishing as a hosted page
"""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]
LOOKUP_N = 10000


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def slim_summary(s, top=50):
    keep = ["tokens", "types", "ttr", "hapax", "hapax_pct_of_types", "dis_legomena",
            "freq_of_freq", "coverage", "lines", "bytes", "zipf_slope_r10_10k"]
    out = {k: s.get(k) for k in keep}
    out["top"] = s["top100"][:top]
    return out


def slim_stage(stage):
    s = load(f"{stage}/summary.json")
    t = s["total"]
    out = {"total": slim_summary(t, 100), "sources": {}}
    out["total"].update({"coverage_curve": t["coverage_curve"], "zipf": t["zipf"], "heaps": t["heaps"]})
    if "categories" in t:
        out["total"]["categories"] = t["categories"]
    for src, v in s["sources"].items():
        out["sources"][src] = slim_summary(v)
        out["sources"][src]["coverage_curve"] = v["coverage_curve"]
    return out


def hist_cap(h, cap):
    """Histogram {len: count} capped at `cap` (last bucket = cap+)."""
    out = [0] * (cap + 1)
    for k, v in h.items():
        out[min(int(k), cap)] += v
    return out


def slim_lengths():
    L = load("lengths.json")

    def one(d):
        r = {}
        for key, cap in [("sentence_length_words", 80), ("word_length_aksharas_tokens", 15),
                         ("word_length_codepoints_tokens", 30), ("word_length_aksharas_types", 15),
                         ("word_length_codepoints_types", 30)]:
            x = dict(d[key])
            x["hist"] = hist_cap(x["hist"], cap)
            r[key] = x
        return r

    out = {"sources": {s: one(v) for s, v in L["sources"].items()}, "total": one(L["total"])}
    for k in ("codepoints_per_akshara_types_mean", "longest_word_types", "very_long_sentences",
              "example_sentences_by_length"):
        out["total"][k] = L["total"][k]
    return out


def lookup_words():
    words = []
    with open(RES / "clean" / "freq_all.tsv", encoding="utf-8") as f:
        next(f)
        for i, line in enumerate(f):
            if i >= LOOKUP_N:
                break
            r, w, c, cum = line.rstrip("\n").split("\t")
            words.append([w, int(c), float(cum)])
    return words


# Spelling-variant pairs: (usual form, variant, what the difference is)
VARIANTS = [
    ("ಹಾಗೂ", "ಹಾಗು", "long vs short final vowel (ಹಾಗು is non-standard)"),
    ("ತಾಲ್ಲೂಕು", "ತಾಲೂಕು", "geminate vs single ಲ; both in use"),
    ("ಸರ್ಕಾರ", "ಸರಕಾರ", "publication house style; both accepted"),
    ("ಪೊಲೀಸ್", "ಪೋಲಿಸ್", "vowel length swapped (misspelling)"),
    ("ಕಾಂಗ್ರೆಸ್", "ಕಾಂಗ್ರೇಸ್", "short vs long e in a loanword"),
    ("ವಿಶ್ವವಿದ್ಯಾಲಯ", "ವಿಶ್ವವಿದ್ಯಾನಿಲಯ", "two accepted words for 'university'"),
]


def variant_counts():
    want = {w for a, b, _ in VARIANTS for w in (a, b)}
    found = {}
    with open(RES / "clean" / "freq_all.tsv", encoding="utf-8") as f:
        next(f)
        for line in f:
            _, w, c, _ = line.split("\t")
            if w in want:
                found[w] = int(c)
                if len(found) == len(want):
                    break
    return [[a, found.get(a, 0), b, found.get(b, 0), note] for a, b, note in VARIANTS]


TEMPLATE_LINE = ("ಗ್ರಾಮದಲ್ಲಿ ಆರ್ಥಿಕ "
                 "ವ್ಯವಸ್ಥೆ ಮಧ್ಯಮ "
                 "ತರಗತಿಯಲ್ಲಿದೆ.")


def hand_checks():
    """Tallies of the two manually judged samples (results/*_eval.tsv)."""
    from collections import Counter
    out = {}
    p = RES / "hapax_sample_eval.tsv"
    if p.exists():
        rows = [l.split("\t") for l in p.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
        out["hapax"] = {"n": len(rows), "by_category": dict(Counter(r[1] for r in rows))}
    p = RES / "segment_manual_eval.tsv"
    if p.exists():
        rows = [l.split("\t") for l in p.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
        out["segment"] = {"n": len(rows), "correct": sum(r[2] == "y" for r in rows),
                          "not_a_sentence": sum(r[2] == "n" and r[3].startswith("not_a_sentence") for r in rows),
                          "boundary_error": sum(r[2] == "n" and r[3].startswith("boundary_error") for r in rows)}
    return out


def template_line_count():
    """How many Wikipedia paragraphs contain one templated village-article sentence."""
    with open(ROOT / "text" / "wikipedia.txt", encoding="utf-8") as f:
        return {"sentence": TEMPLATE_LINE, "wikipedia_lines": sum(1 for line in f if TEMPLATE_LINE in line)}


def main():
    cs = load("clean_stats.json")
    for v in cs["sources"].values():
        v["examples"] = {k: ex[:3] for k, ex in v["examples"].items()}
        v["invalid_examples"] = v["invalid_examples"][:10]
    comp = load("splitter_comparison.json")
    comp["disagreements"] = comp["disagreements"][:12]
    data = {
        "generated": date.today().isoformat(),
        "raw": slim_stage("raw"),
        "clean": slim_stage("clean"),
        "cleaning": cs,
        "segmentation": {"stats": load("segment_stats.json"), "comparison": comp},
        "lengths": slim_lengths(),
        "lookup": lookup_words(),
        "variants": variant_counts(),
        "template_line": template_line_count(),
        "hand_checks": hand_checks(),
        "format_check": (RES / "format_check.txt").read_text(encoding="utf-8"),
        "sources_meta": json.loads((ROOT / "web" / "sources.json").read_text(encoding="utf-8")),
        "raw_bytes": sum(f.stat().st_size for f in (ROOT / "raw").rglob("*") if f.is_file()),
        "raw_files": sum(1 for f in (ROOT / "raw").rglob("*") if f.is_file() and not f.name.startswith("_")),
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    obs = (ROOT / "web" / "observations.js").read_text(encoding="utf-8")
    assert tpl.count("/*__DATA__*/null") == 1 and tpl.count("/*__OBSERVATIONS__*/") == 1
    frag = tpl.replace("/*__DATA__*/null", blob).replace("/*__OBSERVATIONS__*/", obs)
    (ROOT / "web" / "artifact.html").write_text(frag, encoding="utf-8", newline="\n")
    head = ('<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
    full = head + frag + "\n</html>\n"
    (ROOT / "web" / "index.html").write_text(full, encoding="utf-8", newline="\n")
    print(f"web/index.html written: {len(full.encode('utf-8')) / 1e6:.2f} MB "
          f"(data {len(blob.encode('utf-8')) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
