#!/bin/bash
# Optional: sign the build with your own keys instead of the public test keys of Android.
# usage: make-keys.sh <LineageOS source tree> <key directory outside of the tree>
# Build once first: the list of the modules comes from out/. Keep the key directory secret and backed up.
set -e; umask 077
D=$(cd "$(dirname "$0")" && pwd); T=$(cd "${1:?tree}" && pwd); mkdir -p "${2:?key directory}"; K=$(cd "$2" && pwd); cd "$T"
L=out/target/product/grandprimevelte/obj/PACKAGING/apexkeys_intermediates/apexkeys.txt; [ -s "$L" ] || { echo "no $L, build once first"; exit 1; }
export RANDFILE=$K/.rnd; PY=prebuilts/build-tools/path/linux-x86/python3; AVB="$PY external/avb/avbtool.py"
put() { # new file, file in the tree; the public one is kept in the key directory
  [ -f "$2" ] || { echo "missing $2"; exit 1; }
  [ -e "$K/public/$2" ] || { mkdir -p "$K/public/$(dirname "$2")"; cp -p "$2" "$K/public/$2"; }
  cat "$1" > "$2"; }
cert() { # base path of the new key, bits, name
  mkdir -p "$(dirname "$1")"; [ -s "$1.pk8" ] && return
  openssl genrsa -out "$1.tmp" "$2" 2>/dev/null
  openssl req -new -x509 -sha256 -key "$1.tmp" -out "$1.x509.pem" -days 10950 -subj "/CN=$3" 2>/dev/null
  openssl pkcs8 -topk8 -nocrypt -outform DER -in "$1.tmp" -out "$1.pk8"; rm "$1.tmp"; }
S=build/make/target/product/security
for n in testkey platform shared media networkstack bluetooth nfc sdk_sandbox; do
  cert "$K/apk/$n" 2048 $n; for e in pk8 x509.pem; do put "$K/apk/$n.$e" $S/$n.$e; done; done
f() { sed -n "s/.* $1=\"\([^\"]*\)\".*/\1/p" <<< "$2"; }
while read -r l; do
  pub=$(f public_key "$l"); prv=$(f private_key "$l"); c=$(f container_private_key "$l"); [ "$pub" = PRESIGNED ] && continue
  mkdir -p "$K/apex/$(dirname "$prv")"; [ -s "$K/apex/$prv" ] || openssl genrsa -out "$K/apex/$prv" 4096 2>/dev/null
  $AVB extract_public_key --key "$K/apex/$prv" --output "$K/pub.tmp"; put "$K/apex/$prv" "$prv"; put "$K/pub.tmp" "$pub"; rm "$K/pub.tmp"
  case $c in $S/*) continue;; esac
  b=${c%.pk8}; cert "$K/apex/$b" 4096 "$(basename "$b")"; for e in pk8 x509.pem; do put "$K/apex/$b.$e" "$b.$e"; done
done < "$L"
# the build says "release-keys" only when it really is signed with own keys
for r in build/make build/soong; do git -C $r log -5 --format=%s | grep -q 'signed with own keys' || git -C $r am -q --3way "$D/$r"/*.patch; done
echo "DONE, now build again. Never publish $K or commit the replaced key files."
