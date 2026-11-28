import json
import pathlib
import re
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from conjscreen import Catalogue, jd_pair, refine_pair, rtn_of_relative, screen, utc_from_jd  # noqa: E402

START = jd_pair(2026, 11, 28, 13, 0, 0.0)
CAT = Catalogue.from_file(ROOT / "tests" / "sample.tle")
RES = json.loads((ROOT / "results" / "screen_iss.json").read_text())
IP = CAT.index_of(25544)


def test_rtn_axes():
    r1 = np.array([7000.0, 0, 0])
    v1 = np.array([0, 7.5, 0])
    # 1 km above, 2 km ahead, 3 km out of plane
    r2 = r1 + np.array([1.0, 2.0, 3.0])
    assert rtn_of_relative(r1, v1, r2) == pytest.approx([1.0, 2.0, 3.0])


def test_utc_string():
    assert utc_from_jd(*jd_pair(2026, 11, 28, 13, 0, 0.0)) == "2026-11-28T13:00:00.0Z"


def test_refine_finds_minimum_of_a_known_pair():
    sat = CAT.sats[IP]
    # the same satellite against itself shifted 100 s in time is not available through the API,
    # so check the refinement against a dense scan of a real pair from the results file
    ev = RES["events"][0]
    other = CAT.sats[CAT.index_of(ev["norad"])]
    fr, miss = refine_pair(sat, other, ev["tca_jd"], ev["tca_fr"] - 20 / 86400, ev["tca_fr"] + 20 / 86400)
    frs = ev["tca_fr"] + np.linspace(-20, 20, 4001) / 86400
    dense = min(np.linalg.norm(np.array(sat.sgp4(ev["tca_jd"], f)[1]) - np.array(other.sgp4(ev["tca_jd"], f)[1]))
                for f in frs)
    assert miss <= dense + 1e-6
    assert miss == pytest.approx(dense, abs=0.01)


@pytest.fixture(scope="module")
def sample_run():
    return screen(CAT, IP, START, days=3.0, step_s=30.0, threshold_km=10.0)


def test_sample_reproduces_stored_events(sample_run):
    got = {(e["norad"], e["tca_utc"]): e["miss_km"] for e in sample_run["events"]}
    stored = {(e["norad"], e["tca_utc"]): e["miss_km"] for e in RES["events"]}
    assert stored and set(stored) <= set(got)
    for k, m in stored.items():
        assert got[k] == pytest.approx(m, abs=1e-6)


def test_docked_modules_are_listed_as_co_orbiting(sample_run):
    names = {c["name"] for c in sample_run["co_orbiting"]}
    assert len(names) == 2
    assert all(e["rel_speed_kms"] > 0.05 for e in sample_run["events"])


def test_finer_grid_gives_the_same_events(sample_run):
    fine = screen(CAT, IP, START, days=3.0, step_s=10.0, threshold_km=10.0)
    a = {(e["norad"], round(e["tca_jd"] + e["tca_fr"], 5)) for e in sample_run["events"]}
    b = {(e["norad"], round(e["tca_jd"] + e["tca_fr"], 5)) for e in fine["events"]}
    assert a == b


def test_threshold_is_respected(sample_run):
    assert all(e["miss_km"] < 10.0 for e in sample_run["events"])
    tight = screen(CAT, IP, START, days=3.0, step_s=30.0, threshold_km=5.0)
    assert [e["norad"] for e in tight["events"]] == [e["norad"] for e in sample_run["events"] if e["miss_km"] < 5.0]


def test_readme_numbers_match_results():
    text = (ROOT / "README.md").read_text()
    sky = json.loads((ROOT / "results" / "validation_skyfield.json").read_text())
    bf = json.loads((ROOT / "results" / "validation_bruteforce.json").read_text())
    assert f"{sky['n_events']} events" in text
    assert f"{bf['screen_events']} events" in text
    assert f"{RES['catalogue_objects']:,} objects".replace(",", " ") in text.replace(",", " ")
    assert f"{len(RES['events'])} approaches" in text
