# Building and Analysing a Kannada Text Corpus

**NLP Experiential Learning Project, Phase 1**  
**Language:** Kannada (ಕನ್ನಡ)  
**Team members:** _(names)_

## Summary

We built a Kannada corpus of **65,553,000 clean word tokens** (3,105,358 distinct word types) in **6,089,277 sentences**, from four sources: Kannada Wikipedia, Kannada Wikisource, 2,000 articles scraped from the Kannada Prabha news site, and a 1 GB sample of the IndicCorp v2 web-news corpus. A first type–token analysis on whitespace tokens (70,633,828 tokens, 5,396,067 types) exposed punctuation, invisible Unicode characters, legacy-font corruption, markup, English text and duplicates. After cleaning, the analyses were repeated; the text was then split into sentences with a Kannada-specific splitter and the distributions of sentence and word lengths were measured.

Every figure in this report is produced by the scripts in `scripts/` and can be regenerated with them. An interactive version of all results is in `web/index.html`.

## 1. Language and sources

Kannada is a Dravidian language written in its own abugida script (Unicode block U+0C80–U+0CFF). It is agglutinative: case markers, postpositions and verb endings attach to the stem (ಮನೆ 'house', ಮನೆಯ 'of the house', ಮನೆಗೆ 'to the house', ಮನೆಯಲ್ಲಿ 'in the house'), so a single lemma appears in many surface forms. This property shapes almost every result below.

| Source | Kind | Raw tokens | Clean tokens | Share |
| --- | --- | ---: | ---: | ---: |
| **Kannada Wikipedia** | Encyclopedia | 16,991,596 | 15,732,413 | 24.0% |
| **Kannada Wikisource** | Literature, encyclopedia volumes | 8,311,550 | 6,644,260 | 10.1% |
| **Kannada Prabha (scraped)** | Current news, 2026 | 606,369 | 437,394 | 0.7% |
| **IndicCorp v2 (Kannada)** | Web news crawl | 44,724,313 | 42,738,933 | 65.2% |
| **Total** |  | **70,633,828** | **65,553,000** | 100% |

- **Kannada Wikipedia.** Full article dump (knwiki-latest-pages-articles.xml.bz2, 116 MB compressed, dump of 2026-11-01). Wikitext converted to text with WikiExtractor 3.1. Licence: CC BY-SA 4.0.
- **Kannada Wikisource.** Full dump (knwikisource-latest-pages-articles.xml.bz2, 81 MB compressed, dump of 2026-11-01): poetry, vachanas, classics and the Mysore University encyclopedia. Converted with WikiExtractor 3.1. Licence: CC BY-SA 4.0 / public domain texts.
- **Kannada Prabha (scraped).** 2,000 articles found through the site's public sitemaps, downloaded on 2026-11-25 at one request per second (robots.txt allows all crawlers). Article body extracted from the HTML with trafilatura. Licence: Copyright of the publisher; used for academic analysis only, not redistributed.
- **IndicCorp v2 (Kannada).** AI4Bharat's Kannada file is 19.6 GB. We downloaded 8 evenly spaced 125 MB slices (1 GB in total) with HTTP range requests, so the sample spans the whole file. The first and last line of each slice were discarded because a byte range can cut a line in half. Licence: See the dataset card.

## 2. Conversion to plain text

- **Wiki dumps** (compressed XML containing wikitext) were converted with WikiExtractor. Our script then removed the `<doc …>` wrappers and the title line that WikiExtractor places at the top of every article (a header, not running text).
- **News pages** (HTML) were reduced to the article body with `trafilatura`, which discards menus, scripts, related-article lists and footers; the headline (first line) was dropped as a header.
- **IndicCorp slices** were plain text already. Because a byte range can begin or end in the middle of a line, and even in the middle of a multi-byte UTF-8 character, the first and last line of each slice were discarded.

- **Left-over HTML.** The extractors still left HTML entities (`&amp;`, `&lt;`, `&gt;`, `&#39;`) in 5,373 lines and, once decoded, markup tags such as `<ref>`, `<chem>`, `<templatestyles/>` and `<pages index=…/>` in 1,752 lines (Wikipedia 3,410/417, Wikisource 1,919/1,168, Kannada Prabha 0/0, IndicCorp v2 44/167 lines with entities/tags). Entities were decoded and tags with ASCII names removed; angle brackets around Kannada text (<ಮಂಕುತಿಮ್ಮನ ಕಗ್ಗ>) are used as quotation marks and were kept.

Every output file was checked with `file`; the script converts UTF-16 with `iconv` and CRLF line endings with `dos2unix` when needed and verifies that no carriage-return byte remains:

```
== Raw inputs (sample) ==
raw/indiccorp/chunk_0.txt: Unicode text, UTF-8 text, with very long lines (883)
raw/news/kannadaprabha/0020ca866027a2dba897a20ed21449ce.html: HTML document, Unicode text, UTF-8 text, with very long lines (41750), with CRLF line terminators
raw/news/kannadaprabha/002af9f3c3737249997b56f0b84b4b0d.html: HTML document, Unicode text, UTF-8 text, with very long lines (42050), with CRLF line terminators
raw/wiki/knwiki.xml.bz2: bzip2 compressed data, block size = 900k

== Plain-text outputs: before fixes ==
text/indiccorp.txt: Unicode text, UTF-8 text, with very long lines (883)
text/news.txt: Unicode text, UTF-8 text, with very long lines (980)
text/wikipedia.txt: Unicode text, UTF-8 text, with very long lines (805)
text/wikisource.txt: Unicode text, UTF-8 text, with very long lines (604)

== Fixes applied ==
none needed - all files already UTF-8 text with LF endings

== Final ==
text/indiccorp.txt: Unicode text, UTF-8 text, with very long lines (883)   lines=1716952   CR-bytes=0
text/news.txt: Unicode text, UTF-8 text, with very long lines (980)   lines=27162   CR-bytes=0
text/wikipedia.txt: Unicode text, UTF-8 text, with very long lines (805)   lines=568656   CR-bytes=0
text/wikisource.txt: Unicode text, UTF-8 text, with very long lines (604)   lines=295492   CR-bytes=0
```

The raw news HTML used Windows (CRLF) line endings; all plain-text outputs use LF only (0 CR bytes), and all are valid UTF-8.

Even after article extraction, 5 site-wide boilerplate lines (follow-us prompts and a comment disclaimer) appear in almost every article, 9,980 of the 27,162 news lines (36.7%). Extraction tools remove page templates, not text that the site repeats inside the article body. The cleaning rules in Section 4 remove them: the English prompts as lines with no Kannada words, the Kannada disclaimer as a duplicate after its first occurrence.

## 3. First pass: type–token analysis of the raw text

With a token defined as any run of non-space characters, the corpus has **70,633,828 tokens** and **5,396,067 types** (type–token ratio 0.0764). Classifying every type shows what these tokens are:

| Kind of token | Tokens | % tokens | Types | % types | Most frequent examples |
| --- | ---: | ---: | ---: | ---: | --- |
| pure Kannada word | 54,619,684 | 77.33% | 2,433,680 | 45.10% | ಮತ್ತು ಈ ಎಂದು ಹಾಗೂ ಒಂದು ಅವರು |
| Kannada + punctuation | 11,557,835 | 16.36% | 2,134,162 | 39.55% | ಎಂದರು. ಇದೆ. ಹೇಳಿದರು. ಆದರೆ, ತಿಳಿಸಿದರು. ಹೇಳಿದ್ದಾರೆ. |
| Kannada with zero-width char | 1,594,083 | 2.26% | 329,523 | 6.11% | ಕಾಂಗ್ರೆಸ್‌ ಪೊಲೀಸ್‌ ಕೋವಿಡ್‌ ವಿದ್ಯುತ್‌ ಆಫ್‌ ಬ್ಯಾಂಕ್‌ |
| number | 1,304,766 | 1.85% | 142,081 | 2.63% | 2 10 5 1 3 4 |
| mixed script (Kannada+Latin/digit) | 692,508 | 0.98% | 212,462 | 3.94% | 2ನೇ ಟಿ20 ಕೋವಿಡ್-19 3ನೇ 2019ರ 2018ರ |
| Latin/English | 469,911 | 0.67% | 117,627 | 2.18% | vachana saahitya Read and the KannadaPrabha |
| punctuation/symbol only | 343,561 | 0.49% | 1,823 | 0.03% | - : , | * – |
| other script | 44,617 | 0.06% | 21,461 | 0.40% | À ಸಂಸ್ಕøತ ಸಾಂಸ್ಕøತಿಕ ಸಂಸ್ಕøತಿಯ ಸಂಸ್ಕøತಿ É |
| url/email | 6,863 | 0.01% | 3,248 | 0.06% | kannadaprabha.com www.justkannada.in prajakiran.com masthmagaa.com: (www.justkannada.in): (www.vknews.com) |

![Raw token categories](figures/fig1_raw_token_categories.png)

**Observations.**

1. 77.3% of raw tokens are clean Kannada words, but they account for only 45.1% of the types. The rest of the type count is mostly noise: the same words with punctuation or invisible characters attached.
2. Punctuation glued to words (ಇದೆ. ಇದೆ, “ಇದೆ) creates 2,134,162 extra types (39.6% of all types).
3. 329,523 types contain a zero-width joiner or non-joiner (U+200D/U+200C). These characters only change how a conjunct is drawn (ಕಾಂಗ್ರೆಸ್‌ vs ಕಾಂಗ್ರೆಸ್), so they split one word into several types.
4. Words such as ಸಂಸ್ಕøತ (for ಸಂಸ್ಕೃತ) and e್ಞÁನ (for ಜ್ಞಾನ) contain Latin-1 letters. They come from text typed in older ASCII-based Kannada fonts (Nudi, Baraha) and converted to Unicode incorrectly.
5. Numbers appear in both European (2019) and Kannada (೨೦೧೯) digits, and are often fused with a case suffix (2019ರ, 2ನೇ, ಟಿ20).
6. English words, URLs and leftover wiki markup (=ಉಲ್ಲೇಖಗಳು=, table pipes) are present in small amounts.

## 4. Cleaning

Each step answers one of the observations above. All steps are in `scripts/05_clean.py`; shared Kannada utilities are in `scripts/kn.py`.

1. **Unicode normalization.** NFC composition (e.g. ಕ + ೆ + ೕ → ಕೇ), removal of zero-width characters, and all space variants mapped to one space.
2. **Repairs.** `ø → ೃ` inside Kannada words (the one legacy-font error that is systematic); `||` → `॥` (verse end); a word-final `|` becomes `.` after a single akshara (ಡಾ| = ಡಾ.) and `।` otherwise.
3. **Legacy-font sentences.** Sentences that still contain Kannada letters mixed with Latin-1 letters or combining diacritics are removed (only the sentence, not the whole paragraph).
4. **Wiki markup.** Lines that start with `=`, `|`, `!` or `{`, or contain `{{ }}` / `[[ ]]`, are removed.
5. **Too short.** Lines with fewer than 3 Kannada words (titles, captions, menu items) are removed.
6. **Not Kannada.** Lines in which less than 60% of the word tokens are Kannada are removed.
7. **Duplicates.** A line identical to one already kept (from any source, in the order Kannada Prabha, Wikipedia, Wikisource, IndicCorp v2) is removed.

For the word statistics, a token is a maximal run of Kannada letters and signs. Numbers, Latin-script words, mixed tokens such as 2019ರ, and strings that violate Kannada spelling rules (for example a vowel sign at the start of a word) are excluded from the counts but kept in the text.

Lines removed by each rule:

| Rule | Wikipedia | Wikisource | Kannada Prabha | IndicCorp v2 |
| --- | ---: | ---: | ---: | ---: |
| legacy font | 282 | 803 | 0 | 1,307 |
| wiki markup | 7,790 | 229 | 0 | 1,341 |
| too short | 140,123 | 78,135 | 8,392 | 50,405 |
| not kannada | 4,128 | 5,327 | 58 | 4,208 |
| duplicate | 31,538 | 37,748 | 2,054 | 26,635 |
| **lines kept** | **384,795** of 568,656 | **173,250** of 295,492 | **16,658** of 27,162 | **1,633,056** of 1,716,952 |
| legacy-font tokens removed | 24,971 | 137,572 | 0 | 110,514 |
| lines repaired (ø→ೃ) | 1,046 | 6,074 | 0 | 1,079 |

![Lines removed by rule](figures/fig7_cleaning_rules.png)

Duplicates in IndicCorp, by where the first copy was found: Wikipedia 25,870, IndicCorp v2 567, Wikisource 197, Kannada Prabha 1. The public web crawl evidently contains text copied from the wikis, which would otherwise be counted twice.

**Before and after cleaning (whole corpus):**

| Measure | Raw | Clean |
| --- | ---: | ---: |
| Tokens | 70,633,828 | 65,553,000 |
| Types | 5,396,067 | 3,105,358 |
| Type–token ratio | 0.0764 | 0.0474 |
| Hapax legomena | 3,437,892 | 1,865,042 |
| Hapax as % of types | 63.7% | 60.1% |
| Types for 50% coverage | 5,383 | 3,199 |
| Types for 90% coverage | 594,829 | 176,798 |

## 5. Type–token analysis of the clean corpus

| Source | Tokens (size) | Types | TTR | Hapax % of types |
| --- | ---: | ---: | ---: | ---: |
| Wikipedia | 15,732,413 | 1,385,355 | 0.0881 | 63.9% |
| Wikisource | 6,644,260 | 996,609 | 0.1500 | 66.5% |
| Kannada Prabha | 437,394 | 64,494 | 0.1475 | 54.4% |
| IndicCorp v2 | 42,738,933 | 1,724,438 | 0.0403 | 61.0% |
| **All** | **65,553,000** | **3,105,358** | 0.0474 | 60.1% |

The type–token ratio is not comparable across sources of different size (it falls as the corpus grows), so the sources are compared through coverage below rather than through TTR.

The full frequency lists, sorted by decreasing frequency, are `results/clean/freq_all.tsv` and `results/clean/freq_<source>.tsv` (columns: rank, type, frequency, cumulative coverage). The 40 most frequent words:

| Rank | Word | Gloss | Frequency | % | Cumulative % |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | ಮತ್ತು | and | 993,582 | 1.52% | 1.52% |
| 2 | ಈ | this (adj.) | 700,773 | 1.07% | 2.58% |
| 3 | ಎಂದು | quotative 'that'; saying | 535,546 | 0.82% | 3.40% |
| 4 | ಅವರು | he/she (hon.), they | 291,448 | 0.44% | 3.85% |
| 5 | ಒಂದು | one / a | 289,170 | 0.44% | 4.29% |
| 6 | ಹಾಗೂ | and, as well as | 284,677 | 0.43% | 4.72% |
| 7 | ಇದು | this, it | 199,862 | 0.30% | 5.03% |
| 8 | ಆದರೆ | but | 197,561 | 0.30% | 5.33% |
| 9 | ಅವರ | his/her (hon.), their | 187,730 | 0.29% | 5.61% |
| 10 | ಮೇಲೆ | on, upon, after | 172,640 | 0.26% | 5.88% |
| 11 | ಅಥವಾ | or | 169,774 | 0.26% | 6.14% |
| 12 | ಎಂಬ | called, named | 150,118 | 0.23% | 6.37% |
| 13 | ಬಗ್ಗೆ | about | 143,755 | 0.22% | 6.58% |
| 14 | ಮೂಲಕ | through, by means of | 136,947 | 0.21% | 6.79% |
| 15 | ತಮ್ಮ | their own (hon.) | 130,065 | 0.20% | 6.99% |
| 16 | ನಂತರ | after | 125,413 | 0.19% | 7.18% |
| 17 | ಆ | that (adj.) | 117,803 | 0.18% | 7.36% |
| 18 | ತನ್ನ | his/her own | 110,465 | 0.17% | 7.53% |
| 19 | ಹೆಚ್ಚು | more | 110,307 | 0.17% | 7.70% |
| 20 | ನೀವು | you (pl./hon.) | 92,617 | 0.14% | 7.84% |
| 21 | ಕೆಲವು | some | 89,950 | 0.14% | 7.98% |
| 22 | ಎರಡು | two | 87,831 | 0.13% | 8.11% |
| 23 | ಯಾವುದೇ | any | 81,930 | 0.12% | 8.24% |
| 24 | ನಿಮ್ಮ | your | 79,720 | 0.12% | 8.36% |
| 25 | ಎಸ್ | letter S (initial) | 78,997 | 0.12% | 8.48% |
| 26 | ಹೊಸ | new | 72,630 | 0.11% | 8.59% |
| 27 | ಮೊದಲ | first | 71,899 | 0.11% | 8.70% |
| 28 | ಮಾಡಿ | do; having done | 69,839 | 0.11% | 8.81% |
| 29 | ಅದು | that, it | 69,089 | 0.11% | 8.91% |
| 30 | ಮಾತ್ರ | only | 68,066 | 0.10% | 9.02% |
| 31 | ನಮ್ಮ | our | 67,893 | 0.10% | 9.12% |
| 32 | ಇದೆ | is, exists | 66,822 | 0.10% | 9.22% |
| 33 | ಕೆ | letter K (initial) | 66,781 | 0.10% | 9.32% |
| 34 | ಅನೇಕ | many | 66,190 | 0.10% | 9.42% |
| 35 | ಅನ್ನು | accusative suffix, detached | 64,712 | 0.10% | 9.52% |
| 36 | ಅದರ | its | 64,093 | 0.10% | 9.62% |
| 37 | ಕೂಡ | also, even | 63,075 | 0.10% | 9.72% |
| 38 | ರಲ್ಲಿ | locative suffix 'in', detached from a number | 62,999 | 0.10% | 9.81% |
| 39 | ಇದನ್ನು | this (object) | 61,621 | 0.09% | 9.91% |
| 40 | ಹೆಚ್ಚಿನ | most, more | 60,762 | 0.09% | 10.00% |

The top of the list is function words (and, this, that, one, but, or), pronouns and postpositions, as expected. Two artifacts are visible: initials (ಎಸ್, ಕೆ, ಬಿ, ಡಾ) become frequent tokens once their full stops are split off, and case suffixes (ರಲ್ಲಿ 'in', ಅನ್ನು accusative) appear as separate words when they follow a number or an English word with a space or hyphen (1999 ರಲ್ಲಿ, COVID-19 ಅನ್ನು).

**Frequency of frequencies.** 1,865,042 types (60.1%) occur exactly once, 457,939 twice, 181,961 three times, and only 267,138 types occur more than ten times.

Are the hapax legomena errors? We read a random sample of 60: 47 are valid words (25 inflected or compound forms such as ಶತ್ರುಪಕ್ಷದಲ್ಲಿ 'in the enemy camp', 13 names, 6 English loanwords such as ಅಲ್ಗೊರಿದಮ್ನ 'of the algorithm', 3 Old Kannada or Sanskrit forms), 6 are errors (misspellings such as ದಾಖಲೆಳನ್ನು for ದಾಖಲೆಗಳನ್ನು, or two words run together), and 7 are unclear. Most rare types are therefore real words that are simply rare, which is what rich morphology predicts. The judgements are in `results/hapax_sample_eval.tsv`.

**Spelling variants.** Some words are written in more than one way, and each form is counted as a separate type:

| Form A | Count | Form B | Count | B share | Difference |
| --- | ---: | --- | ---: | ---: | --- |
| ಹಾಗೂ | 284,677 | ಹಾಗು | 20,626 | 6.8% | long vs short final vowel (ಹಾಗು is non-standard) |
| ತಾಲ್ಲೂಕು | 11,283 | ತಾಲೂಕು | 11,598 | 50.7% | geminate vs single ಲ; both in use |
| ಸರ್ಕಾರ | 54,909 | ಸರಕಾರ | 18,139 | 24.8% | publication house style; both accepted |
| ಪೊಲೀಸ್ | 35,920 | ಪೋಲಿಸ್ | 1,399 | 3.7% | vowel length swapped (misspelling) |
| ಕಾಂಗ್ರೆಸ್ | 54,774 | ಕಾಂಗ್ರೇಸ್ | 566 | 1.0% | short vs long e in a loanword |
| ವಿಶ್ವವಿದ್ಯಾಲಯ | 4,964 | ವಿಶ್ವವಿದ್ಯಾನಿಲಯ | 1,328 | 21.1% | two accepted words for 'university' |

## 6. Coverage analysis

Coverage at p% is the smallest number of most-frequent types whose occurrences add up to p% of all tokens.

| Coverage | Raw, all | Clean, all | Wikipedia | Wikisource | Kannada Prabha | IndicCorp v2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10% | 50 | 41 | 22 | 43 | 15 | 41 |
| 20% | 273 | 204 | 160 | 240 | 92 | 182 |
| 25% | 496 | 356 | 318 | 450 | 168 | 302 |
| 30% | 849 | 587 | 567 | 813 | 277 | 475 |
| 40% | 2,228 | 1,430 | 1,551 | 2,165 | 641 | 1,099 |
| 50% | 5,383 | 3,199 | 3,720 | 5,285 | 1,341 | 2,349 |
| 60% | 12,712 | 6,958 | 8,403 | 12,717 | 2,690 | 4,900 |
| 70% | 32,389 | 15,649 | 19,567 | 32,435 | 5,292 | 10,484 |
| 75% | 55,524 | 24,594 | 31,351 | 54,329 | 7,485 | 15,868 |
| 80% | 103,835 | 41,217 | 53,289 | 95,663 | 10,789 | 25,288 |
| 90% | 594,829 | 176,798 | 220,373 | 333,220 | 25,096 | 90,828 |
| 95% | 1,911,276 | 616,801 | 598,735 | 664,396 | 42,625 | 277,236 |
| 99% | 4,689,729 | 2,449,828 | 1,228,031 | 930,167 | 60,121 | 1,297,049 |
| all types | 5,396,067 | 3,105,358 | 1,385,355 | 996,609 | 64,494 | 1,724,438 |

![Coverage curve](figures/fig3_coverage.png)

**Observations and inferences.**

1. The curve rises steeply and then flattens: 3,199 types cover half of the corpus, but 90% needs 176,798 and 95% needs 616,801. The last 5% of tokens is spread over millions of rare types.
2. The 100 most frequent types cover 14.7% of the clean corpus. In the Oxford English Corpus the 100 most common words make up about half of all text; the difference reflects Kannada's agglutinative morphology, where one lemma is spread over many inflected forms.
3. Cleaning lowers the number of types needed for every coverage level (for 90%: 594,829 → 176,798), because noise types no longer compete with real words.
4. Per source, half of the text is covered by 1,341 types in Kannada Prabha, 2,349 types in IndicCorp v2, 3,720 types in Wikipedia, 5,285 types in Wikisource. Wikisource has the most varied core vocabulary and Kannada Prabha the most repetitive one. (Coverage at 50% depends little on corpus size; higher levels grow with size and are not compared across sources.)
5. For phase 2 this means a closed word vocabulary of practical size (say 50,000–100,000 words) leaves a substantial share of running text out of vocabulary. Subword units (BPE, SentencePiece) or morphological segmentation are needed.

## 7. Zipf's law and Heaps' law

![Zipf plot](figures/fig2_zipf.png)

![Heaps curve](figures/fig4_heaps.png)

- **Zipf.** On a log–log plot the rank–frequency curve is close to a straight line. The fitted slope between ranks 10 and 10,000 is -0.8729 for the raw text and -0.8933 for the clean text, flatter than the −1 typical of English: probability mass is spread over more forms.
- **Heaps.** Vocabulary keeps growing with corpus size. Over the second half of the clean corpus V ∝ N^0.68, so doubling the corpus would still add about 61% more types. There is no sign of saturation at 65,553,000 tokens.

## 8. Sentence segmentation

Kannada ends sentences with `.`, `?` and `!`; the danda `।`/`॥` appears in verse and Sanskrit quotations. `?`, `!`, `।` and `॥` always end a sentence (a run such as `?!` or `...` counts once, and closing quotes or brackets stay with their sentence). A full stop followed by a space is **not** a boundary when the word before it is:

| Word before the full stop | Examples | Occurrences |
| --- | --- | ---: |
| an abbreviation chain with an inner dot | ಕಿ.ಮೀ.  ಕ್ರಿ.ಶ.  ಸಿ.ಟಿ. | 114,997 |
| a single akshara | ಡಾ.  ಶ್ರೀ.  ಕೆ.  ಶೇ.  ರೂ. | 143,466 |
| an English letter name (vowel + dead consonant) | ಎಸ್.  ಆರ್.  ಎನ್.  ಎಚ್. | 23,437 |
| a listed abbreviation, each verified in the corpus | ಉದಾ.  ಡಬ್ಲ್ಯು.  ಝಡ್. | 997 |
| a Latin initial or title | K.  Dr.  Mr. | 2,988 |
| a list number (1–3 digits) opening the sentence, after punctuation, or next to N±1 in the paragraph | 1.  ೨. | 26,299 |

In addition, a full stop with no following space between two Kannada words (ರಾಜಧಾನಿಯಾಗಿತ್ತು.ಈ) was treated as a boundary and a space inserted, when the word before the dot is at least three aksharas long (so ಕಿ.ಮೀ is untouched): 78,559 repairs. Fragments without any Kannada letter (citation marks such as [87]) were dropped: 16,622.

Rules that were considered and rejected after checking the corpus: treating ಜನ. and ಆಗ. as month abbreviations (they are common sentence-final words, 'people' and 'then'), and treating units such as ಸೆಂಮೀ. and ಮಿಮೀ. as abbreviations (in encyclopedic text they very often end a verbless sentence: ಸರಾಸರಿ ಮಳೆ 254 ಸೆಂಮೀ.). A bare number is also allowed to end a sentence (ವಯಸ್ಸು ಕೇವಲ 16.) unless it looks like a list marker.

| Source | Paragraphs (lines) | Sentences | Sentences per line |
| --- | ---: | ---: | ---: |
| Wikipedia | 384,795 | 1,360,680 | 3.54 |
| Wikisource | 173,250 | 732,283 | 4.23 |
| Kannada Prabha | 16,658 | 36,247 | 2.18 |
| IndicCorp v2 | 1,633,056 | 3,960,067 | 2.42 |
| **All** | 2,207,759 | **6,089,277** | 2.76 |

The result is `sentences/all.txt` and one file per source, one sentence per line.

**Comparison with the IndicNLP library.** The same random paragraphs (1,500 per source, each containing at least two full stops) were split by our splitter and by `indicnlp.tokenize.sentence_tokenize.sentence_split(lang='kn')`.

| Source | Paragraphs | Sentences (ours) | Sentences (IndicNLP) | Identical split |
| --- | ---: | ---: | ---: | ---: |
| Wikipedia | 1,500 | 6,935 | 7,074 | 84.5% |
| Wikisource | 1,500 | 10,011 | 9,940 | 80.3% |
| Kannada Prabha | 1,500 | 4,170 | 4,311 | 90.5% |
| IndicCorp v2 | 1,500 | 5,308 | 5,525 | 81.9% |

Boundaries produced only by IndicNLP: 1,448. The most frequent words before them are ರೂ. (137), ಶೇ. (120), ಡಾ. (86), ಸು. (27), ಎಂ. (26), ಕಿ. (14), ಮೀ. (14), ಕ್ರಿ. (13), ಸೆಂ. (12), ಅ (12), ಕ (10), ಬ (9), ಮಿ. (9), (ಸು. (9). These are abbreviations (ರೂ. rupees, ಶೇ. per cent, ಡಾ. doctor, ಸು. approximately, ಕಿ./ಮೀ. kilo/metre), so these splits are errors. Boundaries produced only by our splitter: 1,022; the most frequent words before them are ಇಲ್ಲ. (6), ನೀಡಿದರು. (5), ಇದೆ. (5), ಬಂತು. (4), ಮಾಡಲಾಗಿದೆ. (4), ಬಂದಿದೆ. (4), ಮಾಡಿದ್ದಾರೆ. (4), ಮಾತು. (4), ಹೌದು. (4). These are finite verbs (ದೂರದಲ್ಲಿದೆ 'is … away', ಮಾಡಿದರು 'did'), so these are real sentence ends that IndicNLP misses. In the cases we inspected it skips the boundary when the next sentence starts with an initial (ಮಾಡಿದರು. ಎಚ್. ನರಸಿಂಹಯ್ಯನವರು …) or a quotation mark, or when the sentence contains an abbreviation (೨೬೬ ಕಿ.ಮೀ. ದೂರದಲ್ಲಿದೆ. ಶಿವಮೊಗ್ಗ …).

**Manual check.** 100 randomly sampled output sentences (Wikipedia 23/25, Wikisource 18/25, Kannada Prabha 25/25, IndicCorp v2 22/25) were read and judged; **88 (88.0%)** were exactly one complete sentence. Of the other 12, 11 are not sentences in the source at all (dictionary entry, flattened table row, headline, section heading, verse line, web navigation text run together), and 1 is a sentence that the source text itself breaks across two lines. Every abbreviation and initial in the sample was handled correctly. The judgements are in `results/segment_manual_eval.tsv`.

## 9. Sentence length and word length

Sentence length is the number of word tokens in a sentence (Kannada words, numbers and English words; punctuation excluded).

| Words per sentence | Wikipedia | Wikisource | Kannada Prabha | IndicCorp v2 | All |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sentences | 1,360,680 | 732,283 | 36,247 | 3,960,067 | 6,089,277 |
| Mean | 12.12 | 9.41 | 12.55 | 11.13 | 11.16 |
| Std. dev. | 7.60 | 6.87 | 6.68 | 7.35 | 7.39 |
| Median | 10 | 8 | 11 | 9 | 9 |
| Mode | 8 | 5 | 9 | 7 | 7 |
| 5th percentile | 4 | 3 | 4 | 3 | 3 |
| 95th percentile | 26 | 21 | 25 | 24 | 24 |
| 99th percentile | 37 | 33 | 33 | 36 | 36 |
| Maximum | 1,073 | 648 | 70 | 513 | 1,073 |

![Sentence length](figures/fig5_sentence_length.png)

- The distribution is right-skewed: mode 7 < median 9 < mean 11.2. Most sentences are short, with a long tail.
- Kannada Prabha has the longest sentences on average and Wikisource the shortest. In Wikisource, verse lines without a final full stop each become one 'sentence', which pulls its average down, while Old Kannada prose contributes some of the longest sentences in the corpus.
- The longest 'sentences' are not real sentences: an unpunctuated transcript of spoken dialect, lists of names separated by commas, and long periodic sentences of classical prose. Examples:
  - 1073 words, Wikipedia: ತೂರುರುರೂರು ತೂರುತುರೂರು ತು ಅರೆರೆರೆರೆ ಕ್ಷಮ್ಸಿ ನಿಮ್ಕಡೆ ಗಮನ ಹರಿಲಿಲ್ಲ ಅಂದ್ರೆ ನಿಮ್ಮ ರೇಡಿಯೋ ಟ್ರಾನ್ಸಿಸ್ಟ್ರು ಆನ್ ಆಗಿರ್ಬೋದು ಅಂತ ಯೋಚ್ನೇನೆ ಬರ್ಲಿಲ್ಲ ನೋಡಿ ಅದಕ್ಕೆ ನನ್ ಪಾಡಿಗೆ ಲಲ…
  - 648 words, Wikisource: ನವನಾಳಂಗಳ ಬಲಿದು ಶಿವಧ್ಯಾನದಲ್ಲಿ ಕುಳ್ಳಿರ್ದು ಭಾವದ ದೃಕ್ಕಿನಿಂದ ನವಲಿಂಗಗಳ ನೋಡಿ ಪೂಜಿಸಿ ಕದಡುವ ಭೇದವೆಂತೆಂದೊಡೆ: ಆಧಾರಚಕ್ರವೆಂಬ ರಂಗಮಂಟಪದಲ್ಲಿ ಮೂರ್ತಿಗೊಂಡಿರ್ದ ಆಚಾರಲಿಂಗಕ್ಕೆ ಶಿವಾನಂದ …
  - 616 words, Wikisource: ಮತ್ತಂ ಕೊಂತಂಗಳಿಂದಮಿಟ್ಟಗಳಿಂದಂ ಕುತ್ತಿಸಿಱಂದಂ ಕರುಳ್ಮಾಲೆಗಳ್ ನೆಲದೊಳ್ ಸುರಿಯೆ ಕುತ್ತುವುದುಂ ಮುಟ್ಟಗೆಗಳೊಳಿಟ್ಟು ತೆಗಪುವುದುಂ ಕರಗಸಂಗಳಿಂದಂ ಮರನಂ ಪೋೞ್ವಂತೆ ಕೆಯ್ಯಂ ಕಾಲನಗಲ್ಚಿ ಪಿಡಿದಡಸಿ…

**Word length** is measured for every valid Kannada word token in two units:

- **aksharas**, the written syllables a reader counts (ಕ್ಷೇತ್ರ = ಕ್ಷೇ + ತ್ರ = 2);
- **Unicode code points**, the characters a computer stores (ಕ್ಷೇತ್ರ = ಕ ್ ಷ ೇ ತ ್ ರ = 7).

| Word length | Mean | Median | Mode | 95th pct. | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| aksharas, running text | 3.68 | 3 | 3 | 7 | 92 |
| code points, running text | 7.16 | 6 | 4 | 14 | 328 |
| aksharas, vocabulary | 5.53 | 5 | 5 | 9 | 92 |
| code points, vocabulary | 11.31 | 11 | 10 | 18 | 328 |

![Word length](figures/fig6_word_length.png)

- One akshara takes 2.09 code points on average, because consonant clusters and vowel signs are stored as separate characters. Any length limit or character-level model must therefore be defined on aksharas. Unicode's default grapheme clusters do not help: both Python's `regex` (`\X`) and ICU (Unicode 16) split ಕ್ಷೇತ್ರ into ಕ್ | ಷೇ | ತ್ | ರ, so we wrote an akshara splitter (`kn.aksharas`).
- Words in running text (mean 3.68 aksharas) are shorter than words in the vocabulary (mean 5.53): short function words are frequent, long inflected forms are rare.
- The longest 'words' are sentences written without spaces, mostly in web news, e.g. ಅರಬ್ಗಣರಾಜ್ಯದಲ್ಲಿಉದ್ಯೋಗಅರಸಿಬರುವಭಾರತೀಯರುವಿಸಿಟ್ವ… (92 aksharas). They are rare but would need a word segmenter.

## 10. Conclusions and next steps

1. The cleaned corpus (65,553,000 tokens, 6,089,277 sentences) is ready for phase 2: `sentences/all.txt` for language models and embeddings, and the frequency lists for vocabulary decisions.
2. Kannada's morphology dominates every statistic: a flat Zipf curve, a high share of hapax legomena, slow coverage growth, and unbounded vocabulary growth. Word-level models need subword tokenization or morphological analysis.
3. Real-world Kannada text needs Kannada-specific cleaning that generic tools miss: zero-width characters, legacy-font debris, pipe-as-danda, and abbreviation-aware sentence splitting.
4. Remaining limitations: spelling variants are not normalized; suffixes detached from numbers and English words are counted as words; the legacy-font filter removes rather than repairs most damaged sentences; sentence boundaries after units are ambiguous.

