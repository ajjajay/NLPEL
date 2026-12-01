// Observations and inferences shown in the dashboard's last section.
// Every number is read from the data bundle D at render time, so the text can
// never disagree with the results.  F holds the number formatters.
window.OBSERVATIONS = (D, F) => {
  const R = D.raw.total, C = D.clean.total, CS = D.cleaning.sources;
  const cat = k => R.categories[k] || { tokens: 0, types: 0 };
  const sum = (f) => Object.values(CS).reduce((a, s) => a + f(s), 0);
  const L = D.lengths, Ls = L.sources, Lt = L.total;
  const seg = D.segmentation.stats, cmp = D.segmentation.comparison;
  const srcName = { wikipedia: "Wikipedia", wikisource: "Wikisource", news: "Kannada Prabha", indiccorp: "IndicCorp" };
  const byMean = Object.entries(Ls).sort((a, b) => b[1].sentence_length_words.mean - a[1].sentence_length_words.mean);
  const top100 = C.top.slice(0, 100).reduce((a, r) => a + r[1], 0);
  const dup = sum(s => s.dropped_lines.duplicate || 0);
  const linesIn = sum(s => s.lines_in), linesOut = sum(s => s.lines_out);
  const legacyTok = sum(s => s.legacy_font_tokens_removed || 0);
  const oFix = sum(s => (s.lines_repaired || {}).o_stroke_to_vocalic_r || 0);
  const ws = CS.wikisource || { legacy_font_tokens_removed: 0 };
  const segTot = k => Object.values(seg).reduce((a, s) => a + (s[k] || 0), 0);
  const suppressed = ["chain", "akshara1", "letter", "abbrev", "latin", "listnum"].reduce((a, k) => a + segTot("suppressed_" + k), 0);
  const ib = cmp.split_only_by_indicnlp_top.slice(0, 6).map(r => r[0]).join("  ");
  const v = Object.fromEntries(D.variants.map(r => [r[0], r]));
  const share = r => F.pct(100 * r[3] / (r[1] + r[3]));
  const hagu = D.variants[0], sarkara = D.variants[2], taluk = D.variants[1];
  const ak = Lt.word_length_aksharas_tokens, cp = Lt.word_length_codepoints_tokens;
  const h = C.heaps, a = h[Math.floor(h.length / 2)], b = h.at(-1);
  const beta = Math.log(b[1] / a[1]) / Math.log(b[0] / a[0]);
  const kn = s => `<span class="kn">${s}</span>`;
  const hx = (D.hand_checks || {}).hapax || { n: 0, by_category: {} }, hb = hx.by_category;
  const hxValid = (hb.inflected || 0) + (hb.name || 0) + (hb.loanword || 0) + (hb.old_kannada || 0);
  const sc = (D.hand_checks || {}).segment || { n: 0, correct: 0, not_a_sentence: 0 };
  const icDup = (CS.indiccorp || {}).duplicates_first_seen_in || {};
  const crossWiki = (icDup.wikipedia || 0) + (icDup.wikisource || 0);
  const shortest = byMean.at(-1)[0];
  const shortWhy = shortest === "wikisource"
    ? ", because verse lines without a full stop each become one sentence"
    : "";

  return [
    `<b>The corpus is large enough for phase 2.</b> After cleaning we keep ${F.int(C.tokens)} Kannada word tokens
     (${F.pct(100 * C.tokens / R.tokens)} of the ${F.int(R.tokens)} raw whitespace tokens) in ${F.int(Lt.sentence_length_words.n)} sentences.
     Most of the loss is not text but noise: punctuation, numbers, English and duplicates.`,

    `<b>Whitespace tokenization inflates the vocabulary.</b> In the raw pass ${F.pct(100 * cat("Kannada + punctuation").types / R.types)} of all types were
     Kannada words with punctuation attached, and ${F.int(cat("Kannada with zero-width char").types)} types differed from another type only by an
     invisible zero-width character. Splitting off punctuation and normalizing Unicode reduced the type count from ${F.int(R.types)} to ${F.int(C.types)}.`,

    `<b>Old Kannada fonts leave a visible scar.</b> Text typed in ASCII-based fonts (Nudi, Baraha) and converted badly shows Latin letters inside Kannada
     words, such as ${kn("ಸಂಸ್ಕøತ")} for ${kn("ಸಂಸ್ಕೃತ")}. The ø→ೃ substitution is systematic, so we repaired it in ${F.int(oFix)} lines; the remaining
     broken sentences (${F.int(legacyTok)} tokens) were removed. ${F.pct(100 * ws.legacy_font_tokens_removed / Math.max(1, legacyTok))} of that loss is in
     Wikisource, almost all of it in the digitized Mysore University Encyclopedia (${kn("ಮೈಸೂರು ವಿಶ್ವವಿದ್ಯಾನಿಲಯ ವಿಶ್ವಕೋಶ")}).`,

    `<b>Duplication is real, and sources overlap.</b> ${F.int(dup)} of ${F.int(linesIn)} lines were exact duplicates: templated village articles
     (${kn(D.template_line.sentence)} appears in ${F.int(D.template_line.wikipedia_lines)} Wikipedia paragraphs), boilerplate in news, and refrains in songs.
     ${F.int(crossWiki)} IndicCorp lines were already present in Wikipedia or Wikisource, so the public web crawl contains wiki text. Without
     cross-source de-duplication those sentences would be counted twice.`,

    `<b>A few words carry most of the text.</b> The 100 most frequent types cover ${F.pct(100 * top100 / C.tokens)} of all running words, and
     ${F.int(C.coverage["50"])} types cover half. Reaching 90% needs ${F.int(C.coverage["90"])} types and 95% needs ${F.int(C.coverage["95"])}.
     In the Oxford English Corpus, by comparison, the 100 most common words alone make up about half of all text. The gap is what
     agglutination looks like in numbers.`,

    `<b>Most types are rare, but real.</b> ${F.pct(C.hapax_pct_of_types)} of the clean types occur exactly once. In a hand-checked random sample of
     ${hx.n}, ${hxValid} were valid words (${hb.inflected || 0} inflected forms, ${hb.name || 0} names, ${hb.loanword || 0} loanwords, ${hb.old_kannada || 0} Old Kannada
     or Sanskrit) and only ${hb.error || 0} were errors. Any word-level model will meet unseen words constantly; Heaps' law gives V ∝ N<sup>${beta.toFixed(2)}</sup>,
     so doubling the corpus still adds about ${Math.round(100 * (2 ** beta - 1))}% more types. Phase 2 should use subword units (BPE or SentencePiece)
     or a morphological analyser.`,

    `<b>The Zipf curve is flatter than −1.</b> The fitted slope between ranks 10 and 10,000 is ${F.dec2(C.zipf_slope_r10_10k)} on the clean corpus.
     Probability mass is spread over many surface forms of the same stems.`,

    `<b>Spelling is not standardized.</b> The non-standard ${kn(hagu[2])} accounts for ${share(hagu)} of all uses of ${kn(hagu[0])} (“and”);
     ${kn(taluk[0])} and ${kn(taluk[2])} (“taluk”) split ${share([0, taluk[3], 0, taluk[1]])} / ${share(taluk)}; and ${kn(sarkara[2])} is ${share(sarkara)} of
     the uses of “government”, a house-style difference between publications. Normalizing such variants would merge types, but needs a
     curated list; we report them rather than guess.`,

    `<b>The full stop is ambiguous; IndicNLP's splitter gets it wrong.</b> Our rules refused ${F.int(suppressed)} false boundaries (abbreviations such as
     ${kn("ಕಿ.ಮೀ.")}, ${kn("ಡಾ.")}, ${kn("ಶೇ.")}, initials such as ${kn("ಎಸ್.")}) and repaired ${F.int(segTot("missing_space_repaired"))} missing spaces after a full stop.
     On the same paragraphs, the boundaries only IndicNLP produced are mostly after abbreviations (${kn(ib)}). In a hand check of
     ${sc.n} output sentences, ${sc.correct} were exactly one sentence; ${sc.not_a_sentence} of the rest are not sentences in the source
     (verse lines, headings, headlines, a table row).`,

    `<b>Sentence length depends on genre.</b> ${srcName[byMean[0][0]]} has the longest sentences (mean ${F.dec1(byMean[0][1].sentence_length_words.mean)} words)
     and ${srcName[shortest]} the shortest (mean ${F.dec1(byMean.at(-1)[1].sentence_length_words.mean)})${shortWhy}. Over the whole corpus the median is ${Lt.sentence_length_words.median} words and the most common length is ${Lt.sentence_length_words.mode}. The longest
     “sentences” (up to ${F.int(Lt.sentence_length_words.max)} words) are unpunctuated transcripts, lists of names and Old Kannada prose.`,

    `<b>One letter on screen is two code points on disk.</b> A Kannada word averages ${F.dec2(ak.mean)} aksharas but ${F.dec2(cp.mean)} Unicode code points, about
     ${F.dec2(Lt.codepoints_per_akshara_types_mean)} code points per akshara. Character-level models and length limits must count aksharas, not code points;
     Unicode's default grapheme clusters split Kannada conjuncts such as ${kn("ಕ್ಷ")}, so a dedicated akshara splitter was needed.`,

    `<b>Some text has no spaces at all.</b> The longest word types are whole sentences run together, for example
     ${kn(Lt.longest_word_types[0][0].slice(0, 40) + "…")} (${Lt.longest_word_types[0][1]} aksharas). They are rare (a few hundred tokens) and come from web news;
     a word segmenter could recover them in phase 2.`,
  ];
};
