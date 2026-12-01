"""Step 8b - Compare our rule-based splitter with the IndicNLP library splitter.

A random sample of multi-sentence paragraphs (seeded, reproducible) is split
by both systems.  For every boundary where they disagree we record the word
in front of the full stop, so the report can show *which* rule causes the
difference (abbreviations, initials, ...).

Output: results/splitter_comparison.json
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

from indicnlp.tokenize import sentence_tokenize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
seg = __import__("06_segment")

SAMPLE_PER_SOURCE = 1500


def boundaries(para, sents):
    """Character offsets (in the whitespace-free paragraph) where sentences end."""
    pos, out = 0, set()
    for s in sents[:-1]:
        pos += len("".join(s.split()))
        out.add(pos)
    return out


def word_before(nospace_para, para, offset):
    # map offset in no-space string back to the word that ends there
    count = 0
    for i, ch in enumerate(para):
        if not ch.isspace():
            count += 1
            if count == offset:
                j = i
                while j > 0 and not para[j - 1].isspace():
                    j -= 1
                return para[j:i + 1]
    return ""


def main():
    rng = random.Random(7)
    res = {"per_source": {}, "disagreements": []}
    only_ours, only_indic = Counter(), Counter()
    for src in ["wikipedia", "wikisource", "news", "indiccorp"]:
        path = ROOT / "clean" / f"{src}.txt"
        if not path.exists():
            continue
        paras = [p.rstrip("\n") for p in open(path, encoding="utf-8") if p.count(".") >= 2]
        paras = rng.sample(paras, min(SAMPLE_PER_SOURCE, len(paras)))
        n_ours = n_indic = identical = 0
        for p in paras:
            ours = seg.split_paragraph(p, Counter())
            indic = [s.strip() for s in sentence_tokenize.sentence_split(p, lang="kn") if s.strip()]
            n_ours += len(ours)
            n_indic += len(indic)
            b1, b2 = boundaries(p, ours), boundaries(p, indic)
            if b1 == b2:
                identical += 1
                continue
            ns = "".join(p.split())
            for off in b1 - b2:
                only_ours[word_before(ns, p, off)] += 1
            for off in b2 - b1:
                only_indic[word_before(ns, p, off)] += 1
            if len(res["disagreements"]) < 40:
                res["disagreements"].append({"source": src, "paragraph": p[:600],
                                             "ours": ours, "indicnlp": indic})
        res["per_source"][src] = {"paragraphs": len(paras), "sentences_ours": n_ours,
                                  "sentences_indicnlp": n_indic,
                                  "identical_paragraph_pct": round(100 * identical / len(paras), 2)}
        print(src, res["per_source"][src], flush=True)
    res["split_only_by_ours_top"] = only_ours.most_common(40)
    res["split_only_by_indicnlp_top"] = only_indic.most_common(60)
    res["split_only_by_ours_total"] = sum(only_ours.values())
    res["split_only_by_indicnlp_total"] = sum(only_indic.values())
    (ROOT / "results" / "splitter_comparison.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("only ours:", res["split_only_by_ours_total"], only_ours.most_common(15))
    print("only indicnlp:", res["split_only_by_indicnlp_total"], only_indic.most_common(25))


if __name__ == "__main__":
    main()
