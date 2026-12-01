"""Screen one satellite against the frozen public catalogue and write the result as JSON.

Default: the ISS (NORAD 25544), 3 days from 2026-11-28 13:00 UTC, 30 s grid, 10 km threshold, written to
results/screen_iss.json. Data: data/active_2026-11-28.tle, the CelesTrak "active" group (public GP data) as
downloaded on 2026-11-28 (about 12:45 UTC) and frozen, so the result can be reproduced.

Usage: python scripts/run_screen.py [--norad 25544] [--days 3] [--step 30] [--threshold 10] [--out FILE]
"""
import argparse
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import Catalogue, __version__, jd_pair, screen  # noqa: E402

CATALOGUE = ROOT / "data" / "active_2026-11-28.tle"
START = (2026, 11, 28, 13, 0, 0.0)


def run(norad=25544, days=3.0, step=30.0, threshold=10.0, partial_errors=True, cat=None):
    cat = cat or Catalogue.from_file(CATALOGUE)
    res = screen(cat, cat.index_of(norad), jd_pair(*START), days=days, step_s=step, threshold_km=threshold,
                 partial_errors=partial_errors)
    res.update(catalogue_file=str(CATALOGUE.relative_to(ROOT)), catalogue_objects=len(cat), version=__version__)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--norad", type=int, default=25544)
    ap.add_argument("--days", type=float, default=3.0)
    ap.add_argument("--step", type=float, default=30.0)
    ap.add_argument("--threshold", type=float, default=10.0)
    ap.add_argument("--out", default=str(ROOT / "results" / "screen_iss.json"))
    a = ap.parse_args(argv)
    t0 = time.time()
    res = run(a.norad, a.days, a.step, a.threshold)
    pathlib.Path(a.out).parent.mkdir(exist_ok=True)
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))
    print(f"{res['catalogue_objects']} objects, {len(res['events'])} events below {a.threshold} km in {time.time() - t0:.0f} s")
    for e in res["events"][:15]:
        print(e["tca_utc"], e["name"], f"miss {e['miss_km']:.2f} km  v_rel {e['rel_speed_kms']:.1f} km/s  TLE age {e['tle_age_days']:.1f} d")


if __name__ == "__main__":
    main()
