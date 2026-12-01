# Orbit Conjunction Screen

Version 0.2.0 (see `CHANGELOG.md`). Dashboard: `docs/index.html` (one self-contained page; on GitHub Pages at https://ayatfakhry.github.io/orbit-conjunction-screen/ once Pages serves `docs/`).

Screens one satellite against a catalogue of public two-line element sets (TLE) and lists the close approaches: time of closest approach (TCA), miss distance, relative speed, and the relative position in the primary's radial, along-track and cross-track axes. SGP4 propagation uses the `sgp4` package. Open data, no account, no cost.

This is a screening tool. A TLE has no uncertainty attached, and a miss distance from it is not a collision probability.

## Use
```
pip install -r requirements.txt
python scripts/run_screen.py
```
`scripts/run_screen.py` screens the ISS (NORAD 25544) against the frozen catalogue in `data/` for three days from 2026-11-28 13:00 UTC and writes `results/screen_iss.json`. It takes about 80 s; the catalogue is propagated in chunks to keep memory low. Other objects and settings: `python scripts/run_screen.py --norad 48274 --days 3 --threshold 10 --out results/x.json`. In code: `conjscreen.screen(catalogue, primary_index, start, days, step_s, threshold_km)`.

`scripts/extra_runs.py` (about 10 minutes) writes the three-spacecraft screening, the 10 s grid check and the distance distribution. `python dashboard/build.py` rebuilds the dashboard from the result files; `streamlit run dashboard/app.py` (after `pip install -r requirements-dashboard.txt`) is the interactive Python version.

## Method
Primary and catalogue are propagated on a 30 s grid. A sample is a candidate when its distance minus half a step of relative motion is below the threshold. Each candidate is refined by golden-section search on the distance, with SGP4 evaluated at every trial time, to 0.01 s. Objects that stay inside the threshold for more than half the window (docked modules) are listed as co-orbiting and are not reported as approaches. If SGP4 fails part of the way through the window (a satellite re-entering), the samples before the failure are still screened.

## Result
The catalogue holds 15 817 objects (the CelesTrak "active" group, downloaded 2026-11-28 about 12:45 UTC). Besides the primary itself, 15 816 are screened; for 3 of them (Starlink satellites re-entering) SGP4 fails part of the way through the window and only the samples before that are used. For the ISS, 3 days from 2026-11-28 13:00 UTC, threshold 10 km: 4 approaches, between 4.7 and 9.5 km, all with TLE ages of 2.6 to 3.6 days at the time of closest approach. Six objects (ISS modules and a docked cargo ship) are co-orbiting. The full list is in `results/screen_iss.json` and on the dashboard.

Same window and settings for two more spacecraft (`results/screen_multi.json`):

| Spacecraft | Approaches below 10 km | Different objects | Closest | Co-orbiting |
|---|---:|---:|---:|---:|
| ISS (25544) | 4 | 4 | 4.68 km | 6 |
| Chinese space station core module Tianhe (48274) | 1 | 1 | 3.34 km | 4 |
| Hubble Space Telescope (20580) | 298 | 110 | 0.31 km | 0 |

Hubble's count is not a fault of the screen. Its orbit sits inside a band crowded with Starlink satellites (287 of the 298 approaches), and 72 of the 110 objects pass more than once: their orbits nearly cross Hubble's, so they come back about every revolution, a little further along each time. The closest pass, STARLINK-36398 at 0.31 km, comes from a TLE 4.0 days old at the time of closest approach, so its real distance could be several kilometres either way.

## Validation
Criteria were written in the script headers before the first runs.

- **Skyfield** (`scripts/validate_skyfield.py`): 66 events (threshold 25 km, 3 days) recomputed with Skyfield from the same TLEs. Criterion: TCA within 0.5 s, miss distance within 1 m, at least 10 events. Met: largest differences 0.002 s and 0.014 m. Skyfield uses the same SGP4 code, so this checks the gating, the refinement and the frame handling, not the propagator.
- **Brute force** (`scripts/validate_bruteforce.py`): 24 events (threshold 25 km, 1 day) against a 2 s scan of the 771 catalogue objects whose altitude band overlaps the ISS band, with no gate and no refinement. Criteria: every brute-force minimum below 5 km is in the screening result, and every screening event has a brute-force minimum within 3 s that is consistent with its miss distance. Met, but the first criterion tested nothing: there was no brute-force minimum below 5 km that day. A second recall check at 20 km was added after seeing this and is labelled post-hoc in the script and the result file: 10 brute-force minima below 20 km, none missed.

- **Finer grid on the full catalogue** (`results/grid_sensitivity.json`, v0.2.0): the ISS screening repeated every 10 s instead of 30 s gives the same 4 events, with times within 0.0012 s and distances within 0.023 m. Before, this had only been tested on the small sample catalogue.

## Limits
- TLE position error is typically hundreds of metres to a few kilometres at epoch and grows with age; for a LEO object a day or two old, kilometres in the along-track direction. A miss distance of a few kilometres from TLEs does not mean a real close approach, and a large one does not rule it out.
- No covariance, so no probability of collision. Operators use owner/operator ephemerides and covariances for that.
- The gate assumes straight-line relative motion within one 30 s step. A 10 s grid gives the same events on the sample catalogue (`tests/test_core.py`) and on the full catalogue for the ISS (`results/grid_sensitivity.json`).
- SGP4 only: no manoeuvres. A satellite that manoeuvres after its TLE epoch is not modelled.
- The catalogue file is a public snapshot of the active group; it does not contain debris or objects without a public TLE.
- Not compared with any published or observed conjunction. Not peer reviewed.

Orbit data in `data/` and `tests/` come from CelesTrak (public GP data), frozen at the download date.

Licence: MIT.
