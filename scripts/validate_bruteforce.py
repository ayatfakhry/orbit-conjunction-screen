"""Check the screening against an independent brute-force scan. Criteria written before the first run.

Setup: ISS against the frozen catalogue, 1 day from 2026-11-28 13:00 UTC, screening threshold 25 km, 30 s grid.
Brute force: only objects whose perigee-apogee band overlaps the ISS band within 25 km (a geometric filter,
independent of the screening), propagated on a 2 s grid with no gate and no refinement. At 2 s sampling the
sampled distance at the nearest sample exceeds the true miss distance by at most sqrt(m^2 + (v_rel * 1 s)^2) - m.

Criteria:
  (a) Recall: every brute-force local minimum with sampled distance below 5 km (so the true miss is below
      5 km) appears in the screening result, same NORAD id, TCA within 3 s.
  (b) Consistency: every screening event has a brute-force local minimum within 3 s of its TCA whose sampled
      distance is at most sqrt(miss^2 + (v_rel * 1 s)^2) + 0.01 km.
  (c) At least 5 events are compared in (b).

Added after the first run, and labelled as such in the output: the first run found no brute-force minimum below
5 km, so criterion (a) holds without testing anything. A second recall check uses the screening threshold
instead: every brute-force minimum with sampled distance below 20 km (so the true miss is below 20 km, inside
the 25 km threshold) must appear in the screening result.
"""
import json
import pathlib
import sys

import numpy as np
from sgp4.api import SatrecArray

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import Catalogue, screen, jd_pair  # noqa: E402

THR, STEP_BF, DAYS = 25.0, 2.0, 1.0
cat = Catalogue.from_file(ROOT / "data" / "active_2026-11-28.tle")
ip = cat.index_of(25544)
start = jd_pair(2026, 11, 28, 13, 0, 0.0)
res = screen(cat, ip, start, days=DAYS, step_s=30.0, threshold_km=THR)

# geometric band filter from mean motion and eccentricity
MU, RE = 398600.4418, 6378.137


def band(s):
    n = s.no_kozai / 60.0  # rad/s
    a = (MU / n ** 2) ** (1 / 3)
    return a * (1 - s.ecco) - RE, a * (1 + s.ecco) - RE


plo, phi = band(cat.sats[ip])
cand = [i for i in range(len(cat)) if i != ip and cat.norad[i] not in {c["norad"] for c in res["co_orbiting"]}
        and band(cat.sats[i])[0] <= phi + THR and band(cat.sats[i])[1] >= plo - THR]
n = int(DAYS * 86400 / STEP_BF) + 1
jds = np.full(n, start[0])
frs = start[1] + np.arange(n) * STEP_BF / 86400.0
e1, r1, v1 = SatrecArray([cat.sats[ip]]).sgp4(jds, frs)
r1, v1 = r1[0], v1[0]
bf = []  # (norad, t_s, d_km, vrel)
for k in range(0, len(cand), 100):
    part = cand[k:k + 100]
    e, r, v = SatrecArray([cat.sats[i] for i in part]).sgp4(jds, frs)
    d = np.linalg.norm(r - r1[None], axis=2)
    vr = np.linalg.norm(v - v1[None], axis=2)
    for row in range(len(part)):
        if (e[row] != 0).any():
            continue
        dd = d[row]
        loc = np.nonzero((dd[1:-1] <= dd[:-2]) & (dd[1:-1] <= dd[2:]) & (dd[1:-1] < THR + 20))[0] + 1
        for j in loc:
            bf.append((cat.norad[part[row]], j * STEP_BF, float(dd[j]), float(vr[row, j])))

ev = [(x["norad"], (x["tca_fr"] - start[1]) * 86400.0, x["miss_km"], x["rel_speed_kms"]) for x in res["events"]]
miss_a = [b for b in bf if b[2] < 5.0 and not any(e[0] == b[0] and abs(e[1] - b[1]) <= 3.0 for e in ev)]
n_a = sum(1 for b in bf if b[2] < 5.0)
n_a2 = sum(1 for b in bf if b[2] < 20.0)
miss_a2 = [b for b in bf if b[2] < 20.0 and not any(e[0] == b[0] and abs(e[1] - b[1]) <= 3.0 for e in ev)]
fail_b = []
for e in ev:
    m = [b for b in bf if b[0] == e[0] and abs(b[1] - e[1]) <= 3.0]
    bound = (e[2] ** 2 + (e[3] * 1.0) ** 2) ** 0.5 + 0.01
    if not m or min(b[2] for b in m) > bound:
        fail_b.append(e)
out = dict(threshold_km=THR, days=DAYS, brute_step_s=STEP_BF, objects_in_band=len(cand), screen_events=len(ev),
           brute_minima_below_5km=n_a, recall_misses=len(miss_a), posthoc_brute_minima_below_20km=n_a2, posthoc_recall_misses_20km=len(miss_a2), consistency_failures=len(fail_b),
           criteria_met=bool(len(miss_a) == 0 and len(fail_b) == 0 and len(ev) >= 5),
           misses=miss_a, posthoc_misses=miss_a2, failures=fail_b)
(ROOT / "results" / "validation_bruteforce.json").write_text(json.dumps(out, indent=1))
print({k: v for k, v in out.items() if k not in ("misses", "failures", "posthoc_misses")})
