#!/usr/bin/env bash
# After a checkout: confirm CARRY1's hashed files are byte-identical to their records (run from the repo root).
set -u
fail=0
chk(){ got=$(sha256sum "$1" | cut -d' ' -f1); [ "${got:0:${#2}}" = "$2" ] && echo "OK   $1" || { echo "DIFF $1 ($got)"; fail=1; }; }
while IFS='|' read -r _ id _ _ _ _ sha _; do
  id=$(echo $id); sha=$(echo $sha)
  case "$id" in IR3TIB01*) chk "data/rates/oecd_ir3tib/$id.csv" "$sha";; esac
done < data/rates/oecd_ir3tib/MANIFEST.md
chk analysis/carry1/results/CARRY1_controls_run.jsonl 83eff155
chk analysis/carry1/results/CARRY1_real_run.json 701dd95d
chk analysis/carry1/results/CARRY1_real_daily.csv 80f05cb3
exit $fail
