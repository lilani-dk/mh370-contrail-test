#!/bin/sh
# Downloads every NASA file the test reads (data/files.txt: folder, name, SHA-256) from LAADS DAAC into data/<folder>/ and
# checks each against its SHA-256. Needs a free NASA Earthdata token (https://urs.earthdata.nasa.gov, "Generate token"):
#   EARTHDATA_TOKEN=... sh scripts/get-data.sh      or put the token in a file and set EARTHDATA_TOKEN_FILE=<path>
# About 2.1 GB. Files already present with the right checksum are skipped.
cd "$(dirname "$0")/.." || exit 1
TOK="${EARTHDATA_TOKEN:-}"
[ -z "$TOK" ] && [ -n "${EARTHDATA_TOKEN_FILE:-}" ] && TOK="$(tr -d '\r\n ' < "$EARTHDATA_TOKEN_FILE")"
[ -z "$TOK" ] && { echo "Set EARTHDATA_TOKEN or EARTHDATA_TOKEN_FILE"; exit 1; }
B=https://ladsweb.modaps.eosdis.nasa.gov/api/v2/content/archives
bad=0
grep -v '^#' data/files.txt | while read -r dir name sum; do
  mkdir -p "data/$dir"
  f="data/$dir/$name"
  if [ -s "$f" ] && [ "$(sha256sum "$f" | cut -d' ' -f1)" = "$sum" ]; then echo "ok   $name"; continue; fi
  curl -sfL -H "Authorization: Bearer $TOK" -o "$f" "$B/$name" || { echo "FAIL $name (download)"; continue; }
  if [ "$(sha256sum "$f" | cut -d' ' -f1)" = "$sum" ]; then echo "got  $name"; else echo "FAIL $name (checksum)"; fi
done
