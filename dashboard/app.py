"""Orbit conjunction screen dashboard (Streamlit). Run from the repository root: streamlit run dashboard/app.py"""
import pathlib
import sys

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data  # noqa: E402

INDIGO, AMBER = "#3a4ea8", "#c46a12"
st.set_page_config(page_title="Orbit conjunction screen", layout="wide")
P = data.primaries()
st.title("Which satellites pass close to the ISS, Tiangong and Hubble?")
st.markdown(f"Each spacecraft screened against {P[0]['screened']:,} public satellite orbits for {P[0]['days']} days from "
            f"{P[0]['start_utc'][:10]}, every pass closer than {P[0]['threshold_km']} km. Public two-line element sets carry no "
            "uncertainty, so these are screening numbers, not collision risks.")
choice = st.radio("Spacecraft", [p["label"] for p in P], horizontal=True)
p = next(x for x in P if x["label"] == choice)
ev = pd.DataFrame(p["events"])
c = st.columns(4)
c[0].metric(f"Approaches below {p['threshold_km']} km", len(ev))
c[1].metric("Different objects", ev.norad.nunique() if len(ev) else 0)
c[2].metric("Closest", f"{ev.miss_km.min():.2f} km" if len(ev) else "none")
c[3].metric("Spacecraft TLE age at start", f"{p['primary_tle_age_days']:.1f} days")
if len(ev):
    ev["close"] = ev.miss_km < 2
    st.altair_chart(alt.Chart(ev).mark_circle(size=60).encode(
        x=alt.X("hours:Q", title="hours from the start of the window"), y=alt.Y("miss_km:Q", title="miss distance (km)"),
        color=alt.condition("datum.close", alt.value(AMBER), alt.value(INDIGO)),
        tooltip=["name", "tca_utc", alt.Tooltip("miss_km:Q", format=".2f"), alt.Tooltip("rel_speed_kms:Q", format=".2f")]).properties(height=260), width="stretch")
    st.dataframe(ev.drop(columns=["close", "hours"]).round(3), hide_index=True, width="stretch")
    g1, g2 = st.columns(2)
    for col, axis in ((g1, "along_km"), (g2, "cross_km")):
        col.altair_chart(alt.Chart(ev).mark_circle(size=40, color=INDIGO).encode(
            x=alt.X(f"{axis}:Q", scale=alt.Scale(domain=[-p["threshold_km"], p["threshold_km"]])),
            y=alt.Y("radial_km:Q", scale=alt.Scale(domain=[-p["threshold_km"], p["threshold_km"]])), tooltip=["name", "radial_km", "along_km", "cross_km"]).properties(height=320), width="stretch")
st.caption(f"Source: `{p['source']}`")
st.subheader("Checks")
V = data.validation()
sk, bf, g = V["skyfield"]["value"], V["brute"]["value"], V["grid"]["value"]
st.markdown(f"- Skyfield: {sk['n']} approaches, largest differences {sk['dt'] * 1000:.1f} ms and {sk['dm'] * 1000:.0f} mm.\n"
            f"- Brute force over {bf['objects']} objects: the planned 5 km recall check had nothing to test ({bf['below5']} passes); "
            f"the 20 km check added afterwards: {bf['below20']} passes, {bf['misses20']} missed.\n"
            f"- 10 s grid on the full catalogue: {g['n10']} events against {g['n30']}, agree: {g['agree']}.")
st.subheader("Limits")
for line in data.limits():
    st.markdown(f"- {line}")
