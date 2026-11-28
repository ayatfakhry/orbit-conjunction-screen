import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_dashboard_is_current_and_reads_results():
    html = (ROOT / "docs" / "dashboard.html").read_text()
    res = json.loads((ROOT / "results" / "screen_iss.json").read_text())
    for e in res["events"]:
        assert e["name"] in html and f"{e['miss_km']:.2f}" in html
    out = subprocess.run([sys.executable, str(ROOT / "dashboard" / "build_static.py"), "--stdout"], capture_output=True,
                         text=True, check=True).stdout
    assert out == html, "docs/dashboard.html is stale: run dashboard/build_static.py"
