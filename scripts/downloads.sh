#!/usr/bin/env bash
# Sums the installer download counts per plugin and writes downloads.json.
# Needs the gh CLI and jq. Run by .github/workflows/downloads.yml once a day.
#
# GitHub deletes the download count of a release when the release (or an asset) is
# replaced. So the script keeps a running total: when the current count is lower than
# the one at the last run, the old count is added to "carry" and never lost.
# downloads.json: { "<Repo>": total, "_zip": total, "_total": all, "_state": { "<Repo>": {carry, last} } }
set -euo pipefail
repos="TheOne siren Scrape OneShooter QuadShooter DriftStation Filterbank Grinder Repetitor Knack Gain DubDelay Remember Surge Chop Chopper Keeper Fourge Phased Chorder"
prev='{}'
[ -f downloads.json ] && prev=$(cat downloads.json)
cur='{}'
for r in $repos; do
  n=$(gh api --paginate "repos/danikoenig/$r/releases?per_page=100" | jq -s '[.[][] | .assets[] | select(.name | endswith("-Installer.pkg")) | .download_count] | add // 0')
  cur=$(jq --arg r "$r" --argjson n "${n:-0}" '. + {($r): $n}' <<<"$cur")
done
zip=$(gh api --paginate "repos/danikoenig/plugins/releases?per_page=100" | jq -s '[.[][] | .assets[] | select(.name == "Dani-Koenig-All-Plugins-macOS.zip" or .name == "Dani-Koenig-All-Plugins-Installer.pkg") | .download_count] | add // 0')
cur=$(jq --argjson n "${zip:-0}" '. + {"_zip": $n}' <<<"$cur")

jq -n --argjson prev "$prev" --argjson cur "$cur" '
  ($cur | keys) as $keys
  | (reduce $keys[] as $k ({};
      ($prev._state[$k].last  // $prev[$k] // 0) as $last
      | ($prev._state[$k].carry // 0) as $carry
      | ($cur[$k]) as $now
      | (if $now < $last then $carry + $last else $carry end) as $c
      | . + {($k): {carry: $c, last: $now}})) as $state
  | (reduce $keys[] as $k ({}; . + {($k): ($state[$k].carry + $state[$k].last)})) as $tot
  | $tot + {"_total": ($tot | to_entries | map(.value) | add), "_state": $state}
' > downloads.json
cat downloads.json
