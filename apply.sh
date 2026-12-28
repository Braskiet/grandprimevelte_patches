#!/bin/bash
# Put the changes of LineageOS 24.0 for the SM-G531F on top of the upstream projects.
# usage: grandprimevelte_patches/apply.sh <LineageOS source tree>
# upstream-bases.txt: the upstream commit each set was made on; release-trees.txt: the result in my release.
set -e
P=$(cd "$(dirname "$0")" && pwd)/lineage-24.0; T=$(cd "${1:?give the path of the LineageOS source tree}" && pwd)
while read -r proj base; do
  [ -e "$T/$proj/.git" ] || { echo "missing project $proj (repo sync first)"; exit 1; }
  cd "$T/$proj"; want=$(awk -v p="$proj" '$1==p {print $2}' "$P/release-trees.txt")
  if [ "$(git rev-parse 'HEAD^{tree}')" = "$want" ]; then echo "already applied: $proj"; continue; fi
  [ "$(git rev-parse HEAD)" = "$base" ] || echo "note: $proj is not at ${base:0:12}, applying 3-way"
  git am -q --3way "$P/$proj"/*.patch || { echo "FAILED: $proj (git am --continue or --abort there)"; exit 1; }
  if [ "$(git rev-parse 'HEAD^{tree}')" = "$want" ]; then echo "applied: $proj"; else echo "applied: $proj (newer upstream, not identical to my release)"; fi
done < "$P/upstream-bases.txt"
echo DONE
