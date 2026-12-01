"""Step 7 - Clean the corpus, based on what the raw analysis revealed.

Line-level pipeline (applied to text/<source>.txt -> clean/<source>.txt):

  1. normalize        NFC, drop zero-width chars (ZWJ/ZWNJ/...), unify spaces
  2. repair           ø -> ೃ (the one legacy-font error that is systematic:
                      ಸಂಸ್ಕøತ -> ಸಂಸ್ಕೃತ);  "||" -> ॥ ;  word-final "|" -> . after one akshara (ಡಾ|), else ।
  3. legacy_font      sentences that still contain Kannada glued to Latin-1 /
                      combining diacritics (e.g. e್ಞÁನ for ಜ್ಞಾನ) = text typed in
                      an old ASCII-based font (Nudi/Baraha) and converted badly.
                      Only the affected sentences are removed, not the paragraph.
  4. wiki_markup      leftover wikitext: headings (=..=), tables (|, !),
                      templates ({{ }}), links ([[ ]])
  5. too_short        fewer than MIN_KN_WORDS Kannada words (titles, captions,
                      list items, menu fragments)
  6. not_kannada      less than MIN_KN_RATIO of the word tokens are Kannada
                      (English paragraphs, tables of numbers, code)
  7. duplicate        exact duplicate of a line already kept (any source) -
                      removes boilerplate such as repeated news disclaimers

Lines are kept with their punctuation (needed for sentence segmentation).
At the *token* level, the clean analysis (04_analyze.py clean) counts only
valid Kannada words; numbers, English, mixed tokens and orthographically
invalid strings are tallied here so the report can say what was excluded.

Outputs: clean/<source>.txt, results/clean_stats.json
"""
import json
from collections import Counter
from pathlib import Path

import regex as re

import kn

ROOT = Path(__file__).resolve().parents[1]
ORDER = ["news", "wikipedia", "wikisource", "indiccorp"]   # dedup priority
MIN_KN_WORDS = 3
MIN_KN_RATIO = 0.6

# Latin-1 letters/symbols and combining diacritics seen inside badly converted
# legacy-font words:  ¤ ¥ ¨ ª ¸  U+00C0-U+024F  U+0300-U+036F
_LEG = r"\u00A4\u00A5\u00A8\u00AA\u00B8\u00C0-\u024F\u0300-\u036F"
# Kannada letters and such characters inside one unbroken run of letters/marks
# (e.g. ಗಾeóÁ, ಸಂಸ್ಕøತ, ಪೆÇಲೀಸ್).  Punctuation breaks the run, so correct
# foreign words next to Kannada (ಜರ್ಮನ್:Österreich) are not flagged.
LEGACY = re.compile(rf"[{kn.KN_LETTER}][\p{{L}}\p{{M}}]*?[{_LEG}]|[{_LEG}][\p{{L}}\p{{M}}]*?[{kn.KN_LETTER}]")
MARKUP = re.compile(r"^\s*[=|!{]|\{\{|\}\}|\[\[|\]\]|=\s*$|\|-")
FIX_O_STROKE = re.compile(rf"(?<=[{kn.KN_LETTER}])\u00F8")   # ø
DOUBLE_PIPE = re.compile(r"(\S*?)\|\s*\|")
WORD_PIPE = re.compile(rf"(\S+?)\|(?=\s|$)")
SENT_SPLIT = re.compile(r"(?<=[.?!\u0964\u0965])\s+")
RULES = ["legacy_font", "wiki_markup", "too_short", "not_kannada", "duplicate"]


def repair(line, counts):
    new = FIX_O_STROKE.sub("\u0CC3", line)
    if new != line:
        counts["o_stroke_to_vocalic_r"] += 1
    new2 = WORD_PIPE.sub(_pipe, DOUBLE_PIPE.sub(_double_pipe, new))
    if new2 != new:
        counts["pipe_repaired"] += 1
    return new2


def _is_abbrev(word):
    return bool(kn.RE_KN_WORD.match(word)) and len(kn.aksharas(word)) == 1


def _double_pipe(m):
    """'||' is a double danda (verse end, \u0c95\u0cb0\u0cc1 ||\u0ce8||) except right after a single
    akshara, where old text uses it as an abbreviation dot (\u0ca1\u0cbe|| = \u0ca1\u0cbe.)."""
    word = m.group(1)
    return word + ("." if _is_abbrev(word) else "\u0965")


def _pipe(m):
    """Word-final '|': after a single akshara it is an abbreviation dot written
    with a pipe (\u0ca1\u0cbe| \u0cb0\u0cc6| = \u0ca1\u0cbe. \u0cb0\u0cc6.), otherwise it is a danda (verse end)."""
    word = m.group(1)
    if not kn.RE_KN_WORD.match(word):
        return m.group(0)
    return word + ("." if _is_abbrev(word) else "\u0964")


def drop_legacy_sentences(line):
    """Remove only the sentences that contain legacy-font garbage."""
    if not LEGACY.search(line):
        return line, 0
    kept, lost = [], 0
    for sent in SENT_SPLIT.split(line):
        if LEGACY.search(sent):
            lost += len(sent.split())
        else:
            kept.append(sent)
    return " ".join(kept), lost


def classify_line(line, seen, src):
    """Return (rule, first_source); rule is None when the line is kept.
    `seen` maps the hash of every kept line to the source it was kept from,
    so cross-source duplicates (e.g. Wikipedia text inside IndicCorp) are counted."""
    if MARKUP.search(line):
        return "wiki_markup", None
    toks = kn.wordlike_tokens(line)
    n_kn = sum(1 for t in toks if kn.RE_KN_WORD.match(t))
    if n_kn < MIN_KN_WORDS:
        return "too_short", None
    if n_kn / len(toks) < MIN_KN_RATIO:
        return "not_kannada", None
    h = kn.line_hash(line)
    if h in seen:
        return "duplicate", seen[h]
    seen[h] = src
    return None, None


def main():
    out_dir = ROOT / "clean"
    out_dir.mkdir(exist_ok=True)
    seen = {}
    stats = {"params": {"min_kn_words": MIN_KN_WORDS, "min_kn_ratio": MIN_KN_RATIO,
                        "dedup_order": ORDER}, "sources": {}}
    for src in ORDER:
        path = ROOT / "text" / f"{src}.txt"
        if not path.exists():
            print(f"skip {src}")
            continue
        dropped = Counter()
        dropped_tok = Counter()
        examples = {r: [] for r in RULES}
        tok_classes = Counter()
        invalid_examples = Counter()
        changed_by_norm = 0
        repairs = Counter()
        legacy_sent_tokens = 0
        dup_of = Counter()      # duplicate lines by the source of their first copy
        n_in = n_out = 0
        with open(path, encoding="utf-8") as fin, \
                open(out_dir / f"{src}.txt", "w", encoding="utf-8", newline="\n") as fout:
            for raw in fin:
                n_in += 1
                raw = raw.rstrip("\n")
                line = kn.normalize(raw)
                if line != raw.strip():
                    changed_by_norm += 1
                line = repair(line, repairs)
                line, lost = drop_legacy_sentences(line)
                if lost:
                    legacy_sent_tokens += lost
                    if not line:
                        dropped["legacy_font"] += 1
                        dropped_tok["legacy_font"] += lost
                        continue
                    if len(examples["legacy_font"]) < 8 and len(raw) < 400:
                        examples["legacy_font"].append(raw)
                rule, first = classify_line(line, seen, src) if line else ("too_short", None)
                if rule:
                    dropped[rule] += 1
                    if first:
                        dup_of[first] += 1
                    dropped_tok[rule] += len(line.split())
                    if len(examples[rule]) < 8 and 20 < len(raw) < 300:
                        examples[rule].append(raw)
                    continue
                n_out += 1
                fout.write(line + "\n")
                for t in kn.wordlike_tokens(line):
                    c = kn.token_class(t)
                    if c == "kannada" and not kn.is_valid_kannada(t):
                        c = "kannada_invalid"
                        invalid_examples[t] += 1
                    tok_classes[c] += 1
        stats["sources"][src] = {
            "lines_in": n_in, "lines_out": n_out,
            "lines_changed_by_normalization": changed_by_norm,
            "lines_repaired": dict(repairs),
            "legacy_font_tokens_removed": legacy_sent_tokens,
            "dropped_lines": dict(dropped), "dropped_tokens": dict(dropped_tok),
            "duplicates_first_seen_in": dict(dup_of),
            "examples": examples,
            "token_classes_in_kept_lines": dict(tok_classes),
            "invalid_examples": invalid_examples.most_common(25),
        }
        print(f"{src:11s} in={n_in:>10,} out={n_out:>10,} dropped={dict(dropped)}", flush=True)
    (ROOT / "results" / "clean_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
