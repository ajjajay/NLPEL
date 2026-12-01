"""Step 9b - Figures for the report (PNG, report/figures/).

All numbers come from the JSON files in results/.  Matplotlib cannot shape
Kannada script correctly (conjuncts break), so the figures contain no Kannada
text; Kannada examples live in the report tables and the web dashboard.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# validated categorical order (blue, orange, aqua, yellow) + chart chrome
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]
LABEL = {"wikipedia": "Wikipedia", "wikisource": "Wikisource", "news": "Kannada Prabha",
         "indiccorp": "IndicCorp v2"}

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 12, "axes.titleweight": "semibold",
    "axes.titlecolor": INK, "axes.titlelocation": "left", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 150, "savefig.bbox": "tight",
    "lines.linewidth": 2, "lines.solid_capstyle": "round",
})
comma = FuncFormatter(lambda v, _: f"{v:,.0f}")
compact = FuncFormatter(lambda v, _: (f"{v/1e6:g}M" if v >= 1e6 else f"{v/1e3:g}K" if v >= 1e3 else f"{v:g}"))


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", OUT / name)


raw, clean = load("raw/summary.json"), load("clean/summary.json")
lengths = load("lengths.json")
cstats = load("clean_stats.json")

# 1 ─ what the raw whitespace tokens actually are
cats = sorted(raw["total"]["categories"].items(), key=lambda kv: kv[1]["tokens"])
fig, ax = plt.subplots(figsize=(7.5, 3.6))
vals = [100 * v["tokens"] / raw["total"]["tokens"] for _, v in cats]
ax.barh([k for k, _ in cats], vals, color=C[0], height=0.55)
for y, v in enumerate(vals):
    ax.text(v + 0.8, y, f"{v:.2f}%", va="center", color=INK, fontsize=9)
ax.set_xlim(0, 100)
ax.set_xlabel("Share of raw tokens (%)")
ax.grid(axis="y", visible=False)
ax.set_title("Raw corpus: what a whitespace token really is")
save(fig, "fig1_raw_token_categories.png")

# 2 ─ Zipf
fig, ax = plt.subplots(figsize=(6.5, 4.2))
for i, (lab, s) in enumerate([("Raw (whitespace tokens)", raw), ("Clean (Kannada words)", clean)]):
    r, f = zip(*s["total"]["zipf"])
    ax.loglog(r, f, color=C[i], label=f"{lab}, slope {s['total']['zipf_slope_r10_10k']}")
ax.set_xlabel("Rank (log)")
ax.set_ylabel("Frequency (log)")
ax.legend()
ax.set_title("Zipf plot: rank vs frequency")
save(fig, "fig2_zipf.png")

# 3 ─ coverage curve
fig, ax = plt.subplots(figsize=(6.5, 4.2))
for i, (lab, s) in enumerate([("Raw", raw), ("Clean", clean)]):
    x, y = zip(*s["total"]["coverage_curve"])
    ax.semilogx(x, y, color=C[i], label=lab)
for lvl in ("50", "90"):
    n = clean["total"]["coverage"][lvl]
    ax.plot([n], [int(lvl)], "o", color=C[1], ms=7, mec="white", mew=2, zorder=5)
    ax.annotate(f"{lvl}%: {n:,} types", (n, int(lvl)), textcoords="offset points",
                xytext=(-8, 8), ha="right", color=INK, fontsize=9)
ax.set_ylim(0, 100)
ax.set_xlabel("Number of most-frequent types (log)")
ax.set_ylabel("Corpus coverage (%)")
ax.xaxis.set_major_formatter(compact)
ax.legend(loc="lower right")
ax.set_title("Coverage: how many word types cover the text")
save(fig, "fig3_coverage.png")

# 4 ─ Heaps
fig, ax = plt.subplots(figsize=(6.5, 4.2))
for i, (lab, s) in enumerate([("Raw", raw), ("Clean", clean)]):
    x, y = zip(*s["total"]["heaps"])
    ax.plot(x, y, color=C[i], label=lab)
ax.xaxis.set_major_formatter(compact)
ax.yaxis.set_major_formatter(compact)
ax.set_xlabel("Tokens read")
ax.set_ylabel("Distinct types seen")
ax.legend()
ax.set_title("Heaps' law: vocabulary keeps growing")
save(fig, "fig4_heaps.png")

# 5 ─ sentence length per source
fig, ax = plt.subplots(figsize=(7.5, 4.2))
for i, src in enumerate(SOURCES):
    d = lengths["sources"].get(src)
    if not d:
        continue
    h = d["sentence_length_words"]["hist"]
    n = d["sentence_length_words"]["n"]
    xs = list(range(1, 61))
    ax.plot(xs, [100 * h.get(str(x), 0) / n for x in xs], color=C[i],
            label=f"{LABEL[src]} (mean {d['sentence_length_words']['mean']:.1f})")
ax.set_xlabel("Sentence length (words)")
ax.set_ylabel("Sentences (%)")
ax.set_xlim(1, 60)
ax.set_ylim(bottom=0)
ax.legend()
ax.set_title("Sentence length distribution by source")
save(fig, "fig5_sentence_length.png")

# 6 ─ word length: aksharas vs code points (token-weighted)
fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
for ax, key, lab, col in [(axes[0], "word_length_aksharas_tokens", "aksharas", C[0]),
                          (axes[1], "word_length_codepoints_tokens", "Unicode code points", C[1])]:
    d = lengths["total"][key]
    xs = list(range(1, 26 if "code" in key else 13))
    ys = [100 * d["hist"].get(str(x), 0) / d["n"] for x in xs]
    ax.bar(xs, ys, color=col, width=0.6)
    ax.set_xlabel(f"Word length ({lab})")
    ax.set_title(f"In {lab}: mean {d['mean']:.2f}, median {d['median']}", fontsize=11)
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("Word tokens (%)")
fig.suptitle("Word length in running text", x=0.06, y=1.04, ha="left", fontsize=12, fontweight="semibold", color=INK)
save(fig, "fig6_word_length.png")

# 7 ─ lines removed by each cleaning rule
rules = ["legacy_font", "wiki_markup", "too_short", "not_kannada", "duplicate"]
fig, ax = plt.subplots(figsize=(7.5, 3.8))
srcs = [s for s in SOURCES if s in cstats["sources"]]
w = 0.18
for i, src in enumerate(srcs):
    d = cstats["sources"][src]["dropped_lines"]
    xs = [k + (i - (len(srcs) - 1) / 2) * (w + 0.02) for k in range(len(rules))]
    ax.bar(xs, [d.get(r, 0) for r in rules], width=w, color=C[SOURCES.index(src)], label=LABEL[src])
ax.set_xticks(range(len(rules)), [r.replace("_", " ") for r in rules])
ax.yaxis.set_major_formatter(compact)
ax.set_ylabel("Lines removed")
ax.grid(axis="x", visible=False)
ax.legend()
ax.set_title("Cleaning: lines removed by each rule")
save(fig, "fig7_cleaning_rules.png")
