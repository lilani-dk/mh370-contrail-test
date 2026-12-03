# Results

p: share of random copies of the route (same image) that score at least as high; small p = something there.
"finds X K": the faintest synthetic contrail (X K, added along the route) found 8 times out of 8. Real young contrails are 1-4 K.

## VIIRS A2014066.1854 (MH370 night, 300 random copies, clear sky 94%)

| Mode | Weight | Whole route | Youngest 12 min |
|---|---|---|---|
| CTT | 0.39 | p 0.69 · finds 0.2 K | p 0.89 · finds 0.5 K |
| LNAV | 0.61 | p 0.66 · finds 0.2 K | p 0.93 · finds 0.5 K |
| CMT | 0.00 | p 0.82 · finds 0.2 K | p 0.95 · finds 0.2 K |

## Aqua MODIS A2014066.1905 (MH370 night, 300 random copies, clear sky 100%)

| Mode | Weight | Whole route | Youngest 12 min |
|---|---|---|---|
| CTT | 0.39 | p 0.20 · finds 0.1 K | too little clear sky |
| LNAV | 0.61 | p 0.33 · finds 0.2 K | too little clear sky |
| CMT | 0.00 | p 0.51 · finds 0.1 K | too little clear sky |

## Aqua MODIS A2014066.1910 (MH370 night, 300 random copies, clear sky 86%)

| Mode | Weight | Whole route | Youngest 12 min |
|---|---|---|---|
| CTT | 0.39 | p 0.41 · finds 0.5 K | p 0.32 · finds 0.5 K |
| LNAV | 0.61 | p 0.40 · finds 0.5 K | p 0.31 · finds 0.5 K |
| CMT | 0.00 | p 0.83 · finds 0.5 K | p 0.83 · finds 0.5 K |

## Baseline nights (VIIRS, same route laid on other nights, 100 random copies)

| Night | CTT | LNAV | CMT |
|---|---|---|---|
| A2014034.1854 | 0.40 | 0.41 | 0.76 |
| A2014039.1900 | 0.51 | 0.65 | 0.41 |
| A2014045.1848 | 0.72 | 0.49 | 0.82 |
| A2014050.1854 | 0.22 | 0.22 | 0.32 |
| A2014055.1900 | 0.51 | 0.69 | 0.49 |
| A2014061.1848 | 0.70 | 0.72 | 0.67 |
| A2014071.1900 | 0.66 | 0.62 | 0.51 |
| A2014077.1848 | too little clear sky | 0.57 | too little clear sky |
| A2014082.1854 | 0.87 | 0.84 | 0.67 |
| A2014087.1900 | 0.72 | 0.78 | 0.26 |
| A2014093.1848 | too little clear sky | too little clear sky | too little clear sky |
| A2014098.1854 | 0.37 | 0.57 | 0.98 |
| A2014103.1900 | 0.30 | 0.34 | 0.39 |
| A2014109.1848 | 0.39 | 0.31 | 0.76 |

## Day/Night Band, VIIRS 18:54 (moonless)

Noise sd 6.56e-11 W cm-2 sr-1; 626 point sources over 5 sd in the box.

| Mode | Weight | Radiance at the aircraft (sd) | Brightest within 3 km, percentile vs sea | Nearest point source |
|---|---|---|---|---|
| CTT | 0.39 | +0.95 | 45 | 31 km |
| CMT | 0.00 | -1.19 | 80 | 17 km |
| CTH | 0.00 | -0.72 | 65 | 18 km |
| CMH | 0.00 | +0.24 | 63 | 31 km |
| LNAV | 0.61 | +2.30 | 67 | 31 km |
