"""Screen the ISS against the public active catalogue for three days and write results/screen_iss.json.

Data: data/active_2026-11-28.tle, the CelesTrak "active" group (public GP data) as downloaded on 2026-11-28
(about 12:45 UTC) and frozen, so the result can be reproduced. Window: 2026-11-28 13:00 UTC, 3 days,
30 s grid, threshold 10 km.
"""
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import Catalogue, screen, jd_pair  # noqa: E402

cat = Catalogue.from_file(ROOT / "data" / "active_2026-11-28.tle")
i = cat.index_of(25544)
t0 = time.time()
res = screen(cat, i, jd_pair(2026, 11, 28, 13, 0, 0.0), days=3.0, step_s=30.0, threshold_km=10.0)
res["catalogue_file"] = "data/active_2026-11-28.tle"
res["catalogue_objects"] = len(cat)
res["version"] = "0.1.0"
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "screen_iss.json").write_text(json.dumps(res, indent=1))
print(f"{len(cat)} objects, {len(res['events'])} events below {res['threshold_km']} km in {time.time()-t0:.0f} s")
for e in res["events"][:15]:
    print(e["tca_utc"], e["name"], f"miss {e['miss_km']:.2f} km  v_rel {e['rel_speed_kms']:.1f} km/s  TLE age {e['tle_age_days']:.1f} d")
