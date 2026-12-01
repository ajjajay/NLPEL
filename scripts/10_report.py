"""Step 10b - Write report/REPORT.md from the computed results.

Every number in the report is read from results/*.json at build time, so the
report cannot drift from the data.  Re-run after any change to the pipeline.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]
NAME = {"wikipedia": "Wikipedia", "wikisource": "Wikisource", "news": "Kannada Prabha", "indiccorp": "IndicCorp v2"}

# English glosses for frequent function words (shown next to the top-word table)
GLOSS = {
    "ಮತ್ತು": "and", "ಈ": "this (adj.)", "ಎಂದು": "quotative 'that'; saying", "ಒಂದು": "one / a",
    "ಅವರು": "he/she (hon.), they", "ಹಾಗೂ": "and, as well as", "ಇದು": "this, it", "ಆದರೆ": "but",
    "ಅವರ": "his/her (hon.), their", "ಮೇಲೆ": "on, upon, after", "ಅಥವಾ": "or", "ಎಂಬ": "called, named",
    "ಬಗ್ಗೆ": "about", "ಮೂಲಕ": "through, by means of", "ತಮ್ಮ": "their own (hon.)", "ನಂತರ": "after",
    "ಆ": "that (adj.)", "ತನ್ನ": "his/her own", "ಹೆಚ್ಚು": "more", "ನೀವು": "you (pl./hon.)", "ಕೆಲವು": "some",
    "ಎರಡು": "two", "ಯಾವುದೇ": "any", "ನಿಮ್ಮ": "your", "ಎಸ್": "letter S (initial)", "ಹೊಸ": "new",
    "ಮೊದಲ": "first", "ಮಾಡಿ": "do; having done", "ಅದು": "that, it", "ಮಾತ್ರ": "only", "ನಮ್ಮ": "our",
    "ಇದೆ": "is, exists", "ಕೆ": "letter K (initial)", "ಅನೇಕ": "many", "ಅನ್ನು": "accusative suffix, detached",
    "ಅದರ": "its", "ರಲ್ಲಿ": "locative suffix 'in', detached from a number", "ಕೂಡ": "also, even",
    "ಇದನ್ನು": "this (object)", "ಹೆಚ್ಚಿನ": "most, more", "ಈಗ": "now", "ಕೆಲಸ": "work", "ವಿರುದ್ಧ": "against",
    "ಇದರ": "of this", "ಸುಮಾರು": "about, approximately", "ಎಲ್ಲಾ": "all", "ರಾಜ್ಯ": "state",
    "ಬೆಂಗಳೂರು": "Bengaluru", "ಕೇಂದ್ರ": "centre, central (govt.)", "ಬಿ": "letter B (initial)",
    "ಮಾಡಲು": "to do", "ನಾನು": "I", "ಡಾ": "Dr. (abbreviation)", "ಸಹ": "also", "ವಿವಿಧ": "various",
    "ಸರ್ಕಾರ": "government", "ಕಾಂಗ್ರೆಸ್": "Congress (party)", "ಮೂರು": "three", "ಎಂದರು": "said (hon.)",
    "ಅವರಿಗೆ": "to him/her/them",
}


def load(p):
    return json.loads((RES / p).read_text(encoding="utf-8"))


def n(v):
    return f"{v:,}"


def pct(v, d=1):
    return f"{v:.{d}f}%"


def table(header, rows, align=None):
    align = align or ["l"] + ["r"] * (len(header) - 1)
    sep = ["---:" if a == "r" else "---" for a in align]
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    raw, clean = load("raw/summary.json"), load("clean/summary.json")
    cs, seg, cmp_ = load("clean_stats.json"), load("segment_stats.json"), load("splitter_comparison.json")
    L = load("lengths.json")
    meta = json.loads((ROOT / "web" / "sources.json").read_text(encoding="utf-8"))
    fmt = (RES / "format_check.txt").read_text(encoding="utf-8").strip()
    manual = RES / "segment_manual_eval.tsv"
    srcs = [s for s in SOURCES if s in clean["sources"]]
    R, C = raw["total"], clean["total"]
    Lt = L["total"]
    md = []
    w = md.append

    w("# Building and Analysing a Kannada Text Corpus\n")
    w("**NLP Experiential Learning Project, Phase 1**  \n**Language:** Kannada (ಕನ್ನಡ)  \n**Team members:** _(names)_\n")
    w("## Summary\n")
    w(f"We built a Kannada corpus of **{n(C['tokens'])} clean word tokens** ({n(C['types'])} distinct word types) in "
      f"**{n(Lt['sentence_length_words']['n'])} sentences**, from four sources: Kannada Wikipedia, Kannada Wikisource, "
      f"2,000 articles scraped from the Kannada Prabha news site, and a 1 GB sample of the IndicCorp v2 web-news corpus. "
      f"A first type–token analysis on whitespace tokens ({n(R['tokens'])} tokens, {n(R['types'])} types) exposed punctuation, "
      f"invisible Unicode characters, legacy-font corruption, markup, English text and duplicates. After cleaning, the "
      f"analyses were repeated; the text was then split into sentences with a Kannada-specific splitter and the "
      f"distributions of sentence and word lengths were measured.\n")
    w("Every figure in this report is produced by the scripts in `scripts/` and can be regenerated with them. "
      "An interactive version of all results is in `web/index.html`.\n")

    # 1 language and sources
    w("## 1. Language and sources\n")
    w("Kannada is a Dravidian language written in its own abugida script (Unicode block U+0C80–U+0CFF). "
      "It is agglutinative: case markers, postpositions and verb endings attach to the stem "
      "(ಮನೆ 'house', ಮನೆಯ 'of the house', ಮನೆಗೆ 'to the house', ಮನೆಯಲ್ಲಿ 'in the house'), so a single "
      "lemma appears in many surface forms. This property shapes almost every result below.\n")
    rows = []
    for s in srcs:
        m = meta[s]
        rows.append([f"**{m['label']}**", m["kind"], n(raw["sources"][s]["tokens"]), n(clean["sources"][s]["tokens"]),
                     pct(100 * clean["sources"][s]["tokens"] / C["tokens"])])
    rows.append(["**Total**", "", f"**{n(R['tokens'])}**", f"**{n(C['tokens'])}**", "100%"])
    w(table(["Source", "Kind", "Raw tokens", "Clean tokens", "Share"], rows, ["l", "l", "r", "r", "r"]) + "\n")
    for s in srcs:
        w(f"- **{meta[s]['label']}.** {meta[s]['how']} Licence: {meta[s]['licence']}.")
    w("")

    # 2 plain text
    w("## 2. Conversion to plain text\n")
    w("- **Wiki dumps** (compressed XML containing wikitext) were converted with WikiExtractor. Our script then removed the "
      "`<doc …>` wrappers and the title line that WikiExtractor places at the top of every article (a header, not running text).\n"
      "- **News pages** (HTML) were reduced to the article body with `trafilatura`, which discards menus, scripts, related-article "
      "lists and footers; the headline (first line) was dropped as a header.\n"
      "- **IndicCorp slices** were plain text already. Because a byte range can begin or end in the middle of a line, and even in "
      "the middle of a multi-byte UTF-8 character, the first and last line of each slice were discarded.\n")
    tts = RES / "to_text_stats.json"
    if tts.exists():
        t = json.loads(tts.read_text(encoding="utf-8"))
        ent = {s: t.get(f"{s}:lines_with_entities", 0) for s in srcs}
        tag = {s: t.get(f"{s}:lines_with_tags", 0) for s in srcs}
        w(f"- **Left-over HTML.** The extractors still left HTML entities (`&amp;`, `&lt;`, `&gt;`, `&#39;`) in "
          f"{n(sum(ent.values()))} lines and, once decoded, markup tags such as `<ref>`, `<chem>`, `<templatestyles/>` and "
          f"`<pages index=…/>` in {n(sum(tag.values()))} lines (" + ", ".join(f"{NAME[s]} {n(ent[s])}/{n(tag[s])}" for s in srcs) +
          " lines with entities/tags). Entities were decoded and tags with ASCII names removed; angle brackets around Kannada text "
          "(<ಮಂಕುತಿಮ್ಮನ ಕಗ್ಗ>) are used as quotation marks and were kept.\n")
    w("Every output file was checked with `file`; the script converts UTF-16 with `iconv` and CRLF line endings with "
      "`dos2unix` when needed and verifies that no carriage-return byte remains:\n")
    w("```\n" + fmt + "\n```\n")
    w("The raw news HTML used Windows (CRLF) line endings; all plain-text outputs use LF only (0 CR bytes), and all are valid UTF-8.\n")
    news_txt = ROOT / "text" / "news.txt"
    if news_txt.exists():
        from collections import Counter
        lines = [l.strip() for l in news_txt.read_text(encoding="utf-8").splitlines()]
        cnt = Counter(lines)
        boiler = [(l, c) for l, c in cnt.most_common() if c >= 1000]
        nb = sum(c for _, c in boiler)
        w(f"Even after article extraction, {len(boiler)} site-wide boilerplate lines (follow-us prompts and a comment disclaimer) appear in "
          f"almost every article, {n(nb)} of the {n(len(lines))} news lines ({pct(100 * nb / len(lines))}). Extraction tools remove page "
          "templates, not text that the site repeats inside the article body. The cleaning rules in Section 4 remove them: the English "
          "prompts as lines with no Kannada words, the Kannada disclaimer as a duplicate after its first occurrence.\n")

    # 3 raw analysis
    w("## 3. First pass: type–token analysis of the raw text\n")
    w(f"With a token defined as any run of non-space characters, the corpus has **{n(R['tokens'])} tokens** and "
      f"**{n(R['types'])} types** (type–token ratio {R['ttr']:.4f}). Classifying every type shows what these tokens are:\n")
    cats = sorted(R["categories"].items(), key=lambda kv: -kv[1]["tokens"])
    w(table(["Kind of token", "Tokens", "% tokens", "Types", "% types", "Most frequent examples"],
            [[k, n(v["tokens"]), pct(100 * v["tokens"] / R["tokens"], 2), n(v["types"]), pct(100 * v["types"] / R["types"], 2),
              " ".join(v["examples"][:6])] for k, v in cats], ["l", "r", "r", "r", "r", "l"]) + "\n")
    w("![Raw token categories](figures/fig1_raw_token_categories.png)\n")
    pk, zw = R["categories"].get("Kannada + punctuation", {}), R["categories"].get("Kannada with zero-width char", {})
    w("**Observations.**\n")
    w(f"1. {pct(100 * R['categories']['pure Kannada word']['tokens'] / R['tokens'])} of raw tokens are clean Kannada words, but they account "
      f"for only {pct(100 * R['categories']['pure Kannada word']['types'] / R['types'])} of the types. The rest of the type count is mostly "
      "noise: the same words with punctuation or invisible characters attached.")
    w(f"2. Punctuation glued to words (ಇದೆ. ಇದೆ, “ಇದೆ) creates {n(pk.get('types', 0))} extra types ({pct(100 * pk.get('types', 0) / R['types'])} of all types).")
    w(f"3. {n(zw.get('types', 0))} types contain a zero-width joiner or non-joiner (U+200D/U+200C). These characters only change how a conjunct is drawn "
      "(ಕಾಂಗ್ರೆಸ್‌ vs ಕಾಂಗ್ರೆಸ್), so they split one word into several types.")
    w("4. Words such as ಸಂಸ್ಕøತ (for ಸಂಸ್ಕೃತ) and e್ಞÁನ (for ಜ್ಞಾನ) contain Latin-1 letters. They come from text typed in older ASCII-based "
      "Kannada fonts (Nudi, Baraha) and converted to Unicode incorrectly.")
    w("5. Numbers appear in both European (2019) and Kannada (೨೦೧೯) digits, and are often fused with a case suffix (2019ರ, 2ನೇ, ಟಿ20).")
    w("6. English words, URLs and leftover wiki markup (=ಉಲ್ಲೇಖಗಳು=, table pipes) are present in small amounts.\n")

    # 4 cleaning
    w("## 4. Cleaning\n")
    w("Each step answers one of the observations above. All steps are in `scripts/05_clean.py`; shared Kannada utilities are in `scripts/kn.py`.\n")
    w("1. **Unicode normalization.** NFC composition (e.g. ಕ + ೆ + ೕ → ಕೇ), removal of zero-width characters, and all space variants mapped to one space.\n"
      "2. **Repairs.** `ø → ೃ` inside Kannada words (the one legacy-font error that is systematic); `||` → `॥` (verse end); a word-final `|` becomes "
      "`.` after a single akshara (ಡಾ| = ಡಾ.) and `।` otherwise.\n"
      "3. **Legacy-font sentences.** Sentences that still contain Kannada letters mixed with Latin-1 letters or combining diacritics are removed "
      "(only the sentence, not the whole paragraph).\n"
      "4. **Wiki markup.** Lines that start with `=`, `|`, `!` or `{`, or contain `{{ }}` / `[[ ]]`, are removed.\n"
      f"5. **Too short.** Lines with fewer than {cs['params']['min_kn_words']} Kannada words (titles, captions, menu items) are removed.\n"
      f"6. **Not Kannada.** Lines in which less than {int(100 * cs['params']['min_kn_ratio'])}% of the word tokens are Kannada are removed.\n"
      f"7. **Duplicates.** A line identical to one already kept (from any source, in the order {', '.join(NAME[s] for s in cs['params']['dedup_order'] if s in NAME)}) is removed.\n")
    w("For the word statistics, a token is a maximal run of Kannada letters and signs. Numbers, Latin-script words, mixed tokens such as 2019ರ, "
      "and strings that violate Kannada spelling rules (for example a vowel sign at the start of a word) are excluded from the counts but kept in the text.\n")
    rules = ["legacy_font", "wiki_markup", "too_short", "not_kannada", "duplicate"]
    rows = [[r.replace("_", " ")] + [n(cs["sources"][s]["dropped_lines"].get(r, 0)) for s in srcs] for r in rules]
    rows.append(["**lines kept**"] + [f"**{n(cs['sources'][s]['lines_out'])}** of {n(cs['sources'][s]['lines_in'])}" for s in srcs])
    rows.append(["legacy-font tokens removed"] + [n(cs["sources"][s].get("legacy_font_tokens_removed", 0)) for s in srcs])
    rows.append(["lines repaired (ø→ೃ)"] + [n(cs["sources"][s].get("lines_repaired", {}).get("o_stroke_to_vocalic_r", 0)) for s in srcs])
    w("Lines removed by each rule:\n")
    w(table(["Rule"] + [NAME[s] for s in srcs], rows) + "\n")
    w("![Lines removed by rule](figures/fig7_cleaning_rules.png)\n")
    ic = cs["sources"].get("indiccorp", {}).get("duplicates_first_seen_in", {})
    if ic:
        w(f"Duplicates in IndicCorp, by where the first copy was found: " +
          ", ".join(f"{NAME[k]} {n(v)}" for k, v in sorted(ic.items(), key=lambda kv: -kv[1])) +
          ". The public web crawl evidently contains text copied from the wikis, which would otherwise be counted twice.\n")
    w("**Before and after cleaning (whole corpus):**\n")
    ba = [["Tokens", n(R["tokens"]), n(C["tokens"])], ["Types", n(R["types"]), n(C["types"])],
          ["Type–token ratio", f"{R['ttr']:.4f}", f"{C['ttr']:.4f}"], ["Hapax legomena", n(R["hapax"]), n(C["hapax"])],
          ["Hapax as % of types", pct(R["hapax_pct_of_types"]), pct(C["hapax_pct_of_types"])],
          ["Types for 50% coverage", n(R["coverage"]["50"]), n(C["coverage"]["50"])],
          ["Types for 90% coverage", n(R["coverage"]["90"]), n(C["coverage"]["90"])]]
    w(table(["Measure", "Raw", "Clean"], ba) + "\n")

    # 5 type token clean
    w("## 5. Type–token analysis of the clean corpus\n")
    rows = [[NAME[s], n(clean["sources"][s]["tokens"]), n(clean["sources"][s]["types"]), f"{clean['sources'][s]['ttr']:.4f}",
             pct(clean["sources"][s]["hapax_pct_of_types"])] for s in srcs]
    rows.append(["**All**", f"**{n(C['tokens'])}**", f"**{n(C['types'])}**", f"{C['ttr']:.4f}", pct(C["hapax_pct_of_types"])])
    w(table(["Source", "Tokens (size)", "Types", "TTR", "Hapax % of types"], rows) + "\n")
    w("The type–token ratio is not comparable across sources of different size (it falls as the corpus grows), so the sources are "
      "compared through coverage below rather than through TTR.\n")
    w("The full frequency lists, sorted by decreasing frequency, are `results/clean/freq_all.tsv` and `results/clean/freq_<source>.tsv` "
      "(columns: rank, type, frequency, cumulative coverage). The 40 most frequent words:\n")
    rows = []
    cum = 0
    for i, (wd, f) in enumerate(C["top100"][:40], 1):
        cum += f
        rows.append([i, wd, GLOSS.get(wd, ""), n(f), pct(100 * f / C["tokens"], 2), pct(100 * cum / C["tokens"], 2)])
    w(table(["Rank", "Word", "Gloss", "Frequency", "%", "Cumulative %"], rows, ["r", "l", "l", "r", "r", "r"]) + "\n")
    w("The top of the list is function words (and, this, that, one, but, or), pronouns and postpositions, as expected. "
      "Two artifacts are visible: initials (ಎಸ್, ಕೆ, ಬಿ, ಡಾ) become frequent tokens once their full stops are split off, and case "
      "suffixes (ರಲ್ಲಿ 'in', ಅನ್ನು accusative) appear as separate words when they follow a number or an English word with a space or hyphen "
      "(1999 ರಲ್ಲಿ, COVID-19 ಅನ್ನು).\n")
    fof = C["freq_of_freq"]
    w(f"**Frequency of frequencies.** {n(fof['1'])} types ({pct(C['hapax_pct_of_types'])}) occur exactly once, {n(fof['2'])} twice, "
      f"{n(fof['3'])} three times, and only {n(fof['>10'])} types occur more than ten times.\n")
    hp = RES / "hapax_sample_eval.tsv"
    if hp.exists():
        from collections import Counter
        hr = [l.split("\t") for l in hp.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
        hc = Counter(r[1] for r in hr)
        valid = hc["inflected"] + hc["name"] + hc["loanword"] + hc["old_kannada"]
        w(f"Are the hapax legomena errors? We read a random sample of {len(hr)}: {valid} are valid words "
          f"({hc['inflected']} inflected or compound forms such as ಶತ್ರುಪಕ್ಷದಲ್ಲಿ 'in the enemy camp', {hc['name']} names, "
          f"{hc['loanword']} English loanwords such as ಅಲ್ಗೊರಿದಮ್ನ 'of the algorithm', {hc['old_kannada']} Old Kannada or Sanskrit forms), "
          f"{hc['error']} are errors (misspellings such as ದಾಖಲೆಳನ್ನು for ದಾಖಲೆಗಳನ್ನು, or two words run together), and {hc['unclear']} are unclear. "
          "Most rare types are therefore real words that are simply rare, which is what rich morphology predicts. "
          "The judgements are in `results/hapax_sample_eval.tsv`.\n")

    # variants
    w("**Spelling variants.** Some words are written in more than one way, and each form is counted as a separate type:\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("bw", ROOT / "scripts" / "09_build_web.py")
    bw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bw)
    rows = [[a, n(ca), b, n(cb), pct(100 * cb / max(1, ca + cb)), note] for a, ca, b, cb, note in bw.variant_counts()]
    w(table(["Form A", "Count", "Form B", "Count", "B share", "Difference"], rows, ["l", "r", "l", "r", "r", "l"]) + "\n")

    # 6 coverage
    w("## 6. Coverage analysis\n")
    w("Coverage at p% is the smallest number of most-frequent types whose occurrences add up to p% of all tokens.\n")
    levels = ["10", "20", "25", "30", "40", "50", "60", "70", "75", "80", "90", "95", "99"]
    cols = [("Raw, all", R), ("Clean, all", C)] + [(NAME[s], clean["sources"][s]) for s in srcs]
    rows = [[f"{l}%"] + [n(c[1]["coverage"][l]) for c in cols] for l in levels]
    rows.append(["all types"] + [n(c[1]["types"]) for c in cols])
    w(table(["Coverage"] + [c[0] for c in cols], rows) + "\n")
    w("![Coverage curve](figures/fig3_coverage.png)\n")
    top100 = sum(f for _, f in C["top100"])
    w("**Observations and inferences.**\n")
    w(f"1. The curve rises steeply and then flattens: {n(C['coverage']['50'])} types cover half of the corpus, but 90% needs "
      f"{n(C['coverage']['90'])} and 95% needs {n(C['coverage']['95'])}. The last 5% of tokens is spread over millions of rare types.")
    w(f"2. The 100 most frequent types cover {pct(100 * top100 / C['tokens'])} of the clean corpus. In the Oxford English Corpus the 100 most "
      "common words make up about half of all text; the difference reflects Kannada's agglutinative morphology, where one lemma is "
      "spread over many inflected forms.")
    w(f"3. Cleaning lowers the number of types needed for every coverage level (for 90%: {n(R['coverage']['90'])} → {n(C['coverage']['90'])}), "
      "because noise types no longer compete with real words.")
    c50 = sorted(srcs, key=lambda s: clean["sources"][s]["coverage"]["50"])
    parts = ", ".join(n(clean["sources"][s]["coverage"]["50"]) + " types in " + NAME[s] for s in c50)
    w(f"4. Per source, half of the text is covered by {parts}. "
      f"{NAME[c50[-1]]} has the most varied core vocabulary and {NAME[c50[0]]} the most repetitive one. (Coverage at 50% depends little on "
      "corpus size; higher levels grow with size and are not compared across sources.)")
    w("5. For phase 2 this means a closed word vocabulary of practical size (say 50,000–100,000 words) leaves a substantial share of running "
      "text out of vocabulary. Subword units (BPE, SentencePiece) or morphological segmentation are needed.\n")

    # 7 zipf heaps
    h = C["heaps"]
    a_, b_ = h[len(h) // 2], h[-1]
    import math
    beta = math.log(b_[1] / a_[1]) / math.log(b_[0] / a_[0])
    w("## 7. Zipf's law and Heaps' law\n")
    w(f"![Zipf plot](figures/fig2_zipf.png)\n\n![Heaps curve](figures/fig4_heaps.png)\n")
    w(f"- **Zipf.** On a log–log plot the rank–frequency curve is close to a straight line. The fitted slope between ranks 10 and 10,000 is "
      f"{R['zipf_slope_r10_10k']} for the raw text and {C['zipf_slope_r10_10k']} for the clean text, flatter than the −1 typical of English: "
      "probability mass is spread over more forms.")
    w(f"- **Heaps.** Vocabulary keeps growing with corpus size. Over the second half of the clean corpus V ∝ N^{beta:.2f}, so doubling "
      f"the corpus would still add about {round(100 * (2 ** beta - 1))}% more types. There is no sign of saturation at {n(h[-1][0])} tokens.\n")

    # 8 segmentation
    w("## 8. Sentence segmentation\n")
    w("Kannada ends sentences with `.`, `?` and `!`; the danda `।`/`॥` appears in verse and Sanskrit quotations. `?`, `!`, `।` and `॥` "
      "always end a sentence (a run such as `?!` or `...` counts once, and closing quotes or brackets stay with their sentence). "
      "A full stop followed by a space is **not** a boundary when the word before it is:\n")
    tot = lambda k: sum(seg[s].get(k, 0) for s in seg)
    rows = [["an abbreviation chain with an inner dot", "ಕಿ.ಮೀ.  ಕ್ರಿ.ಶ.  ಸಿ.ಟಿ.", n(tot("suppressed_chain"))],
            ["a single akshara", "ಡಾ.  ಶ್ರೀ.  ಕೆ.  ಶೇ.  ರೂ.", n(tot("suppressed_akshara1"))],
            ["an English letter name (vowel + dead consonant)", "ಎಸ್.  ಆರ್.  ಎನ್.  ಎಚ್.", n(tot("suppressed_letter"))],
            ["a listed abbreviation, each verified in the corpus", "ಉದಾ.  ಡಬ್ಲ್ಯು.  ಝಡ್.", n(tot("suppressed_abbrev"))],
            ["a Latin initial or title", "K.  Dr.  Mr.", n(tot("suppressed_latin"))],
            ["a list number (1–3 digits) opening the sentence, after punctuation, or next to N±1 in the paragraph", "1.  ೨.", n(tot("suppressed_listnum"))]]
    w(table(["Word before the full stop", "Examples", "Occurrences"], rows, ["l", "l", "r"]) + "\n")
    w(f"In addition, a full stop with no following space between two Kannada words (ರಾಜಧಾನಿಯಾಗಿತ್ತು.ಈ) was treated as a boundary and a space "
      f"inserted, when the word before the dot is at least three aksharas long (so ಕಿ.ಮೀ is untouched): {n(tot('missing_space_repaired'))} repairs. "
      f"Fragments without any Kannada letter (citation marks such as [87]) were dropped: {n(tot('dropped_no_kannada_fragment'))}.\n")
    w("Rules that were considered and rejected after checking the corpus: treating ಜನ. and ಆಗ. as month abbreviations (they are common "
      "sentence-final words, 'people' and 'then'), and treating units such as ಸೆಂಮೀ. and ಮಿಮೀ. as abbreviations (in encyclopedic text they "
      "very often end a verbless sentence: ಸರಾಸರಿ ಮಳೆ 254 ಸೆಂಮೀ.). A bare number is also allowed to end a sentence (ವಯಸ್ಸು ಕೇವಲ 16.) unless it looks like a list marker.\n")
    rows = [[NAME[s], n(seg[s]["paragraphs"]), n(seg[s]["sentences"]), f"{seg[s]['sentences'] / seg[s]['paragraphs']:.2f}"] for s in srcs]
    rows.append(["**All**", n(tot("paragraphs")), f"**{n(tot('sentences'))}**", f"{tot('sentences') / tot('paragraphs'):.2f}"])
    w(table(["Source", "Paragraphs (lines)", "Sentences", "Sentences per line"], rows) + "\n")
    w("The result is `sentences/all.txt` and one file per source, one sentence per line.\n")
    w("**Comparison with the IndicNLP library.** The same random paragraphs (1,500 per source, each containing at least two full stops) were "
      "split by our splitter and by `indicnlp.tokenize.sentence_tokenize.sentence_split(lang='kn')`.\n")
    rows = [[NAME[s], n(v["paragraphs"]), n(v["sentences_ours"]), n(v["sentences_indicnlp"]), pct(v["identical_paragraph_pct"])]
            for s, v in cmp_["per_source"].items()]
    w(table(["Source", "Paragraphs", "Sentences (ours)", "Sentences (IndicNLP)", "Identical split"], rows) + "\n")
    w(f"Boundaries produced only by IndicNLP: {n(cmp_['split_only_by_indicnlp_total'])}. The most frequent words before them are "
      + ", ".join(f"{wd} ({c})" for wd, c in cmp_["split_only_by_indicnlp_top"][:14])
      + ". These are abbreviations (ರೂ. rupees, ಶೇ. per cent, ಡಾ. doctor, ಸು. approximately, ಕಿ./ಮೀ. kilo/metre), so these splits are errors. "
      f"Boundaries produced only by our splitter: {n(cmp_['split_only_by_ours_total'])}; the most frequent words before them are "
      + ", ".join(f"{wd} ({c})" for wd, c in cmp_["split_only_by_ours_top"][:10] if any("ಀ" <= ch <= "೿" for ch in wd))
      + ". These are finite verbs (ದೂರದಲ್ಲಿದೆ 'is … away', ಮಾಡಿದರು 'did'), so these are real sentence ends that IndicNLP misses. In the "
      "cases we inspected it skips the boundary when the next sentence starts with an initial (ಮಾಡಿದರು. ಎಚ್. ನರಸಿಂಹಯ್ಯನವರು …) or a quotation "
      "mark, or when the sentence contains an abbreviation (೨೬೬ ಕಿ.ಮೀ. ದೂರದಲ್ಲಿದೆ. ಶಿವಮೊಗ್ಗ …).\n")
    if manual.exists():
        rows_m = [l.rstrip("\n").split("\t") for l in manual.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
        ok = sum(1 for r in rows_m if r[2].strip().lower() == "y")
        bad = [r for r in rows_m if r[2].strip().lower() == "n"]
        nas = [r for r in bad if r[3].startswith("not_a_sentence")]
        be = [r for r in bad if r[3].startswith("boundary_error")]
        per = {}
        for r in rows_m:
            per.setdefault(r[0], [0, 0])
            per[r[0]][0] += r[2].strip().lower() == "y"
            per[r[0]][1] += 1
        kinds = sorted({r[3].split(": ", 1)[1].replace("numbered ", "").replace(" with verse number", "") for r in nas})
        w(f"**Manual check.** {len(rows_m)} randomly sampled output sentences ({', '.join(f'{NAME[s]} {a}/{b}' for s, (a, b) in per.items())}) "
          f"were read and judged; **{ok} ({pct(100 * ok / len(rows_m))})** were exactly one complete sentence. Of the other {len(bad)}, "
          f"{len(nas)} are not sentences in the source at all ({', '.join(kinds)}), and {len(be)} "
          f"{'is a sentence' if len(be) == 1 else 'are sentences'} that the source text itself breaks across two lines. "
          "Every abbreviation and initial in the sample was handled correctly. The judgements are in "
          "`results/segment_manual_eval.tsv`.\n")

    # 9 lengths
    w("## 9. Sentence length and word length\n")
    w("Sentence length is the number of word tokens in a sentence (Kannada words, numbers and English words; punctuation excluded).\n")
    cols = [(NAME[s], L["sources"][s]["sentence_length_words"]) for s in srcs] + [("All", Lt["sentence_length_words"])]
    stat_rows = [("Sentences", "n", n), ("Mean", "mean", lambda v: f"{v:.2f}"), ("Std. dev.", "std", lambda v: f"{v:.2f}"),
                 ("Median", "median", n), ("Mode", "mode", n), ("5th percentile", "p5", n), ("95th percentile", "p95", n),
                 ("99th percentile", "p99", n), ("Maximum", "max", n)]
    w(table(["Words per sentence"] + [c[0] for c in cols], [[lab] + [f(c[1][k]) for c in cols] for lab, k, f in stat_rows]) + "\n")
    w("![Sentence length](figures/fig5_sentence_length.png)\n")
    by = sorted(srcs, key=lambda s: -L["sources"][s]["sentence_length_words"]["mean"])
    w(f"- The distribution is right-skewed: mode {Lt['sentence_length_words']['mode']} < median {Lt['sentence_length_words']['median']} < mean "
      f"{Lt['sentence_length_words']['mean']:.1f}. Most sentences are short, with a long tail.")
    w(f"- {NAME[by[0]]} has the longest sentences on average and {NAME[by[-1]]} the shortest."
      + (" In Wikisource, verse lines without a final full stop each become one 'sentence', which pulls its average down, while "
         "Old Kannada prose contributes some of the longest sentences in the corpus." if by[-1] == "wikisource" else ""))
    w("- The longest 'sentences' are not real sentences: an unpunctuated transcript of spoken dialect, lists of names separated by commas, "
      "and long periodic sentences of classical prose. Examples:")
    for k, s, t in Lt["very_long_sentences"][:3]:
        w(f"  - {k} words, {NAME[s]}: {t[:160]}…")
    w("")
    w("**Word length** is measured for every valid Kannada word token in two units:\n")
    w("- **aksharas**, the written syllables a reader counts (ಕ್ಷೇತ್ರ = ಕ್ಷೇ + ತ್ರ = 2);\n"
      "- **Unicode code points**, the characters a computer stores (ಕ್ಷೇತ್ರ = ಕ ್ ಷ ೇ ತ ್ ರ = 7).\n")
    wl = [("aksharas, running text", "word_length_aksharas_tokens"), ("code points, running text", "word_length_codepoints_tokens"),
          ("aksharas, vocabulary", "word_length_aksharas_types"), ("code points, vocabulary", "word_length_codepoints_types")]
    w(table(["Word length", "Mean", "Median", "Mode", "95th pct.", "Max"],
            [[lab, f"{Lt[k]['mean']:.2f}", Lt[k]["median"], Lt[k]["mode"], Lt[k]["p95"], Lt[k]["max"]] for lab, k in wl]) + "\n")
    w("![Word length](figures/fig6_word_length.png)\n")
    w(f"- One akshara takes {Lt['codepoints_per_akshara_types_mean']:.2f} code points on average, because consonant clusters and vowel signs are "
      "stored as separate characters. Any length limit or character-level model must therefore be defined on aksharas. Unicode's default "
      "grapheme clusters do not help: both Python's `regex` (`\\X`) and ICU (Unicode 16) split ಕ್ಷೇತ್ರ into ಕ್ | ಷೇ | ತ್ | ರ, so we wrote an "
      "akshara splitter (`kn.aksharas`).")
    w(f"- Words in running text (mean {Lt['word_length_aksharas_tokens']['mean']:.2f} aksharas) are shorter than words in the vocabulary "
      f"(mean {Lt['word_length_aksharas_types']['mean']:.2f}): short function words are frequent, long inflected forms are rare.")
    w("- The longest 'words' are sentences written without spaces, mostly in web news, e.g. "
      f"{Lt['longest_word_types'][0][0][:45]}… ({Lt['longest_word_types'][0][1]} aksharas). They are rare but would need a word segmenter.\n")

    # 10 conclusions
    w("## 10. Conclusions and next steps\n")
    w(f"1. The cleaned corpus ({n(C['tokens'])} tokens, {n(Lt['sentence_length_words']['n'])} sentences) is ready for phase 2: "
      "`sentences/all.txt` for language models and embeddings, and the frequency lists for vocabulary decisions.")
    w("2. Kannada's morphology dominates every statistic: a flat Zipf curve, a high share of hapax legomena, slow coverage growth, and "
      "unbounded vocabulary growth. Word-level models need subword tokenization or morphological analysis.")
    w("3. Real-world Kannada text needs Kannada-specific cleaning that generic tools miss: zero-width characters, legacy-font debris, "
      "pipe-as-danda, and abbreviation-aware sentence splitting.")
    w("4. Remaining limitations: spelling variants are not normalized; suffixes detached from numbers and English words are counted as "
      "words; the legacy-font filter removes rather than repairs most damaged sentences; sentence boundaries after units are ambiguous.\n")

    out = ROOT / "report" / "REPORT.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print("wrote", out, f"({len(md)} blocks)")


if __name__ == "__main__":
    main()
