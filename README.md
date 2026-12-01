# Kannada Corpus: Phase 1

Construction and analysis of a cleaned Kannada text corpus: collection, conversion to
plain text, type–token and coverage analysis, cleaning, sentence segmentation, and
sentence/word length analysis.

- **Report:** `report/REPORT.md` (figures in `report/figures/`)
- **Dashboard:** open `web/index.html` in a browser (self-contained, works offline)

## Directory layout

| Path | Contents |
|---|---|
| `raw/` | Downloads exactly as received: Wikipedia and Wikisource dumps, news HTML, IndicCorp slices |
| `text/` | Plain UTF-8 text, one paragraph per line, one file per source |
| `clean/` | Normalized, repaired, filtered and de-duplicated text |
| `sentences/` | One sentence per line (`all.txt` plus one file per source) |
| `results/` | Frequency lists (`freq_*.tsv`), statistics (`*.json`), logs |
| `scripts/` | The pipeline, numbered in execution order |
| `report/` | Written report and figures |
| `web/` | Dashboard template, data bundle, and built page |

`raw/`, `text/`, `clean/` and `sentences/` are large (several GB) and are not intended for
version control.

## Requirements

- Python 3.10+
- A Unix shell with `file`, `iconv` and `dos2unix` (Git Bash or WSL on Windows)

```bash
python -m venv .venv
.venv/Scripts/pip install wikiextractor indic-nlp-library trafilatura beautifulsoup4 requests matplotlib regex
```

## Running the pipeline

Run from the project root. Set `PYTHONIOENCODING=utf-8` on Windows so Kannada prints correctly.

```bash
# 1  Collect
curl -L -o raw/wiki/knwiki.xml.bz2       https://dumps.wikimedia.org/knwiki/latest/knwiki-latest-pages-articles.xml.bz2
curl -L -o raw/wiki/knwikisource.xml.bz2 https://dumps.wikimedia.org/knwikisource/latest/knwikisource-latest-pages-articles.xml.bz2
python -m wikiextractor.WikiExtractor raw/wiki/knwiki.xml.bz2       -o text/wiki_extract       -b 50M -q
python -m wikiextractor.WikiExtractor raw/wiki/knwikisource.xml.bz2 -o text/wikisource_extract -b 50M -q
python scripts/01_scrape_news.py              # Kannada Prabha, ~35 min at 1 request/second
#   IndicCorp v2 slices: see "IndicCorp sampling" below

# 2-3  Convert and verify
python scripts/02_to_text.py
bash   scripts/03_check_format.sh

# 4-9  Analyse, clean, re-analyse, segment, measure
python scripts/04_analyze.py raw
python scripts/05_clean.py
python scripts/04_analyze.py clean
python scripts/06_segment.py
python scripts/06b_compare_splitters.py
python scripts/07_lengths.py
python scripts/08_plots.py

# 10  Dashboard and report
python scripts/09_build_web.py
python scripts/10_report.py
```

### IndicCorp sampling

The Kannada file of IndicCorp v2 is 19.6 GB. Eight 125 MB byte ranges, evenly spaced over the
file, were downloaded so that the sample covers the whole file rather than only its beginning:

```bash
S=19582655935; N=8; C=125000000
for i in $(seq 0 $((N-1))); do
  off=$(( (S - C) * i / (N-1) ))
  curl -sSL -r $off-$((off+C-1)) -o raw/indiccorp/chunk_$i.txt \
    https://huggingface.co/datasets/ai4bharat/IndicCorpV2/resolve/main/data/kn.txt
done
```

## Scripts

| Script | Assignment step | Purpose |
|---|---|---|
| `kn.py` | — | Shared Kannada utilities: character classes, normalization, tokenizer, akshara splitter, orthographic validity check |
| `01_scrape_news.py` | 3 | Sitemap-driven news scraper that honours robots.txt |
| `02_to_text.py` | 3 | Markup and header removal; one paragraph per line |
| `03_check_format.sh` | 3 | `file`, `iconv`, `dos2unix` verification |
| `04_analyze.py` | 4, 5 | Type–token, coverage, Zipf, Heaps; raw or clean stage |
| `05_clean.py` | 7 | Normalization, legacy-font repair, filtering, de-duplication |
| `06_segment.py` | 8 | Rule-based Kannada sentence segmentation |
| `06b_compare_splitters.py` | 8 | Comparison with the IndicNLP sentence splitter |
| `07_lengths.py` | 9 | Sentence-length and word-length statistics |
| `08_plots.py` | 9 | Report figures |
| `09_build_web.py` | 10 | Builds the dashboard |
| `10_report.py` | 10 | Fills the report template with the computed numbers |

## Definitions

- **Raw token:** a maximal run of non-whitespace characters.
- **Clean token (word):** a maximal run of Kannada letters and signs (U+0C80–U+0CE3,
  U+0CF1–U+0CF3) that is orthographically valid. Numbers, Latin-script words, mixed tokens
  (`2019ರ`) and punctuation are excluded from word statistics.
- **Akshara:** an orthographic syllable: a consonant cluster with its vowel sign, or an
  independent vowel, plus any anusvara or visarga (ಕ್ಷೇ, ತ್ರ, ಸಂ).
- **Coverage at p%:** the smallest number of most-frequent types whose frequencies sum to at
  least p% of all tokens.
