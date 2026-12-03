"""Step 3: a matched filter for MH370's contrail in one pass.

For a flight mode, the track from the last radar point (18:22:12) to the moment the aircraft itself was scanned (or to the
granule's last line when the aircraft is beyond it) is cut into ~1 km steps. A contrail made at time te and seen at time
tobs (the scan time where it lies) has drifted by V * (tobs - te) for a wind V (u east, v north, m/s) that is not known,
so every V on a grid from -30 to +30 m/s is tried. The score of a curve is the mean of the background-removed 11-12 um
brightness temperature difference (BTD high-pass: BTD minus its 21-pixel median) over the curve's clear-sky samples
(BT11 > 285 K): thin ice cloud such as a contrail raises the BTD by about 1-4 K. The statistic is the best score over all V,
for the whole curve and for its youngest 12 minutes (a young contrail is narrow and strong; an old one spreads or is gone).

How unusual is it? The same search (all V) on N copies of the curve moved (up to 2 deg) and turned at random inside the
same image gives the null distribution: p = (copies scoring at least as high + 1) / (N + 1).
How sensitive is it? Synthetic contrails (a Gaussian line 3 km wide at half height, amplitude A K, along the real curve
drifted by a random V) are added, and count as found when they beat 99 % of the null copies.

Usage: python detect.py <granule dir> <tracks.json> <out json> <viirs|modis> <stamp> [n_null] [seed]"""
import sys, os, json
import numpy as np
from scipy.ndimage import median_filter
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__))
import passes as P

D, TR, OUT, KIND, STAMP = sys.argv[1:6]
NNULL = int(sys.argv[6]) if len(sys.argv) > 6 else 300
rng = np.random.default_rng(int(sys.argv[7]) if len(sys.argv) > 7 else 20140308)
BOX = (2.5, 8.6, 92.0, 97.5)
V = np.arange(-30, 31, 3.0)   # m/s
HEIGHTS = (9.5, 10.668, 12.0)   # km: the contrail's height is the flight level, 35,000 ft in the model; 31,000-39,000 ft tried
UU, VV = [g.ravel() for g in np.meshgrid(V, V, indexing='ij')]
R = 6371.0
AMPS = (0.05, 0.1, 0.2, 0.5)
NINJ = 8

p = P.viirs(D, STAMP) if KIND == 'viirs' else P.modis(D, STAMP)
m = (p['lat'] >= BOX[0]) & (p['lat'] <= BOX[1]) & (p['lon'] >= BOX[2]) & (p['lon'] <= BOX[3])
rows = np.where(m.any(1))[0]; cols = np.where(m.any(0))[0]
sl = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
lat, lon = p['lat'][sl], p['lon'][sl]
bt11 = p['bt11'][sl]
btd = (p['bt11'] - p['bt12'])[sl]
tline = p['t'][sl[0]]
zen_c, az_c = p['zenith'][sl], p['azimuth'][sl]
ok = np.isfinite(lat) & np.isfinite(lon) & np.isfinite(btd)
fill = float(np.nanmedian(btd))
pix_km = 0.75 if KIND == 'viirs' else 1.0
clear = (bt11 > 285).ravel()

def highpass(b):
    b = np.where(np.isfinite(b), b, fill)
    return b - median_filter(b, size=21)

def xyz(la, lo):
    a, o = np.radians(la), np.radians(lo)
    return np.stack([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)], -1)

flat_idx = np.flatnonzero(ok)
tree = cKDTree(xyz(lat[ok], lon[ok]))
ncols = lat.shape[1]

def sample(field, la, lo):
    """Field at the nearest pixel; NaN when farther than 2 pixels or not clear sky."""
    d, i = tree.query(xyz(la, lo))
    j = flat_idx[np.minimum(i, flat_idx.size - 1)]
    v = field.ravel()[j].astype(float)
    v[(d * R > 2 * pix_km) | ~clear[j]] = np.nan
    return v

def curve(points, t_img):
    """The track from 18:22:12 to t_img at ~1 km steps, kept where the image has pixels: te, lat, lon, tobs."""
    seg = points[points[:, 0] <= t_img]
    seg = np.vstack([seg, [t_img, *P.at(points, t_img)]])
    dist = np.r_[0, np.cumsum(P.km(seg[:-1, 1], seg[:-1, 2], seg[1:, 1], seg[1:, 2]))]
    s = np.arange(0, dist[-1], 1.0)
    te = np.interp(s, dist, seg[:, 0]); la = np.interp(s, dist, seg[:, 1]); lo = np.interp(s, dist, seg[:, 2])
    d, i = tree.query(xyz(la, lo))
    j = flat_idx[np.minimum(i, flat_idx.size - 1)]
    tobs = tline[j // ncols]
    inside = d * R < 3 * pix_km
    return te[inside], la[inside], lo[inside], tobs[inside]

def view(la, lo):
    """Sensor zenith and azimuth at the nearest pixel."""
    _, i = tree.query(xyz(la, lo))
    j = flat_idx[np.minimum(i, flat_idx.size - 1)]
    return zen_c.ravel()[j], az_c.ravel()[j]

def best_score(field, la, lo, age, sel=None):
    """Best clear-sky mean over the wind grid and the heights (parallax), all V in one query per height."""
    if sel is not None: la, lo, age = la[sel], lo[sel], age[sel]
    if la.size < 30: return -np.inf, None
    zen, az = view(la, lo)
    best, arg = -np.inf, None
    for h in HEIGHTS:
        pla, plo = P.parallax(la, lo, zen, az, h)   # the curve as the image shows it at height h (drift added below)
        dn = VV[:, None] * age[None, :] / 1000.0
        de = UU[:, None] * age[None, :] / 1000.0
        a = pla[None, :] + np.degrees(dn / R)
        o = plo[None, :] + np.degrees(de / (R * np.cos(np.radians(pla[None, :]))))
        s = sample(field, a.ravel(), o.ravel()).reshape(a.shape)
        n = np.isfinite(s).sum(1)
        with np.errstate(invalid='ignore', divide='ignore'):
            mean = np.nansum(np.where(np.isfinite(s), s, 0), 1) / np.maximum(n, 1)
        mean = np.where((n >= 0.4 * la.size) & (n >= 30), mean, -np.inf)
        i = int(np.argmax(mean))
        if np.isfinite(mean[i]) and mean[i] > best: best, arg = float(mean[i]), (float(UU[i]), float(VV[i]), int(n[i]), h)
    if arg is None: return -np.inf, None
    return best, arg

def transform(la, lo, dlat, dlon, ang):
    c0, c1 = np.mean(la), np.mean(lo)
    y = la - c0; x = (lo - c1) * np.cos(np.radians(c0))
    ca, sa = np.cos(ang), np.sin(ang)
    x2, y2 = ca * x - sa * y, sa * x + ca * y
    return c0 + dlat + y2, c1 + dlon + x2 / np.cos(np.radians(c0 + dlat))

def null_scores(field, la, lo, age, n, sel):
    out, tries = [], 0
    while len(out) < n and tries < n * 6:
        tries += 1
        a, o = transform(la, lo, rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(0, 2 * np.pi))
        s, arg = best_score(field, a, o, age, sel)
        if arg is not None: out.append(s)
    return np.array(out)

def line(amp, la, lo, age, u, v, width_km=3.0, h=P.H_FL350):
    """A synthetic contrail at height h: a Gaussian line along the drifted curve as the image shows it (with parallax),
    as an addition to the BTD."""
    zen, az = view(la, lo)
    la, lo = P.parallax(la, lo, zen, az, h)
    dn, de = v * age / 1000.0, u * age / 1000.0
    a = la + np.degrees(dn / R); o = lo + np.degrees(de / (R * np.cos(np.radians(la))))
    d, _ = cKDTree(xyz(a, o)).query(xyz(lat[ok], lon[ok]), distance_upper_bound=10 * width_km / R)
    add = np.zeros_like(btd)
    with np.errstate(invalid='ignore'):
        add[ok] = np.where(np.isfinite(d), amp * np.exp(-0.5 * (d * R / (width_km / 2.355)) ** 2), 0)
    return add

hp = highpass(btd)
modes = P.tracks(TR)
# Baseline nights (BASELINE=1): no MH370 that night. The same flight is laid over the image, shifted in time so the scanner
# reaches the CTT aircraft spot of 7 March (5.101 N 94.298 E, scanned 18:55:40.90) at the same moment of the flight. Any
# "contrail" found is then a false alarm of the method on that night's sky.
if os.environ.get('BASELINE') == '1':
    d, i = tree.query(xyz(np.array([5.101]), np.array([94.298])))
    if d[0] * R > 3 * pix_km: sys.exit('baseline: the spot is not in this granule')
    t_spot = float(tline[flat_idx[i[0]] // ncols])
    shift = t_spot - (18 * 3600 + 55 * 60 + 40.90)
    modes = {k: (w, pts + np.array([shift, 0, 0])) for k, (w, pts) in modes.items()}
    print(f'baseline: track times shifted by {shift / 3600:+.3f} h')
res = dict(pass_name=p['name'], box=BOX, wind_grid_ms=[float(V[0]), float(V[-1]), float(V[1] - V[0])], n_null=NNULL,
           clear_fraction=float(np.mean(clear[ok.ravel()])), hp_sd_K=float(np.nanstd(hp[ok])), modes={})
for k in ('CTT', 'LNAV', 'CMT'):   # CTH and CMH run within a few km of CMT here
    w, pts = modes[k]
    b = P.aircraft_in_image(p, pts)
    t_img = b['t'] if b and b['km'] <= 5 else min(float(np.nanmax(tline)), pts[-1, 0])
    te, la, lo, tobs = curve(pts, t_img)
    if te.size < 50:
        res['modes'][k] = dict(note='track not in this granule'); print(k, 'not in this granule'); continue
    age = np.clip(tobs - te, 0, None)
    if 'injection_check_max_abs_K' not in res:
        # the fast form of an injection (high-pass of BTD, plus the line, less the line's own 21-pixel median) against
        # the exact high-pass of (BTD + line)
        add = line(0.2, la, lo, age, 10.0, -5.0)
        exact = highpass(btd + add); fast = hp + add - median_filter(add, size=21)
        res['injection_check_max_abs_K'] = float(np.nanmax(np.abs(exact - fast)[ok]))
        print('injection check, exact vs fast, max |diff| K:', res['injection_check_max_abs_K'])
    out = dict(weight=w, aircraft_in_image=bool(b and b['km'] <= 5), curve_until_utc=P.hms(t_img), curve_km=int(te.size),
               age_min=[round(float(age.min()) / 60, 2), round(float(age.max()) / 60, 2)],
               aircraft_true=[round(b['lat'], 4), round(b['lon'], 4)] if b else None, aircraft_shown=[round(b['app_lat'], 4), round(b['app_lon'], 4)] if b else None)
    for part, sel in (('whole', None), ('young_12min', age <= 720)):
        s, arg = best_score(hp, la, lo, age, sel)
        if arg is None:
            out[part] = dict(note='too little clear sky'); continue
        nul = null_scores(hp, la, lo, age, NNULL, sel)
        thr = float(np.quantile(nul, 0.99))
        inj = {}
        for amp in AMPS:
            hits = 0
            for _ in range(NINJ):
                u0, v0 = rng.uniform(-25, 25, 2)
                add = line(amp, la, lo, age, u0, v0)
                s2, _ = best_score(hp + add - median_filter(add, size=21), la, lo, age, sel)
                hits += int(s2 > thr)
            inj[str(amp)] = f'{hits}/{NINJ}'
        out[part] = dict(score_K=round(s, 4), best_wind_ms=arg[:2], best_height_km=arg[3], clear_samples=arg[2], null_mean_K=round(float(nul.mean()), 4),
                         null_sd_K=round(float(nul.std()), 4), null_p99_K=round(thr, 4), n_null=int(nul.size),
                         p=round(float((np.sum(nul >= s) + 1) / (nul.size + 1)), 4), injected_found=inj)
    res['modes'][k] = out
    print(k, json.dumps(out))
json.dump(res, open(OUT, 'w'), indent=1)
