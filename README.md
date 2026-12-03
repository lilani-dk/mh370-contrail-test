# MH370 contrail and lights test (7 March 2014)

A blind test of free NASA night images for **MH370's contrail** and **its lights** in the half hour after its last radar
contact (18:22 UTC, 7 March 2014), while it turned south over the Andaman Sea.

**Result: nothing.** No pass shows a contrail along any of the reconstructed routes, and the Day/Night Band shows nothing
unusual where the aircraft was. The method works: synthetic contrails far weaker than real ones are found, and control
nights give no false alarms. So that night's conditions, not the method, are why there is nothing to see.

Part of the [MH370 open search map](https://github.com/lilani-dk/mh370-open-search-map) (see its
`sources/satellite-tests.md`, section 2). It repeats that map's 30 November 2026 quick test with a rigorous method.

## What was tested

Three free night passes cover the turn south:

| Pass | Satellite, sensor | Pixel | Where the aircraft was |
|---|---|---|---|
| A2014066.1854 | Suomi-NPP VIIRS (M15 10.8 µm, M16 12.0 µm, Day/Night Band) | 750 m | in the image, scanned at about 18:55:40 UTC |
| A2014066.1905 | Aqua MODIS (bands 31, 32) | 1 km | south of the image; the route behind it is in it (11 to 47 min old) |
| A2014066.1910 | Aqua MODIS (bands 31, 32) | 1 km | in the image |

The routes are the five autopilot modes of the map's flight reconstruction (`sources/flight-paths.json`, main = ERA5 winds,
35,000 ft), exported with a UTC time on every point (`scripts/export-tracks.js` → `data/tracks.json`). The two modes that
fit the Inmarsat data carry the weight (LNAV 0.61, CTT 0.39); CMT is run too, as a check.

## Method

1. **Contrail signal.** A thin ice cloud such as a contrail raises the split-window difference (11 µm minus 12 µm
   brightness temperature) by about 1-4 K. The background is removed with a 21-pixel median (high-pass), and only clear sky
   (BT11 > 285 K) counts.
2. **Matched filter.** The route from 18:22:12 to the moment the aircraft was scanned is cut into ~1 km steps. A contrail
   made at time te and seen at time tobs has drifted by V·(tobs − te) for an unknown wind V, so every V from −30 to +30 m/s
   (3 m/s grid, both directions) is tried, at three heights (9.5, 10.7, 12 km) with the satellite's parallax. The score is
   the best mean signal along the drifted route, for the whole route and for its youngest 12 minutes.
3. **How unusual?** The same search on random copies of the route (moved up to 2° and turned, inside the same image):
   300 copies on the MH370 night. p = share of copies that score at least as high. A real contrail gives a small p.
4. **How sensitive?** Synthetic contrails (a Gaussian line 3 km wide, 0.05 to 0.5 K, drifted by a random wind) are added
   along the real route and count as found when they beat 99 % of the copies.
5. **Control nights.** The same route laid on 14 other VIIRS passes at the same time of night (18:48-19:00 UTC, 3 Feb to
   19 Apr 2014), 100 copies each. These should give ordinary p values, and they do.
6. **Lights.** In the moonless Day/Night Band (742 m) at 18:54: the radiance where the scanner saw each mode's position,
   the brightest pixel within 3 km, compared with 2,000 random sea spots, and the nearest point source (5 sd above its
   neighbourhood).

## Results

Full table: [`out/summary.md`](out/summary.md). The short version:

| Pass | p, LNAV / CTT (whole route) | Faintest synthetic contrail found 8 of 8 |
|---|---|---|
| VIIRS 18:54 | 0.66 / 0.69 | 0.2 K (young part 0.5 K) |
| MODIS 19:05 | 0.33 / 0.20 | 0.1-0.2 K |
| MODIS 19:10 | 0.40 / 0.41 | 0.5 K |

- **No contrail.** No p is small (the smallest of all runs is 0.20). A real young contrail of 1-4 K would be found in
  every pass.
- **Control nights:** p from 0.22 to 0.98 on the 13 nights with enough clear sky (one night, A2014093, was too cloudy;
  on A2014077 only LNAV had enough clear sky). No false alarms.
- **Day/Night Band:** noise sd 6.6 × 10⁻¹¹ W cm⁻² sr⁻¹; 626 point sources (boats, mostly) in the box. At the LNAV spot the
  radiance is +2.3 sd, at the CTT spot +0.95 sd; the brightest pixel within 3 km is at the 67th and 45th percentile of the
  sea. The nearest point source is about 31 km away. Nothing stands out. An aircraft's steady lights are near the noise
  (a steady 1 W/sr at 10 km height is about 2.8 sd), and a strobe flash inside the short exposure would be luck, so this
  neither shows nor rules out the aircraft.

The images in `out/quicklook/` (whole passes) and `out/zoom/` (the routes, high-pass) show the same: no line along the
routes, and none from the many other flights on the airways that night either.

## Run it yourself

Needs Docker and a free NASA Earthdata token (https://urs.earthdata.nasa.gov, "Generate token").

```sh
EARTHDATA_TOKEN=... sh scripts/get-data.sh          # 36 files, 2.1 GB, checked against data/files.txt (SHA-256)
docker build -t mh-contrail scripts
sh scripts/run-all.sh                               # detection, MH370 night + 14 control nights (hours)
# the other steps, each: docker run --rm -v "$PWD/scripts:/scripts:ro" -v "$PWD/data:/data:ro" -v "$PWD/out:/out" mh-contrail python -I /scripts/<step>.py ...
#   quicklook.py /data/granules /data/tracks.json /out/quicklook
#   zoom.py      /data/granules /data/tracks.json /out/zoom
#   dnb.py       /data/granules /data/tracks.json /out/dnb
#   summary.py   /out
```

`data/tracks.json` is included; to rebuild it from the map: `node scripts/export-tracks.js <map repo> data/tracks.json`.
Random numbers use a fixed seed (20140308), so the runs repeat exactly.

## Files

- `scripts/passes.py` readers (scan time per pixel, TAI93 to UTC, parallax); `detect.py` the test; `quicklook.py`,
  `zoom.py`, `dnb.py`, `summary.py` the other steps; `inspect.py` lists a file's datasets.
- `data/files.txt` every NASA file used, with SHA-256. `data/night-granules.txt` the MH370-night search;
  `data/baseline-candidates.txt` → `baseline-cover.txt` → `baseline-nights.txt` how the control nights were chosen (VIIRS
  night passes 1 Feb to 19 Apr 2014, those covering the box, those at 18:48-19:00 UTC); `baseline-raw.jsonl` the LAADS
  search answers.
- `out/detect/` one JSON + log per run; `out/dnb/`; `out/quicklook/`; `out/zoom/`; `out/summary.md`.

## Data

NASA LAADS DAAC: VNP02MOD, VNP03MOD, VNP02DNB, VNP03DNB collection 2 (doi:10.5067/VIIRS/VNP02MOD.002 and siblings);
MYD021KM and MYD03 collection 7. NASA data are free to use; the files are not copied here, only their names and checksums.

## Licence

Code: MIT (`LICENSE`). Results, tables and images in `out/` and the lists in `data/`: CC BY 4.0, "MH370 contrail test
(lilani-dk)".
