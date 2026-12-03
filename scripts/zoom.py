"""Step 2: zoomed, background-removed 11-12 um difference along the track behind the aircraft (where a contrail would lie,
drifted by the wind). High-pass = BTD minus its 21-pixel median, so lines a few km wide stand out from the smooth field.
Usage: python zoom.py <granule dir> <tracks.json> <out dir>"""
import sys, os
import numpy as np
from scipy.ndimage import median_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
import passes as P

D, TR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
modes = P.tracks(TR)
KATE = (6.63, 94.44)
COL = {'CTT': '#e41a1c', 'LNAV': '#ff7f00', 'CMT': '#4daf4a', 'CTH': '#377eb8', 'CMH': '#984ea3'}
BOXES = {'turn': (4.5, 8.2, 92.8, 96.6), 'south': (2.5, 6.0, 92.8, 95.8)}

def hp(p, sl):
    btd = (p['bt11'] - p['bt12'])[sl]
    med = median_filter(np.nan_to_num(btd, nan=np.nanmedian(btd)), size=21)
    return btd - med

for kind, stamp in (('viirs', 'A2014066.1854'), ('modis', 'A2014066.1905'), ('modis', 'A2014066.1910')):
    p = P.viirs(D, stamp) if kind == 'viirs' else P.modis(D, stamp)
    tag = stamp.split('.')[1]
    for bname, (a0, a1, o0, o1) in BOXES.items():
        m = (p['lat'] >= a0) & (p['lat'] <= a1) & (p['lon'] >= o0) & (p['lon'] <= o1)
        rows = np.where(m.any(1))[0]; cols = np.where(m.any(0))[0]
        if rows.size < 50: continue
        sl = (slice(rows[0], rows[-1] + 1), slice(cols[0], cols[-1] + 1))
        h = hp(p, sl)
        fig, axs = plt.subplots(1, 2, figsize=(18, 9), dpi=110)
        for ax, (v, lo, hi, cm, ttl) in zip(axs, ((h, -0.6, 0.6, 'RdBu_r', 'BTD high-pass (K)'), (p['bt11'][sl], 285, 300, 'Greys', 'BT 11 um (K)'))):
            ax.pcolormesh(p['lon'][sl], p['lat'][sl], v, vmin=lo, vmax=hi, cmap=cm, shading='nearest', rasterized=True)
            tmax = np.nanmax(p['t'][sl[0]])
            for k, (w, pts) in modes.items():
                if w == 0 and k != 'CMT': continue   # one zero-weight mode is enough to show their shared path
                mm = pts[:, 0] <= tmax
                ax.plot(pts[mm, 2], pts[mm, 1], '--', color=COL[k], lw=0.7, alpha=0.8, label=k)
            ax.plot(KATE[1], KATE[0], '*', color='yellow', mec='k', ms=12)
            ax.set_xlim(o0, o1); ax.set_ylim(a0, a1); ax.set_aspect(1 / np.cos(np.radians((a0 + a1) / 2)))
            ax.set_title(f"{p['name']}  {ttl}  ({P.hms(np.nanmin(p['t'][sl[0]]))}-{P.hms(tmax)} UTC)", fontsize=9)
            ax.legend(loc='lower left', fontsize=7)
        fig.savefig(os.path.join(OUT, f'{kind}-{tag}-{bname}.png'), bbox_inches='tight'); plt.close(fig)
        print(kind, tag, bname, 'high-pass sd', float(np.nanstd(h)))
