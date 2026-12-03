"""Step 5: one table of every detection run (out/detect/*.json) and the DNB result (out/dnb/dnb.json), as Markdown.
Usage: python summary.py <out dir>  -> writes <out dir>/summary.md"""
import sys, os, json, glob

OUT = sys.argv[1]
rows = []
def cell(r, key):
    w = r.get(key)
    if not w or 'p' not in w: return (w or {}).get('note', 'n/a')
    inj = w.get('injected_found', {})
    found = [a for a, s in sorted(inj.items(), key=lambda x: float(x[0])) if s.split('/')[0] == s.split('/')[1]]
    return f"p {w['p']:.2f} · finds {found[0] + ' K' if found else 'none'}"

lines = ['# Results', '', 'p: share of random copies of the route (same image) that score at least as high; small p = something there.',
         '"finds X K": the faintest synthetic contrail (X K, added along the route) found 8 times out of 8. Real young contrails are 1-4 K.', '']
for name, title in (('viirs-1854', 'MH370 night'), ('modis-1905', 'MH370 night'), ('modis-1910', 'MH370 night')):
    f = os.path.join(OUT, 'detect', name + '.json')
    if not os.path.exists(f): continue
    d = json.load(open(f))
    lines += [f"## {d['pass_name']} ({title}, {d['n_null']} random copies, clear sky {d['clear_fraction']:.0%})", '',
              '| Mode | Weight | Whole route | Youngest 12 min |', '|---|---|---|---|']
    for k, r in d['modes'].items():
        lines.append(f"| {k} | {r.get('weight', 0):.2f} | {cell(r, 'whole')} | {cell(r, 'young_12min')} |")
    lines.append('')

lines += ['## Baseline nights (VIIRS, same route laid on other nights, 100 random copies)', '',
          '| Night | ' + ' | '.join(['CTT', 'LNAV', 'CMT']) + ' |', '|---|---|---|---|']
for f in sorted(glob.glob(os.path.join(OUT, 'detect', 'baseline-*.json'))):
    d = json.load(open(f))
    cells = []
    for k in ('CTT', 'LNAV', 'CMT'):
        w = d['modes'].get(k, {}).get('whole')
        cells.append(f"{w['p']:.2f}" if w and 'p' in w else (w or {}).get('note', 'no route in image'))
    lines.append(f"| {d['pass_name'].split()[-1]} | " + ' | '.join(cells) + ' |')
lines.append('')

f = os.path.join(OUT, 'dnb', 'dnb.json')
if os.path.exists(f):
    d = json.load(open(f))
    lines += ['## Day/Night Band, VIIRS 18:54 (moonless)', '',
              f"Noise sd {d['noise_sd']:.3g} W cm-2 sr-1; {d['n_point_sources']} point sources over 5 sd in the box.", '',
              '| Mode | Weight | Radiance at the aircraft (sd) | Brightest within 3 km, percentile vs sea | Nearest point source |',
              '|---|---|---|---|---|']
    for k, r in d['modes'].items():
        lines.append(f"| {k} | {r['weight']:.2f} | {r['rad_sigma']:+.2f} | {r['max3_percentile_vs_sea']:.0f} | {r['nearest_point_source_km']:.0f} km |")
    lines.append('')

open(os.path.join(OUT, 'summary.md'), 'w').write('\n'.join(lines))
print('\n'.join(lines))
