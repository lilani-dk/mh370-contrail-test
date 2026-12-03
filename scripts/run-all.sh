#!/bin/sh
# All detection runs: the MH370 night (VIIRS 18:54, Aqua 19:05 and 19:10; 300 null copies) and the 14 baseline nights
# (VIIRS, BASELINE=1, 100 null copies), three at a time.
cd "$(dirname "$0")/.." || exit 1
W="$(pwd -W 2>/dev/null || pwd)"   # Git Bash on Windows needs the Windows path for Docker
dock() { MSYS_NO_PATHCONV=1 docker run --rm -e BASELINE="$BL" -v "$W/scripts:/scripts:ro" -v "$W/$DIR:/data:ro" -v "$W/data/tracks.json:/tracks.json:ro" -v "$W/out:/out" mh-contrail python -I /scripts/detect.py /data /tracks.json "/out/detect/$1.json" "$2" "$3" "$4" > "out/detect/$1.log" 2>&1; }
mkdir -p out/detect
BL=0 DIR=data/granules
dock viirs-1854 viirs A2014066.1854 300 & dock modis-1905 modis A2014066.1905 300 & dock modis-1910 modis A2014066.1910 300 & wait
BL=1 DIR=data/baseline
n=0
for f in data/baseline/VNP02MOD.*.nc; do
  stamp=$(basename "$f" | cut -d. -f2-3)
  dock "baseline-$stamp" viirs "$stamp" 100 &
  n=$((n + 1)); [ $((n % 3)) -eq 0 ] && wait
done
wait
echo all done
