"""Shared Kannada text utilities used by every analysis step.

Unicode Kannada block: U+0C80-U+0CFF
    letters & signs : U+0C80-U+0C83, U+0C85-U+0CE3, U+0CF1-U+0CF3
    digits ೦-೯      : U+0CE6-U+0CEF
    U+0C84 (siddham) is punctuation.
"""
import hashlib
import unicodedata

import regex as re

# ---------------------------------------------------------------- characters
KN_LETTER = "\u0C80-\u0C83\u0C85-\u0CE3\u0CF1-\u0CF3"
KN_DIGIT = "\u0CE6-\u0CEF"
CONS = "\u0C95-\u0CB9\u0CDD\u0CDE"          # consonants (incl. nakaara pollu, fa)
IVOW = "\u0C85-\u0C94\u0CE0\u0CE1"          # independent vowels
MATRA = "\u0CBE-\u0CCC\u0CD5\u0CD6\u0CE2\u0CE3"  # dependent vowel signs
VIRAMA = "\u0CCD"
NUKTA = "\u0CBC"
BINDU = "\u0C80-\u0C83\u0CF3"               # candrabindu, anusvara, visarga
ZERO_WIDTH = "\u200B\u200C\u200D\u2060\uFEFF\u00AD"   # ZWSP, ZWNJ, ZWJ, WJ, BOM, soft hyphen

RE_KN_WORD = re.compile(f"^[{KN_LETTER}]+$")
RE_KN_ANY = re.compile(f"[{KN_LETTER}]")
RE_LATIN = re.compile(r"[A-Za-z]")
RE_DIGIT = re.compile(f"[0-9{KN_DIGIT}]")
RE_URL = re.compile(r"(https?://|www\.|\.com\b|\.org\b|\.in\b|@[A-Za-z0-9_.-]+\.[a-z]{2,})", re.I)
RE_WORDLIKE = re.compile(r"[\p{L}\p{M}\p{N}]+")
RE_SPACES = re.compile(r"[\s\u00A0\u2000-\u200A\u202F\u205F\u3000]+")
RE_ZW = re.compile(f"[{ZERO_WIDTH}]")

# Orthographically impossible sequences = typing / OCR / encoding errors
RE_INVALID = re.compile(
    f"^[{MATRA}{VIRAMA}{NUKTA}{BINDU}]"            # word starts with a dependent sign
    f"|[{IVOW}][{MATRA}{NUKTA}]"                   # independent vowel + vowel sign
    f"|[{IVOW}]{VIRAMA}(?!\u0CAF)"                 # vowel + virama, except the standard
                                                   # ಆ್ಯ / ಅ್ಯ for English 'a' (ಆ್ಯಪ್ = app)
    f"|[{MATRA}][{MATRA}{VIRAMA}]"                 # two vowel signs, or vowel sign + virama
    f"|{VIRAMA}[{MATRA}{VIRAMA}{BINDU}]"           # virama + vowel sign / virama / anusvara
    f"|[{BINDU}][{MATRA}{VIRAMA}]"                 # anusvara/visarga + vowel sign
)

# One akshara (orthographic syllable): consonant cluster + optional vowel sign,
# or an independent vowel; either may carry anusvara/visarga.
RE_AKSHARA = re.compile(
    f"(?:[{CONS}]{NUKTA}?(?:{VIRAMA}[{CONS}]{NUKTA}?)*(?:{VIRAMA}|[{MATRA}]+)?|[{IVOW}])[{BINDU}]*"
    "|."
)


def normalize(text: str) -> str:
    """Canonical form used for the clean corpus.

    1. NFC  (e.g. ಕ + ೆ + ೕ  -> ಕೇ as one code point sequence)
    2. remove zero-width characters (ZWJ/ZWNJ/ZWSP/BOM/soft hyphen) - they
       change rendering only, but make otherwise identical words distinct types
    3. all exotic spaces -> one ASCII space
    """
    text = unicodedata.normalize("NFC", text)
    text = RE_ZW.sub("", text)
    return RE_SPACES.sub(" ", text).strip()


def wordlike_tokens(text: str):
    """Runs of letters/marks/digits - punctuation and symbols are separators."""
    return RE_WORDLIKE.findall(text)


def token_class(tok: str) -> str:
    """Classify a word-like token (no punctuation inside)."""
    if RE_KN_WORD.match(tok):
        return "kannada"
    has_kn = bool(RE_KN_ANY.search(tok))
    has_lat = bool(RE_LATIN.search(tok))
    has_dig = bool(RE_DIGIT.search(tok))
    if has_kn and (has_lat or has_dig):
        return "mixed"
    if has_dig and not has_kn and not has_lat:
        return "number" if all(unicodedata.category(c) == "Nd" for c in tok) else "other"
    if has_lat and not has_kn:
        return "latin" if not has_dig else "latin_alnum"
    return "other_script"


def raw_token_class(tok: str) -> str:
    """Classify a *whitespace* token from the uncleaned corpus (step 4, stage raw)."""
    if RE_URL.search(tok):
        return "url/email"
    if RE_KN_WORD.match(tok):
        return "pure Kannada word"
    bare = RE_ZW.sub("", tok)
    if RE_KN_WORD.match(bare):
        return "Kannada with zero-width char"
    core = RE_WORDLIKE.findall(bare)
    if not core:
        return "punctuation/symbol only"
    cls = token_class("".join(core))
    if cls == "kannada":
        return "Kannada + punctuation"
    if cls == "number":
        return "number"
    if cls == "mixed":
        return "mixed script (Kannada+Latin/digit)"
    if cls in ("latin", "latin_alnum"):
        return "Latin/English"
    return "other script"


def is_valid_kannada(word: str) -> bool:
    return not RE_INVALID.search(word)


def aksharas(word: str):
    return RE_AKSHARA.findall(word)


def line_hash(line: str) -> bytes:
    return hashlib.blake2b(line.encode("utf-8"), digest_size=12).digest()
