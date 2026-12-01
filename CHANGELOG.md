# Changelog

## 0.2.0 (2026-12-01)

- Fix: a satellite whose orbit model fails part of the way through the window (re-entering) was skipped entirely;
  its samples before the failure are now screened (`partial_errors=True`; `False` gives the old behaviour). The
  ISS result is unchanged (same 4 events), and 3 such objects are now screened instead of skipped.
- Fix: times were printed as 12:00:00.0 when they were 59.95 s or more past the minute; they are now rounded once.
- Guard: events of the same object less than 60 s apart are merged, keeping the closest.
- New results: the Chinese space station (Tianhe) and Hubble screened with the same settings; the 10 s grid check
  on the full catalogue; the distribution of ISS approaches against distance (`scripts/extra_runs.py`).
- `scripts/run_screen.py` takes `--norad`, `--days`, `--step`, `--threshold`, `--out`.
- Dashboard rebuilt (`docs/index.html`, with `docs/dashboard.html` redirecting to it), plus a Streamlit version;
  tests check that every number comes from the result files and that the page is current.
- CI on Python 3.10 to 3.12. README counts clarified (15 817 in the catalogue, 15 816 screened).

## 0.1.0 (2026-11-28)

- First release: screening of one object against a catalogue from public two-line element sets (SGP4), with
  refinement of each close approach, the relative position in radial / along-track / cross-track axes, and a
  separate list for co-orbiting objects.
- Results for the ISS against the CelesTrak active group (frozen file), three days, 10 km threshold.
- Checks against Skyfield and against a brute-force scan; criteria written in the script headers before the runs.
- Static dashboard built from the results files.
