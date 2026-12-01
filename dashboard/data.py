"""Data layer for both dashboards. Every number is read from results/ and carries its source."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import __version__  # noqa: E402

REPO = "https://github.com/ayatfakhry/orbit-conjunction-screen"
PAGES = "https://ayatfakhry.github.io/orbit-conjunction-screen/"
LABELS = {"25544": "International Space Station", "48274": "Chinese space station (Tianhe)", "20580": "Hubble Space Telescope"}
EVENT_KEYS = ("norad", "name", "tca_utc", "miss_km", "rel_speed_kms", "radial_km", "along_km", "cross_km", "tle_age_days")


def load(name):
    return json.loads((ROOT / name).read_text())


def src(value, file, path):
    return {"value": value, "source": file, "path": path}


def version():
    return __version__


def primaries():
    f = "results/screen_multi.json"
    m = load(f)
    out = []
    for k, r in m.items():
        out.append(dict(
            norad=int(k), label=LABELS.get(k, r["primary_name"]), name=r["primary_name"], start_utc=r["start_utc"], days=r["days"],
            threshold_km=r["threshold_km"], step_s=r["step_s"], screened=r["objects_screened"],
            partial=r["objects_partial_sgp4_error"], skipped=r["objects_skipped_sgp4_error"],
            primary_tle_age_days=r["primary_tle_age_days"],
            co_orbiting=[c["name"] for c in r["co_orbiting"]],
            events=[dict({k2: e[k2] for k2 in EVENT_KEYS}, hours=((e["tca_jd"] + e["tca_fr"]) - _start_jd(r)) * 24) for e in r["events"]],
            source=f"{f} → ['{k}']"))
    return out


def _start_jd(r):
    import datetime as dt
    t = dt.datetime.strptime(r["start_utc"][:19], "%Y-%m-%dT%H:%M:%S")
    return (t - dt.datetime(1970, 1, 1)).total_seconds() / 86400 + 2440587.5


def validation():
    sk = load("results/validation_skyfield.json")
    bf = load("results/validation_bruteforce.json")
    g = load("results/grid_sensitivity.json")
    return dict(
        skyfield=src(dict(n=sk["n_events"], dt=sk["max_abs_d_tca_s"], dm=sk["max_abs_d_miss_m"], met=sk["criteria_met"]), "results/validation_skyfield.json", "*"),
        brute=src(dict(n=bf["screen_events"], objects=bf["objects_in_band"], below5=bf["brute_minima_below_5km"], misses=bf["recall_misses"],
                       below20=bf["posthoc_brute_minima_below_20km"], misses20=bf["posthoc_recall_misses_20km"],
                       failures=bf["consistency_failures"], met=bf["criteria_met"]), "results/validation_bruteforce.json", "*"),
        grid=src(dict(n30=g["n_coarse"], n10=g["n_fine"], dt=g["max_d_tca_s"], dm=g["max_d_miss_km"], agree=g["agree"]), "results/grid_sensitivity.json", "*"),
    )


def distribution():
    d = load("results/distance_distribution.json")
    return src(dict(miss=d["miss_km"], edges=d["cumulative"]["distance_km"], counts=d["cumulative"]["count"],
                    exponent=d["fitted_exponent"], threshold=d["threshold_km"]), "results/distance_distribution.json", "*")


def limits():
    text = (ROOT / "README.md").read_text()
    block = text.split("## Limits", 1)[1].split("\n## ", 1)[0]
    return [re.sub(r"\s+", " ", ln[2:]).strip() for ln in block.splitlines() if ln.startswith("- ")]
