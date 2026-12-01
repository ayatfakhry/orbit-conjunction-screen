"""Extra runs on the frozen catalogue (v0.2.0). Settings fixed before running; results written whatever they show.

1. Grid sensitivity on the full catalogue: the ISS screening repeated on a 10 s grid; the event sets must agree
   (same objects, TCA within 1 s, miss within 1 m). Tests the straight-line gate on real data, not only the sample.
2. Three primaries: ISS (25544), the Chinese station core module CSS Tianhe (48274) and the Hubble Space
   Telescope (20580), 3 days, 30 s grid, 10 km.
3. Distance distribution: ISS at 25 km, cumulative number of approaches against miss distance. For objects
   crossing at random, the count inside a distance d grows roughly as d^2; the fitted exponent is a sanity check
   of the event list, not a physical result.

Writes results/grid_sensitivity.json, results/screen_multi.json, results/distance_distribution.json.
"""
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from conjscreen import Catalogue  # noqa: E402
from run_screen import CATALOGUE, run  # noqa: E402

PRIMARIES = {25544: "ISS (ZARYA)", 48274: "CSS (TIANHE)", 20580: "HST"}


def key(e):
    return e["norad"], e["tca_jd"] + e["tca_fr"]


def compare(a, b, tol_s=1.0, tol_km=0.001):
    pa, pb = [key(e) + (e["miss_km"],) for e in a], [key(e) + (e["miss_km"],) for e in b]
    match = lambda x, ys: next((y for y in ys if y[0] == x[0] and abs(y[1] - x[1]) * 86400 <= tol_s), None)  # noqa: E731
    only_a = [x for x in pa if match(x, pb) is None]
    only_b = [x for x in pb if match(x, pa) is None]
    dt = [abs(match(x, pb)[1] - x[1]) * 86400 for x in pa if match(x, pb)]
    dm = [abs(match(x, pb)[2] - x[2]) for x in pa if match(x, pb)]
    return dict(n_coarse=len(pa), n_fine=len(pb), only_coarse=len(only_a), only_fine=len(only_b),
                max_d_tca_s=max(dt) if dt else None, max_d_miss_km=max(dm) if dm else None,
                agree=bool(not only_a and not only_b and (not dt or max(dt) <= tol_s) and (not dm or max(dm) <= tol_km)))


def main():
    cat = Catalogue.from_file(CATALOGUE)
    out = ROOT / "results"
    t0 = time.time()
    coarse = run(25544, 3.0, 30.0, 10.0, cat=cat)
    fine = run(25544, 3.0, 10.0, 10.0, cat=cat)
    g = dict(primary=25544, threshold_km=10.0, days=3.0, steps_s=[30.0, 10.0], **compare(coarse["events"], fine["events"]))
    (out / "grid_sensitivity.json").write_text(json.dumps(g, indent=1))
    print("grid", g, f"{time.time() - t0:.0f} s")
    multi = {}
    for norad in PRIMARIES:
        r = coarse if norad == 25544 else run(norad, 3.0, 30.0, 10.0, cat=cat)
        multi[str(norad)] = r
        print(norad, r["primary_name"], len(r["events"]), "events", len(r["co_orbiting"]), "co-orbiting")
    (out / "screen_multi.json").write_text(json.dumps(multi, indent=1))
    wide = run(25544, 3.0, 30.0, 25.0, cat=cat)
    d = np.sort([e["miss_km"] for e in wide["events"]])
    edges = np.arange(2.5, 25.01, 2.5)
    counts = [int((d < x).sum()) for x in edges]
    ok = [(x, c) for x, c in zip(edges, counts) if c > 0]
    slope = float(np.polyfit(np.log([x for x, _ in ok]), np.log([c for _, c in ok]), 1)[0])
    dist = dict(primary=25544, threshold_km=25.0, days=3.0, n_events=int(len(d)), miss_km=d.tolist(),
                cumulative=dict(distance_km=edges.tolist(), count=counts), fitted_exponent=slope)
    (out / "distance_distribution.json").write_text(json.dumps(dist, indent=1))
    print("distribution", len(d), "events, exponent", round(slope, 2), f"total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
