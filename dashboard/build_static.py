"""Build docs/dashboard.html from results/*.json. Every number on the page is read from a results file.

python dashboard/build_static.py            # write docs/dashboard.html
python dashboard/build_static.py --stdout   # print it (used by the test that checks the page is current)
"""
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results"


def load(name):
    return json.loads((R / name).read_text())


def esc(x):
    return html.escape(str(x))


def build():
    s = load("screen_iss.json")
    sk = load("validation_skyfield.json")
    bf = load("validation_bruteforce.json")
    rows = "\n".join(
        f"<tr><td>{esc(e['tca_utc'])}</td><td>{esc(e['name'])}</td><td>{esc(e['norad'])}</td>"
        f"<td>{e['miss_km']:.2f}</td><td>{e['rel_speed_kms']:.1f}</td><td>{e['radial_km']:+.1f}</td>"
        f"<td>{e['along_km']:+.1f}</td><td>{e['cross_km']:+.1f}</td><td>{e['tle_age_days']:.1f}</td></tr>"
        for e in s["events"])
    co = ", ".join(esc(c["name"]) for c in s["co_orbiting"])
    readme = (ROOT / "README.md").read_text()
    limits = readme.split("## Limits\n")[1].split("\n\nOrbit data")[0]
    bullets = [ln[2:].replace("`", "") for ln in limits.split("\n") if ln.startswith("- ")]
    lim_items = "\n".join("<li>" + esc(x) + "</li>" for x in bullets)
    ok = lambda b: "met" if b else "NOT met"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Orbit conjunction screen</title>
<style>
body{{margin:0;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1b2430;background:#f4f7fb}}
.wrap{{max-width:1040px;margin:0 auto;padding:0 18px}}
header{{background:#12304f;color:#fff;padding:24px 0}}header h1{{margin:0 0 6px;font-size:1.6rem}}header p{{margin:0;color:#d3e0ef}}
.banner{{background:#fff4e5;border-left:4px solid #d95f02;padding:10px 14px;margin:16px 0;border-radius:6px}}
.card{{background:#fff;border:1px solid #dbe3ee;border-radius:10px;padding:14px 16px;margin:12px 0}}
table{{border-collapse:collapse;width:100%;font-size:.86rem}}th,td{{border:1px solid #dbe3ee;padding:5px 8px;text-align:right}}
th{{background:#eef3fa}}th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){{text-align:left}}
.tw{{overflow-x:auto}}code{{background:#eef3fa;padding:1px 5px;border-radius:4px}}.src{{font-size:.8rem;color:#5a6677}}
</style></head><body>
<header><div class="wrap"><h1>Orbit conjunction screen</h1>
<p>Close approaches of {esc(s['primary_name'])} (NORAD {esc(s['primary_norad'])}) against {s['catalogue_objects']:,} public TLEs,
{esc(s['start_utc'])}, {s['days']:g} days, threshold {s['threshold_km']:g} km. Version {esc(s['version'])}.</p></div></header>
<div class="wrap">
<div class="banner">A screening result from public TLEs, not a collision probability. TLE position errors are of the order of kilometres and
nothing here has been compared with an observed or published conjunction.</div>
<h2>Approaches below {s['threshold_km']:g} km</h2>
<div class="card tw"><table><thead><tr><th>TCA (UTC)</th><th>Object</th><th>NORAD</th><th>Miss (km)</th><th>v rel (km/s)</th>
<th>Radial (km)</th><th>Along (km)</th><th>Cross (km)</th><th>TLE age (d)</th></tr></thead><tbody>
{rows}
</tbody></table>
<div class="src">Source: <code>results/screen_iss.json</code>. Relative position of the object in the ISS radial / along-track / cross-track axes.
Co-orbiting, not screened as approaches: {co}. SGP4 errors, objects skipped: {s['objects_skipped_sgp4_error']}.</div></div>
<h2>Checks</h2>
<div class="card"><b>Skyfield:</b> {sk['n_events']} events, largest TCA difference {sk['max_abs_d_tca_s']:.3f} s, largest miss-distance difference
{sk['max_abs_d_miss_m']:.3f} m. Criteria (0.5 s, 1 m, at least 10 events) {ok(sk['criteria_met'])}.
<div class="src">Same SGP4 code: checks gating, refinement and frames, not the propagator. Source: <code>results/validation_skyfield.json</code>.</div></div>
<div class="card"><b>Brute force:</b> {bf['screen_events']} events against a {bf['brute_step_s']:g} s scan of {bf['objects_in_band']} objects.
Brute-force minima below 5 km: {bf['brute_minima_below_5km']} (recall criterion {ok(bf['recall_misses'] == 0)}, but it tested nothing when this is 0).
Post-hoc check at 20 km: {bf['posthoc_brute_minima_below_20km']} minima, {bf['posthoc_recall_misses_20km']} missed. Consistency failures: {bf['consistency_failures']}.
<div class="src">Source: <code>results/validation_bruteforce.json</code>.</div></div>
<h2>Limits</h2>
<div class="card"><ul>
{lim_items}
</ul><div class="src">Source: <code>README.md</code>.</div></div>
</div></body></html>
"""


if __name__ == "__main__":
    out = build()
    if "--stdout" in sys.argv:
        sys.stdout.write(out)
    else:
        (ROOT / "docs").mkdir(exist_ok=True)
        (ROOT / "docs" / "dashboard.html").write_text(out)
        print("wrote docs/dashboard.html")
