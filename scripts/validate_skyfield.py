"""Check the screening result against Skyfield. Criteria written before the first run.

For every event of a 3-day ISS screening (threshold 25 km, window from 2026-11-28 13:00 UTC), recompute the
time of closest approach and the miss distance with Skyfield (EarthSatellite from the same two-line sets,
golden-section search on the distance), and compare.

Criteria: |TCA difference| <= 0.5 s and |miss-distance difference| <= 1 m for every event, with at least
10 events. Skyfield uses the same SGP4 code, so this checks the gating, the refinement and the frame handling,
not the propagator.
"""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np  # noqa: E402
from skyfield.api import EarthSatellite, load  # noqa: E402
from conjscreen import Catalogue, screen, jd_pair  # noqa: E402

ts = load.timescale()
cat = Catalogue.from_file(ROOT / "data" / "active_2026-11-28.tle")
ip = cat.index_of(25544)
start = jd_pair(2026, 11, 28, 13, 0, 0.0)
res = screen(cat, ip, start, days=3.0, step_s=30.0, threshold_km=25.0)


def sf(i):
    return EarthSatellite(cat.line1[i], cat.line2[i], cat.names[i], ts)


def t_at(frd):  # frd: days after the window start, UTC
    s = frd * 86400.0
    return ts.utc(2026, 11, 28, 13, 0, 0.0 + s)


def dist(a, b, frd):
    t = t_at(frd)
    return float(np.linalg.norm(a.at(t).position.km - b.at(t).position.km))


A = sf(ip)
rows = []
gr = (math.sqrt(5) - 1) / 2
for ev in res["events"]:
    B = sf(cat.index_of(ev["norad"]))
    c = (ev["tca_fr"] - start[1])  # days after start
    lo, hi = c - 40 / 86400.0, c + 40 / 86400.0
    x1, x2 = hi - gr * (hi - lo), lo + gr * (hi - lo)
    f1, f2 = dist(A, B, x1), dist(A, B, x2)
    while (hi - lo) * 86400 > 0.005:
        if f1 < f2:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - gr * (hi - lo)
            f1 = dist(A, B, x1)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + gr * (hi - lo)
            f2 = dist(A, B, x2)
    tca = (lo + hi) / 2
    rows.append(dict(norad=ev["norad"], name=ev["name"], tca_utc=ev["tca_utc"],
                     d_tca_s=float((c - tca) * 86400.0), d_miss_m=float((ev["miss_km"] - dist(A, B, tca)) * 1000.0),
                     miss_km=ev["miss_km"]))
mt = max(abs(r["d_tca_s"]) for r in rows) if rows else None
mm = max(abs(r["d_miss_m"]) for r in rows) if rows else None
out = dict(threshold_km=25.0, days=3.0, n_events=len(rows), max_abs_d_tca_s=mt, max_abs_d_miss_m=mm,
           criteria_met=bool(rows and len(rows) >= 10 and mt <= 0.5 and mm <= 1.0), rows=rows)
(ROOT / "results" / "validation_skyfield.json").write_text(json.dumps(out, indent=1))
print({k: v for k, v in out.items() if k != "rows"})
