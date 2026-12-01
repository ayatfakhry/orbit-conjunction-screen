"""v0.2.0: partial SGP4 failures, time rounding, merged duplicates, new result files and README numbers."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import Catalogue, jd_pair, screen, utc_from_jd  # noqa: E402
from conjscreen.screen import load_tles  # noqa: E402

START = jd_pair(2026, 11, 28, 13, 0, 0.0)
README = (ROOT / "README.md").read_text()
MULTI = json.loads((ROOT / "results/screen_multi.json").read_text())


def test_time_rounds_up_into_the_next_minute():
    assert utc_from_jd(*jd_pair(2026, 11, 28, 12, 59, 59.97)) == "2026-11-28T13:00:00.0Z"
    assert utc_from_jd(*jd_pair(2026, 11, 28, 12, 59, 59.94)) == "2026-11-28T12:59:59.9Z"


@pytest.fixture(scope="module")
def small_catalogue(tmp_path_factory):
    """ISS plus the three re-entering Starlinks of the frozen catalogue."""
    keep = {"ISS (ZARYA)", "STARLINK-1371", "STARLINK-4110", "STARLINK-30235"}
    rows = [r for r in load_tles(ROOT / "data/active_2026-11-28.tle") if r[0] in keep]
    p = tmp_path_factory.mktemp("c") / "small.tle"
    p.write_text("".join(f"{n}\n{a}\n{b}\n" for n, a, b in rows))
    return Catalogue.from_file(p)


def test_partial_failures_are_screened_not_skipped(small_catalogue):
    cat = small_catalogue
    ip = cat.index_of(25544)
    new = screen(cat, ip, START, days=3.0, step_s=30.0, threshold_km=10.0)
    old = screen(cat, ip, START, days=3.0, step_s=30.0, threshold_km=10.0, partial_errors=False)
    assert old["objects_skipped_sgp4_error"] == 3 and old["objects_screened"] == 0
    assert new["objects_skipped_sgp4_error"] == 0 and new["objects_partial_sgp4_error"] == 3 and new["objects_screened"] == 3


def test_full_iss_result_matches_v010_events():
    r = json.loads((ROOT / "results/screen_iss.json").read_text())
    assert r["version"] == "0.2.0" and r["objects_partial_sgp4_error"] == 3
    assert [(e["norad"], e["tca_utc"]) for e in r["events"]] == [(e["norad"], e["tca_utc"]) for e in MULTI["25544"]["events"]]
    assert [round(e["miss_km"], 2) for e in r["events"]] == [4.68, 9.51, 9.48, 8.2]


def test_no_duplicate_events():
    for r in MULTI.values():
        ev = sorted(r["events"], key=lambda e: (e["norad"], e["tca_jd"] + e["tca_fr"]))
        for a, b in zip(ev, ev[1:]):
            assert not (a["norad"] == b["norad"] and abs((a["tca_jd"] + a["tca_fr"]) - (b["tca_jd"] + b["tca_fr"])) * 86400 < 60)


def test_readme_three_spacecraft_table():
    names = {"25544": "ISS (25544)", "48274": "Chinese space station core module Tianhe (48274)", "20580": "Hubble Space Telescope (20580)"}
    for k, label in names.items():
        r = MULTI[k]
        ev = r["events"]
        row = f"| {label} | {len(ev)} | {len({e['norad'] for e in ev})} | {min(e['miss_km'] for e in ev):.2f} km | {len(r['co_orbiting'])} |"
        assert row in README, row
    h = MULTI["20580"]["events"]
    hc = min(h, key=lambda e: e["miss_km"])
    assert f"{hc['name']} at {hc['miss_km']:.2f} km" in README and f"TLE {hc['tle_age_days']:.1f} days old" in README
    assert f"({sum(e['name'].startswith('STARLINK') for e in h)} of the {len(h)} approaches)" in README
    from collections import Counter
    rep = sum(v > 1 for v in Counter(e["norad"] for e in h).values())
    assert f"{rep} of the {len({e['norad'] for e in h})} objects pass more than once" in README


def test_grid_sensitivity_on_full_catalogue():
    g = json.loads((ROOT / "results/grid_sensitivity.json").read_text())
    assert g["agree"] and g["n_coarse"] == g["n_fine"] == 4
    assert f"times within {g['max_d_tca_s']:.4f} s and distances within {g['max_d_miss_km'] * 1000:.3f} m" in README


def test_distance_distribution_consistent_with_skyfield_run():
    d = json.loads((ROOT / "results/distance_distribution.json").read_text())
    sk = json.loads((ROOT / "results/validation_skyfield.json").read_text())
    assert d["n_events"] == sk["n_events"] and d["cumulative"]["count"][-1] == d["n_events"]
    assert all(m < d["threshold_km"] for m in d["miss_km"])
