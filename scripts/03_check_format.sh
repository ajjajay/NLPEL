#!/usr/bin/env bash
# Step 3 - Verify every text file is plain UTF-8 with LF line endings.
#
#   * `file` must report "text".
#   * UTF-16 (with or without BOM)  -> converted with  iconv -f UTF-16 -t UTF-8
#   * CRLF line terminators          -> converted with  dos2unix
#   * A UTF-8 BOM                    -> stripped
#
# Usage:  bash scripts/03_check_format.sh            (checks text/*.txt)
# Writes: results/format_check.txt
set -euo pipefail
cd "$(dirname "$0")/.."
LOG=results/format_check.txt
: > "$LOG"

say() { echo "$*" | tee -a "$LOG"; }

say "== Raw inputs (sample) =="
shopt -s nullglob
news=(raw/news/*/*.html)          # (avoid `ls | head`: it can hang on Git Bash)
for f in raw/indiccorp/chunk_0.txt "${news[@]:0:2}"; do
  say "$(file "$f")"
done
say "$(file raw/wiki/knwiki.xml.bz2)"

say ""
say "== Plain-text outputs: before fixes =="
for f in text/*.txt; do
  say "$(file "$f")"
done

say ""
say "== Fixes applied =="
fixed=0
for f in text/*.txt; do
  desc=$(file -b "$f")
  if [[ "$desc" == *"UTF-16"* ]]; then
    iconv -f UTF-16 -t UTF-8 "$f" > "$f.tmp" && mv "$f.tmp" "$f"
    say "iconv UTF-16 -> UTF-8 : $f"; fixed=1
  fi
  if [[ "$(file -b "$f")" == *"CRLF"* ]]; then
    dos2unix -q "$f"; say "dos2unix CRLF -> LF  : $f"; fixed=1
  fi
  if [[ "$(head -c3 "$f" | od -An -tx1 | tr -d ' ')" == "efbbbf" ]]; then
    tail -c +4 "$f" > "$f.tmp" && mv "$f.tmp" "$f"; say "stripped UTF-8 BOM   : $f"; fixed=1
  fi
  if ! file -b "$f" | grep -q "text"; then
    say "ERROR: $f is not reported as text"; exit 1
  fi
done
[[ $fixed == 0 ]] && say "none needed - all files already UTF-8 text with LF endings"

say ""
say "== Final =="
for f in text/*.txt; do
  say "$(file "$f")   lines=$(wc -l < "$f")   CR-bytes=$(tr -cd '\r' < "$f" | wc -c)"
done
