"""Dashboard: numbers from the result files, nothing typed in, page current."""
import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import build  # noqa: E402
import data  # noqa: E402

SOURCES = [ROOT / "dashboard" / f for f in ("app.js", "app.py", "data.py", "build.py", "template.html")]


def test_dashboard_is_current():
    assert build.render() == (ROOT / "docs/index.html").read_text(), "docs/index.html is stale: run python dashboard/build.py"


def test_values_come_from_the_files():
    multi = json.loads((ROOT / "results/screen_multi.json").read_text())
    for p in data.primaries():
        r = multi[str(p["norad"])]
        assert [e["miss_km"] for e in p["events"]] == [e["miss_km"] for e in r["events"]]
        assert p["screened"] == r["objects_screened"] and p["co_orbiting"] == [c["name"] for c in r["co_orbiting"]]
        assert all(0 <= e["hours"] <= 24 * r["days"] for e in p["events"])
    v = data.validation()
    assert v["skyfield"]["value"]["n"] == json.loads((ROOT / "results/validation_skyfield.json").read_text())["n_events"]


def test_no_result_numbers_typed_in():
    multi = json.loads((ROOT / "results/screen_multi.json").read_text())
    vals = [e["miss_km"] for r in multi.values() for e in r["events"]] + [e["rel_speed_kms"] for r in multi.values() for e in r["events"]]
    nums = {f"{v:.2f}" for v in vals}
    nums |= {str(r["objects_screened"]) for r in multi.values()} | {f"{r['objects_screened']:,}" for r in multi.values()}
    nums |= {str(len(r["events"])) for r in multi.values() if len(r["events"]) > 9}
    for path in SOURCES:
        text = path.read_text()
        found = [n for n in nums if re.search(rf"(?<![\d.,]){re.escape(n)}(?![\d])", text)]
        assert not found, f"{path.name} contains result numbers {found}"


def test_streamlit_app_runs():
    t = pytest.importorskip("streamlit.testing.v1")
    at = t.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=180).run()
    assert not at.exception
    at.radio[0].set_value(at.radio[0].options[2]).run()
    assert not at.exception
