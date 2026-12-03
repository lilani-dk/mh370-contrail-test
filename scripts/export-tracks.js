// The five autopilot modes of the map's flight reconstruction (mh370-search-map sources/flight-paths.json, main = ERA5,
// 35,000 ft) with a UTC time for every track point, rebuilt as src/flight-paths.js makes them: every 60 s from the last
// radar point (18:22:12) to the turn, the turn, then every Inmarsat message time after the turn plus a 60 s grid.
'use strict';
const fs = require('fs'), path = require('path');
const MAP = process.argv[2], OUT = process.argv[3];
const fp = JSON.parse(fs.readFileSync(path.join(MAP, 'sources/flight-paths.json'), 'utf8'));
const secs = s => { const [h, m, x] = s.split(':').map(Number); return h * 3600 + m * 60 + x; };
const MEAS = JSON.parse(fs.readFileSync(path.join(MAP, 'sources/flight-paths-inputs.json'), 'utf8'));
const T0 = secs('18:22:12'), TEND = secs('24:19:29'), DT = 60;
const out = { built: new Date().toISOString().slice(0, 10), source: 'mh370-search-map sources/flight-paths.json (main)', modes: {} };
for (const [k, m] of Object.entries(fp.main)) {
  const tTurn = secs(m.params.turn_time_utc);
  const times = [];
  for (let t = T0; t < tTurn; t += DT) times.push(t);
  times.push(tTurn);
  // the measurement times the model stepped to: every at_messages time after the turn (the same MEAS list)
  const mt = [...new Set(MEAS.measurements.rows.map(r => secs(r.time_utc)))].filter(t => t > tTurn);
  const after = [...mt];
  for (let t = tTurn + DT; t < TEND; t += DT) if (mt.every(x => Math.abs(x - t) > 1)) after.push(t);
  after.sort((a, b) => a - b);
  times.push(...after);
  if (times.length !== m.track.length) { console.error(k, 'time count', times.length, 'track', m.track.length); }
  out.modes[k] = { weight: m.weight, turn: m.params.turn_time_utc, points: m.track.map(([lon, lat], i) => [times[i], lat, lon]) };
  // check: the model's own position at each message time against the rebuilt one
  let worst = 0;
  for (const a of m.at_messages.filter(a => secs(a.time_utc) > tTurn)) { const t = secs(a.time_utc); const p = out.modes[k].points.find(q => Math.abs(q[0] - t) < 0.5); if (!p) worst = 99; else worst = Math.max(worst, Math.hypot(p[1] - a.lat, p[2] - a.lon)); }
  console.log(k, 'points', m.track.length, 'times', times.length, 'worst message mismatch (deg)', worst.toFixed(4));
}
fs.writeFileSync(OUT, JSON.stringify(out));
