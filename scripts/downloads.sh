#!/usr/bin/env bash
# Sums the installer download counts of every release per plugin and writes downloads.json.
# Needs the gh CLI and jq. Run by .github/workflows/downloads.yml once a day.
set -euo pipefail
repos="TheOne siren Scrape OneShooter QuadShooter DriftStation Filterbank Grinder Repetitor Knack Gain DubDelay Remember Surge"
out='{}'
total=0
for r in $repos; do
  n=$(gh api --paginate "repos/danikoenig/$r/releases?per_page=100" | jq -s '[.[][] | .assets[] | select(.name | endswith("-Installer.pkg")) | .download_count] | add // 0')
  out=$(jq --arg r "$r" --argjson n "${n:-0}" '. + {($r): $n}' <<<"$out")
  total=$((total + ${n:-0}))
done
zip=$(gh api --paginate "repos/danikoenig/plugins/releases?per_page=100" | jq -s '[.[][] | .assets[] | select(.name == "Dani-Koenig-All-Plugins-macOS.zip" or .name == "Dani-Koenig-All-Plugins-Installer.pkg") | .download_count] | add // 0')
total=$((total + ${zip:-0}))
jq --argjson z "${zip:-0}" --argjson t "$total" '. + {"_zip": $z, "_total": $t}' <<<"$out" > downloads.json
cat downloads.json
