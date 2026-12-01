"""Step 9 - Sentence-length and word-length analysis.

Sentence length = number of word tokens in the sentence (Kannada words,
                  numbers and English words all count; punctuation does not).
Word length     = for every valid Kannada word token, measured two ways:
                    aksharas    - written syllables as a reader counts them
                                  (ಕ್ಷೇತ್ರ = ಕ್ಷೇ + ತ್ರ = 2)
                    code points - Unicode characters as a computer counts them
                                  (ಕ್ಷೇತ್ರ = ಕ ್ ಷ ೇ ತ ್ ರ = 7)
                  reported both per token (running text) and per type
                  (distinct vocabulary).

Inputs : sentences/<source>.txt
Outputs: results/lengths.json
"""
import json
import statistics
from collections import Counter
from pathlib import Path

import kn

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["wikipedia", "wikisource", "news", "indiccorp"]


def describe(hist: Counter):
    n = sum(hist.values())
    if n == 0:
        return {}
    keys = sorted(hist)
    mean = sum(k * v for k, v in hist.items()) / n
    var = sum(v * (k - mean) ** 2 for k, v in hist.items()) / n

    def pct(p):
        target, cum = p * n / 100, 0
        for k in keys:
            cum += hist[k]
            if cum >= target:
                return k
        return keys[-1]

    return {"n": n, "mean": round(mean, 3), "std": round(var ** 0.5, 3),
            "median": pct(50), "mode": max(hist, key=hist.get),
            "p5": pct(5), "p25": pct(25), "p75": pct(75), "p95": pct(95), "p99": pct(99),
            "min": keys[0], "max": keys[-1],
            "hist": {str(k): hist[k] for k in keys}}


def main():
    out = {"sources": {}}
    tot_sent, tot_ak_tok, tot_cp_tok = Counter(), Counter(), Counter()
    type_seen = {}
    longest, examples_by_len = [], {}
    for src in SOURCES:
        path = ROOT / "sentences" / f"{src}.txt"
        if not path.exists():
            continue
        sent_len, ak_tok, cp_tok = Counter(), Counter(), Counter()
        src_types = {}
        with open(path, encoding="utf-8") as f:
            for s in f:
                s = s.rstrip("\n")
                toks = kn.wordlike_tokens(s)
                n = len(toks)
                sent_len[n] += 1
                if n >= 150 and len(longest) < 400:
                    longest.append((n, src, s[:400]))
                if n in (1, 2, 5, 10, 15, 20, 30, 50) and len(examples_by_len.setdefault(str(n), [])) < 3:
                    examples_by_len[str(n)].append(s[:300])
                for t in toks:
                    if kn.RE_KN_WORD.match(t) and kn.is_valid_kannada(t):
                        a = len(kn.aksharas(t))
                        ak_tok[a] += 1
                        cp_tok[len(t)] += 1
                        if t not in src_types:
                            src_types[t] = a
        ak_type = Counter(src_types.values())
        cp_type = Counter(len(t) for t in src_types)
        out["sources"][src] = {
            "sentence_length_words": describe(sent_len),
            "word_length_aksharas_tokens": describe(ak_tok),
            "word_length_codepoints_tokens": describe(cp_tok),
            "word_length_aksharas_types": describe(ak_type),
            "word_length_codepoints_types": describe(cp_type),
        }
        tot_sent.update(sent_len)
        tot_ak_tok.update(ak_tok)
        tot_cp_tok.update(cp_tok)
        type_seen.update(src_types)
        print(f"{src:11s} sentences={sum(sent_len.values()):>10,} "
              f"mean_len={out['sources'][src]['sentence_length_words']['mean']:.2f} "
              f"word_ak={out['sources'][src]['word_length_aksharas_tokens']['mean']:.2f} "
              f"word_cp={out['sources'][src]['word_length_codepoints_tokens']['mean']:.2f}", flush=True)
        del src_types

    # longest word types overall (often compounds or run-together words)
    longest_words = sorted(type_seen, key=lambda w: -type_seen[w])[:40]
    # ratio code points / akshara per type
    ratio = statistics.fmean(len(w) / a for w, a in type_seen.items() if a)
    out["total"] = {
        "sentence_length_words": describe(tot_sent),
        "word_length_aksharas_tokens": describe(tot_ak_tok),
        "word_length_codepoints_tokens": describe(tot_cp_tok),
        "word_length_aksharas_types": describe(Counter(type_seen.values())),
        "word_length_codepoints_types": describe(Counter(len(t) for t in type_seen)),
        "codepoints_per_akshara_types_mean": round(ratio, 3),
        "longest_word_types": [[w, type_seen[w], len(w)] for w in longest_words],
        "very_long_sentences": [list(x) for x in sorted(longest, reverse=True)[:15]],
        "example_sentences_by_length": examples_by_len,
    }
    (ROOT / "results" / "lengths.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    t = out["total"]
    print("TOTAL sentence len", {k: t["sentence_length_words"][k] for k in ("n", "mean", "median", "mode", "p95", "max")})
    print("TOTAL word aksharas (tokens)", {k: t["word_length_aksharas_tokens"][k] for k in ("mean", "median", "mode", "max")})
    print("TOTAL word codepoints (tokens)", {k: t["word_length_codepoints_tokens"][k] for k in ("mean", "median", "mode", "max")})


if __name__ == "__main__":
    main()
