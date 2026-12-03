"""Step 4: the Day/Night Band at the aircraft's place (VIIRS 18:54 pass, moonless, 742 m pixels).
For each mode: the radiance at the pixel where the scanner saw the aircraft's position at that moment, the brightest pixel
within 3 km (the position and the time are uncertain by about a pixel or two), and how that compares with the sea around
it (the same 3 km maximum at 2,000 random sea spots in the box, away from land and cloud edges). Also: every point source
in the box (a pixel 5 sd above its 15-pixel neighbourhood median), the nearest to each mode's spot.
For scale, an aircraft's lights: the strobes and beacons of a 777 are of order 1-2 kW electrical together; spread over
4 pi sr at 10 km height that is far below what the DNB records from a boat's lamps (several kW pointed down). Estimates in
the report. Usage: python dnb.py <granule dir> <tracks.json> <out dir>"""
import sys, os, json
import numpy as np
from scipy.ndimage import median_filter, maximum_filter, label
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
import passes as P

D, TR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
d = P.viirs_dnb(D, 'A2014066.1854')
BOX = (3.0, 8.5, 92.0, 97.0)
m = (d['lat'] >= BOX[0]) & (d['lat'] <= BOX[1]) & (d['lon'] >= BOX[2]) & (d['lon'] <= BOX[3])
rows = np.where(m.any(1))[0]; cols = np.where(m.any(0))[0]
sl = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
lat, lon, rad = d['lat'][sl], d['lon'][sl], d['rad'][sl]
rad = np.where(np.isfinite(rad), rad, np.nanmedian(rad))
nb = median_filter(rad, size=15)
resid = rad - nb
sd = 1.4826 * np.nanmedian(np.abs(resid - np.nanmedian(resid)))   # robust sd of the noise
max3 = maximum_filter(rad, size=9)   # about 3 km
inbox = (lat >= BOX[0]) & (lat <= BOX[1]) & (lon >= BOX[2]) & (lon <= BOX[3])

# point sources: 5 sd above the neighbourhood, grouped
src = (resid > 5 * sd) & inbox
lab, n = label(src)
pts = []
for i in range(1, n + 1):
    rr, cc = np.where(lab == i)
    j = np.argmax(rad[rr, cc])
    pts.append(dict(lat=float(lat[rr[j], cc[j]]), lon=float(lon[rr[j], cc[j]]), rad=float(rad[rr[j], cc[j]]), sigma=float(resid[rr[j], cc[j]] / sd), pixels=int(rr.size)))

# random sea spots for the 3 km maximum's normal range (pixels near the noise level: no city, cloud edge or source)
rng = np.random.default_rng(7)
quiet = inbox & (np.abs(resid) < 3 * sd) & (nb < np.nanquantile(nb[inbox], 0.9))
qi = np.flatnonzero(quiet.ravel())
spots = rng.choice(qi, size=min(2000, qi.size), replace=False)
ref = max3.ravel()[spots]

res = dict(pass_name=d['name'], noise_sd=float(sd), background_median=float(np.nanmedian(nb[inbox])), n_point_sources=len(pts),
           ref_max3_p50=float(np.median(ref)), ref_max3_p99=float(np.quantile(ref, 0.99)), modes={})
for k, (w, tr) in P.tracks(TR).items():
    b = P.aircraft_in_image(d, tr)
    if not b: continue
    r, c = b['line'] - rows[0], b['sample'] - cols[0]
    near = sorted(pts, key=lambda q: P.km(q['lat'], q['lon'], b['app_lat'], b['app_lon']))[:1]
    res['modes'][k] = dict(weight=w, scanned_utc=P.hms(b['t']), lat=b['lat'], lon=b['lon'], shown_lat=b['app_lat'], shown_lon=b['app_lon'], rad=float(rad[r, c]), rad_sigma=float(resid[r, c] / sd),
                           max_within_3km=float(max3[r, c]), max3_percentile_vs_sea=float(np.mean(ref < max3[r, c]) * 100),
                           nearest_point_source_km=float(P.km(near[0]['lat'], near[0]['lon'], b['app_lat'], b['app_lon'])) if near else None, nearest_point_source=near[0] if near else None)
    print(k, json.dumps(res['modes'][k]))
print('noise sd', sd, 'point sources in box', len(pts))
json.dump(res | dict(point_sources=pts), open(os.path.join(OUT, 'dnb.json'), 'w'), indent=1)

fig, ax = plt.subplots(figsize=(10, 10), dpi=110)
ax.pcolormesh(lon, lat, resid / sd, vmin=-3, vmax=8, cmap='inferno', shading='nearest', rasterized=True)
COL = {'CTT': '#e41a1c', 'LNAV': '#ff7f00', 'CMT': '#4daf4a', 'CTH': '#377eb8', 'CMH': '#984ea3'}
for k, v in res['modes'].items(): ax.plot(v['shown_lon'], v['shown_lat'], 'o', mfc='none', mec=COL[k], ms=14, mew=1.5, label=f"{k} {v['scanned_utc']}")
for q in pts: ax.plot(q['lon'], q['lat'], '+', color='cyan', ms=8)
ax.plot(94.44, 6.63, '*', color='white', mec='k', ms=12, label='Kate Tee')
ax.set_xlim(BOX[2], BOX[3]); ax.set_ylim(BOX[0], BOX[1]); ax.set_aspect(1 / np.cos(np.radians(5.5)))
ax.set_title(f"{d['name']}: DNB above its neighbourhood, in noise sd (cyan + = point sources > 5 sd)", fontsize=9)
ax.legend(loc='lower left', fontsize=8)
fig.savefig(os.path.join(OUT, 'dnb-sources.png'), bbox_inches='tight')
