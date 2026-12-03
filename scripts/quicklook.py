"""Step 1: the three passes over the turn south, the aircraft's place in each (five modes), images of the 11 um
brightness temperature, the 11-12 um difference (contrails show as warm-difference lines, +1 to +4 K) and the DNB.
Usage: python quicklook.py <granule dir> <tracks.json> <out dir>"""
import sys, json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
import passes as P

D, TR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
modes = P.tracks(TR)
KATE = (6.63, 94.44)   # Kate Tee's yacht, 19:00-19:35 (witness-sightings.md)
BOX = (0.0, 10.0, 90.0, 99.0)   # lat0, lat1, lon0, lon1
COL = {'CTT': '#e41a1c', 'LNAV': '#ff7f00', 'CMT': '#4daf4a', 'CTH': '#377eb8', 'CMH': '#984ea3'}
summary = {}

def crop(p, key):
    la, lo = p['lat'], p['lon']
    m = (la >= BOX[0]) & (la <= BOX[1]) & (lo >= BOX[2]) & (lo <= BOX[3])
    rows = np.where(m.any(1))[0]; cols = np.where(m.any(0))[0]
    if not rows.size: return None
    sl = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
    return sl

def draw(p, field, title, fname, vmin, vmax, cmap, where):
    sl = crop(p, field)
    fig, ax = plt.subplots(figsize=(10, 10), dpi=110)
    la, lo, v = p['lat'][sl], p['lon'][sl], field[sl]
    ax.pcolormesh(lo, la, v, vmin=vmin, vmax=vmax, cmap=cmap, shading='auto', rasterized=True)
    for k, (w, pts) in modes.items():
        m = (pts[:, 0] <= where.get(k, {}).get('t', 0) + 1) & (pts[:, 1] > BOX[0] - 1)
        ax.plot(pts[m, 2], pts[m, 1], '-', color=COL[k], lw=0.8, alpha=0.9, label=f'{k} (w {w:.2f})')
        if k in where: ax.plot(where[k]['lon'], where[k]['lat'], 'o', mfc='none', mec=COL[k], ms=12, mew=1.5)
    ax.plot(KATE[1], KATE[0], '*', color='white', mec='k', ms=14, label='Kate Tee (yacht)')
    ax.set_xlim(BOX[2], BOX[3]); ax.set_ylim(BOX[0], BOX[1]); ax.set_aspect(1 / np.cos(np.radians(5)))
    ax.set_title(title, fontsize=10); ax.legend(loc='lower left', fontsize=8)
    fig.colorbar(ax.collections[0], ax=ax, shrink=0.7)
    fig.savefig(os.path.join(OUT, fname), bbox_inches='tight'); plt.close(fig)

for kind, stamp in (('viirs', 'A2014066.1854'), ('modis', 'A2014066.1905'), ('modis', 'A2014066.1910')):
    p = P.viirs(D, stamp) if kind == 'viirs' else P.modis(D, stamp)
    tv = p['t'][np.isfinite(p['t'])]
    print(f"== {p['name']}: lines {p['lat'].shape}, time {P.hms(tv.min())} to {P.hms(tv.max())} UTC")
    where = {}
    for k, (w, pts) in modes.items():
        b = P.aircraft_in_image(p, pts)
        if b and b['km'] < 5:
            where[k] = b
            print(f"   {k:4s} w {w:.2f}: scanned {P.hms(b['t'])} at {b['lat']:.3f}N {b['lon']:.3f}E (pixel {b['line']},{b['sample']}, {b['km']:.2f} km), "
                  f"BT11 {p['bt11'][b['line'], b['sample']]:.1f} K, BTD {p['bt11'][b['line'], b['sample']] - p['bt12'][b['line'], b['sample']]:.2f} K, zenith {p['zenith'][b['line'], b['sample']]:.1f}")
        else:
            print(f"   {k:4s}: not in this granule" + (f" (nearest {b['km']:.0f} km)" if b else ''))
    summary[p['name']] = {k: v for k, v in where.items()}
    btd = p['bt11'] - p['bt12']
    tag = stamp.split('.')[1]
    draw(p, p['bt11'], f"{p['name']}  BT 11 um (K)", f'{kind}-{tag}-bt11.png', 230, 300, 'Greys', where)
    draw(p, btd, f"{p['name']}  BT 11 - 12 um (K): contrails show bright", f'{kind}-{tag}-btd.png', -1, 4, 'magma', where)
    if kind == 'viirs':
        d = P.viirs_dnb(D, stamp)
        dw = {}
        for k, (w, pts) in modes.items():
            b = P.aircraft_in_image(d, pts)
            if b and b['km'] < 3: dw[k] = b; print(f"   DNB {k:4s}: scanned {P.hms(b['t'])} at {b['lat']:.3f}N {b['lon']:.3f}E, radiance {d['rad'][b['line'], b['sample']]:.2e} W cm-2 sr-1")
        summary[d['name']] = dw
        draw(d, np.log10(np.clip(d['rad'], 1e-11, None)), f"{d['name']}  log10 radiance (W cm-2 sr-1)", f'dnb-{tag}.png', -10.5, -8, 'inferno', dw)
json.dump(summary, open(os.path.join(OUT, 'aircraft-in-images.json'), 'w'), indent=1)
