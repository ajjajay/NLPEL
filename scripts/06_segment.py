"""Step 8 - Sentence segmentation (one sentence per line).

Kannada ends sentences mostly with  .  ?  !   (the Devanagari danda । / ॥ is
used only in verse/shlokas).  "?" "!" "।" "॥" are always boundaries.  The full
stop is ambiguous, so a "." followed by whitespace is NOT a boundary when the
word in front of it is:

  chain       an abbreviation chain with an inner dot   ಕಿ.ಮೀ.  ಕ್ರಿ.ಶ.  ಸಿ.ಟಿ.  U.S.
  akshara1    a single akshara                          ಡಾ.  ಶ್ರೀ.  ಕೆ.  ಶೇ.  ರೂ.
  letter      a spelled-out English letter name          ಎಸ್.  ಆರ್.  ಎನ್.  ಎಚ್.
  abbrev      a listed abbreviation (see ABBREV)         ಉದಾ.  ಡಬ್ಲ್ಯು.  ಝಡ್.
  latin       a Latin initial / title                    K.  Dr.  Mr.  St.
  listnum     a 1-3 digit number (list item)             1.  ೨.

A missing space after a full stop between two Kannada words
(ರಾಜಧಾನಿಯಾಗಿತ್ತು.ಈ ನಗರ) is repaired and split, provided the word before the
dot is at least 3 aksharas long (so ಕಿ.ಮೀ is untouched).

Inputs : clean/<source>.txt         (one paragraph per line)
Outputs: sentences/<source>.txt     (one sentence per line)
         results/segment_stats.json
         results/segment_eval_sample.tsv   (random sentences for manual checking)
"""
import json
import random
from collections import Counter
from pathlib import Path

import regex as re

import kn

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]

TERM = r"[.?!।॥]"
CLOSERS = "\"'”’»)\\]"
# a run of terminators (or a verse number ॥೨॥), optional closing quotes/brackets,
# then whitespace or end of paragraph
BOUNDARY = re.compile(
    rf"(?:॥\s*[0-9೦-೯]+\s*॥|{TERM}+)[{CLOSERS}]*(?=\s|$)")
MISSING_SPACE = re.compile(rf"(?<=[{kn.KN_LETTER}])\.(?=[{kn.KN_LETTER}])")
OPENERS = re.compile(r"^[\"'“‘«(\[]+")
IVOWEL_START = re.compile("^[ಅ-ಔ]")

# Multi-akshara abbreviations that the single-akshara and letter-name rules do
# not catch, each counted in the corpus before being added:
#   ಡಬ್ಲ್ಯು. / ಡಬ್ಲ್ಯೂ. (W, 228x)   ಝಡ್. (Z, 21x)   ಉದಾ. (ಉದಾಹರಣೆ "e.g.", 265x)
# Candidates checked and rejected because they are also ordinary
# sentence-final words: ಜನ. ("people", 354x), ಆಗ. ("then", 122x); month
# abbreviations (ಸೆಪ್ಟೆಂ. etc.) occur 0-1 times and are not listed.
ABBREV = {
    "ಡಬ್ಲ್ಯು",   # ಡಬ್ಲ್ಯು  W (short u)
    "ಡಬ್ಲ್ಯೂ",   # ಡಬ್ಲ್ಯೂ  W (long u)
    "ಝಡ್",                           # ಝಡ್     Z
    "ಉದಾ",                           # ಉದಾ     e.g.
}
LATIN_TITLES = {"Dr", "Mr", "Mrs", "Ms", "St", "Prof", "Jr", "Sr", "No", "Vol", "pp", "vs", "etc", "Fig"}


KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")
TO_KN_DIGITS = str.maketrans("0123456789", "೦೧೨೩೪೫೬೭೮೯")
LIST_PRECEDER = set(".,;:!?)]–—-।॥")


def is_list_marker(para, word_start, sent_start, word):
    """A number followed by '.' is a list marker if it opens the sentence, follows
    punctuation, or its neighbour in the sequence (N-1 / N+1 followed by '.')
    occurs in the same paragraph."""
    before = para[sent_start:word_start].rstrip()
    if not before or before[-1] in LIST_PRECEDER:
        return True
    n = int(word.translate(KN_DIGITS))
    kannada = word != word.translate(KN_DIGITS)
    for m in (n - 1, n + 1):
        if m < 0:
            continue
        s = str(m).translate(TO_KN_DIGITS) if kannada else str(m)
        if re.search(rf"(?<!\S){s}\.(?=\s)", para):
            return True
    return False


def no_split_reason(para, dot_pos, sent_start):
    """Why the '.' at dot_pos should NOT end a sentence (None = it should)."""
    j = dot_pos
    while j > sent_start and not para[j - 1].isspace():
        j -= 1
    word = OPENERS.sub("", para[j:dot_pos])
    if not word:
        return None
    if "." in word:
        return "chain"
    if word in LATIN_TITLES or re.fullmatch(r"[A-Za-z]", word):
        return "latin"
    if word in ABBREV:
        return "abbrev"
    if kn.RE_KN_WORD.match(word):
        ak = kn.aksharas(word)
        if len(ak) == 1:
            return "akshara1"
        if len(ak) == 2 and IVOWEL_START.match(word) and ak[-1].endswith("್"):
            return "letter"
    # a 1-3 digit number is a list marker ("ಕಾರಣಗಳು: 1. ...", "ಇಲ್ಲ. 2. ...")
    # but can also end a verbless sentence ("ವಯಸ್ಸು ಕೇವಲ 16. ಆಗಿನ ...")
    if re.fullmatch(r"[0-9೦-೯]{1,3}", word) and is_list_marker(para, j, sent_start, word):
        return "listnum"
    return None


def split_paragraph(para, stats):
    # repair "word.word" only when the left word is >= 3 aksharas
    out, last = [], 0
    for m in MISSING_SPACE.finditer(para):
        j = m.start()
        k = j
        while k > 0 and not para[k - 1].isspace() and para[k - 1] != ".":
            k -= 1
        if len(kn.aksharas(para[k:j])) >= 3:
            out.append(para[last:j + 1] + " ")
            last = j + 1
            stats["missing_space_repaired"] += 1
    para = "".join(out) + para[last:]

    sents, start = [], 0
    for m in BOUNDARY.finditer(para):
        if m.group(0).rstrip(CLOSERS.replace("\\", "")) == ".":   # a single full stop
            reason = no_split_reason(para, m.start(), start)
            if reason:
                stats["suppressed_" + reason] += 1
                continue
        s = para[start:m.end()].strip()
        if s:
            sents.append(s)
        start = m.end()
    tail = para[start:].strip()
    if tail:
        sents.append(tail)
        stats["paragraph_end_without_terminator"] += 1
    return sents


def main():
    out_dir = ROOT / "sentences"
    out_dir.mkdir(exist_ok=True)
    all_stats = {}
    rng = random.Random(42)
    sample = []
    with open(out_dir / "all.txt", "w", encoding="utf-8", newline="\n") as f_all:
        for src in SOURCES:
            path = ROOT / "clean" / f"{src}.txt"
            if not path.exists():
                print(f"skip {src}")
                continue
            stats = Counter()
            per_para = Counter()
            reservoir = []
            with open(path, encoding="utf-8") as fin, \
                    open(out_dir / f"{src}.txt", "w", encoding="utf-8", newline="\n") as fout:
                for para in fin:
                    para = para.rstrip("\n")
                    stats["paragraphs"] += 1
                    sents = split_paragraph(para, stats)
                    # fragments without a single Kannada letter ("[87]", "*", a lone
                    # quote) are left-overs of splitting, not sentences
                    kept = [s for s in sents if kn.RE_KN_ANY.search(s)]
                    stats["dropped_no_kannada_fragment"] += len(sents) - len(kept)
                    sents = kept
                    per_para[min(len(sents), 20)] += 1
                    for s in sents:
                        stats["sentences"] += 1
                        fout.write(s + "\n")
                        f_all.write(s + "\n")
                        # reservoir sample of 60 sentences per source for manual checking
                        n = stats["sentences"]
                        if len(reservoir) < 60:
                            reservoir.append(s)
                        elif rng.random() < 60 / n:
                            reservoir[rng.randrange(60)] = s
            sample += [(src, s) for s in reservoir]
            stats_d = dict(stats)
            stats_d["sentences_per_paragraph"] = {str(k): v for k, v in sorted(per_para.items())}
            all_stats[src] = stats_d
            print(f"{src:11s} paragraphs={stats['paragraphs']:>9,} sentences={stats['sentences']:>10,} "
                  f"suppressed={ {k[11:]: v for k, v in stats.items() if k.startswith('suppressed_')} } "
                  f"missing_space={stats['missing_space_repaired']}", flush=True)
    (ROOT / "results" / "segment_stats.json").write_text(
        json.dumps(all_stats, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(ROOT / "results" / "segment_eval_sample.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("source\tsentence\tcorrect(y/n)\n")
        for src, s in sample:
            f.write(f"{src}\t{s}\t\n")


if __name__ == "__main__":
    main()
