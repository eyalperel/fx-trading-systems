#!/usr/bin/env bash
# CARRY1 Amendment 3 A3.1 + Amendment 4 A4.1: download OECD 3-month interbank rates (monthly) from FRED.
# Run from the repo root in Git Bash:  bash tools/fetch_oecd_rates.sh
# All-or-nothing: every series goes to a temp folder first (curl retries); the repo folder changes only if all 8 succeed.
# Guard: a file already in the repo folder is kept only if the new download is byte-identical; if it differs the
# script stops and changes nothing (a different re-download needs an amendment). MANIFEST.md is written last.
set -euo pipefail
OUT="data/rates/oecd_ir3tib"
IDS="IR3TIB01USM156N IR3TIB01EZM156N IR3TIB01JPM156N IR3TIB01AUM156N IR3TIB01GBM156N IR3TIB01CHM156N IR3TIB01CAM156N IR3TIB01NZM156N"
TMP=$(mktemp -d)
for id in $IDS; do
  url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id"
  curl -sSf --max-time 60 --retry 5 --retry-delay 10 --retry-connrefused -o "$TMP/$id.csv" "$url" \
    || { echo "FAILED: $id (repo folder unchanged)"; exit 1; }
  head -1 "$TMP/$id.csv" | grep -q "$id" || { echo "BAD HEADER: $id (repo folder unchanged)"; head -3 "$TMP/$id.csv"; exit 1; }
  echo "downloaded $id"
done
mkdir -p "$OUT"
for id in $IDS; do
  if [ -e "$OUT/$id.csv" ] && ! cmp -s "$OUT/$id.csv" "$TMP/$id.csv"; then
    echo "EXISTS AND DIFFERS: $OUT/$id.csv (repo folder unchanged; needs an amendment)"; exit 1
  fi
done
VINTAGE=$(date -u +%Y-%m-%d)
for id in $IDS; do
  if [ -e "$OUT/$id.csv" ]; then echo "$id identical to the file already present (kept)"; else cp "$TMP/$id.csv" "$OUT/$id.csv"; fi
done
{
  echo "# OECD 3-month interbank rates (monthly), FRED download — CARRY1 A3.1 / A4.1"
  echo
  echo "Vintage (download date of the complete set, UTC): $VINTAGE"
  echo
  echo "| Series | URL | Rows | First | Last | sha256 |"
  echo "|---|---|---|---|---|---|"
  for id in $IDS; do
    f="$OUT/$id.csv"
    rows=$(($(wc -l < "$f") - 1)); first=$(sed -n 2p "$f" | cut -d, -f1); last=$(tail -1 "$f" | cut -d, -f1)
    echo "| $id | https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id | $rows | $first | $last | $(sha256sum "$f" | cut -d' ' -f1) |"
  done
} > "$OUT/MANIFEST.md"
cat "$OUT/MANIFEST.md"
echo "OK"
