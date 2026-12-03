#!/usr/bin/env bash
# CARRY1 Amendment 3 A3.1: download OECD 3-month interbank rates (monthly) from FRED, once.
# Run from the repo root in Git Bash:  bash tools/fetch_oecd_rates.sh
# Writes data/rates/oecd_ir3tib/<ID>.csv and MANIFEST.md (download date = vintage, URL, rows, first/last month, sha256).
# Guard: refuses to overwrite an existing file (a re-download needs an amendment).
set -euo pipefail
OUT="data/rates/oecd_ir3tib"
mkdir -p "$OUT"
IDS="IR3TIB01USM156N IR3TIB01EZM156N IR3TIB01JPM156N IR3TIB01AUM156N IR3TIB01GBM156N IR3TIB01CHM156N IR3TIB01CAM156N IR3TIB01NZM156N"
for id in $IDS; do
  [ -e "$OUT/$id.csv" ] && { echo "EXISTS: $OUT/$id.csv (re-download needs an amendment)"; exit 1; }
done
VINTAGE=$(date -u +%Y-%m-%d)
{
  echo "# OECD 3-month interbank rates (monthly), FRED download — CARRY1 A3.1"
  echo
  echo "Vintage (download date, UTC): $VINTAGE"
  echo
  echo "| Series | URL | Rows | First | Last | sha256 |"
  echo "|---|---|---|---|---|---|"
} > "$OUT/MANIFEST.md"
for id in $IDS; do
  url="https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id"
  curl -sSf --max-time 60 -o "$OUT/$id.csv" "$url"
  head -1 "$OUT/$id.csv" | grep -q "$id" || { echo "BAD HEADER: $id"; head -3 "$OUT/$id.csv"; exit 1; }
  rows=$(($(wc -l < "$OUT/$id.csv") - 1))
  first=$(sed -n 2p "$OUT/$id.csv" | cut -d, -f1)
  last=$(tail -1 "$OUT/$id.csv" | cut -d, -f1)
  sha=$(sha256sum "$OUT/$id.csv" | cut -d' ' -f1)
  echo "| $id | $url | $rows | $first | $last | $sha |" >> "$OUT/MANIFEST.md"
  echo "$id rows=$rows $first .. $last"
done
echo "OK: manifest $OUT/MANIFEST.md"
