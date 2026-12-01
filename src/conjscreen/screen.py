"""Screening of close approaches between a primary satellite and a catalogue.

Method
------
1. Propagate the primary and every catalogue object with SGP4 (the ``sgp4`` package) on a fixed time grid
   (default 30 s) in the TEME frame.
2. For each object, a pair is a *candidate* where the sampled distance d_i satisfies
   d_i - v_rel,i * step / 2 < threshold. The relative speed bound makes this a guaranteed gate for
   straight-line motion within one step: the true distance cannot fall below d_i - v_rel * step / 2 in the
   half step either side of a sample. Curvature of the orbit over 30 s is small against the margin used.
3. Each candidate is refined: golden-section search on the distance inside the bracket of the neighbouring
   samples, with SGP4 re-evaluated at each trial time.
3b. Objects that stay inside the threshold for more than half the window (docked modules and the like)
   are listed as co-orbiting and not screened as approaches.
3c. If SGP4 fails for an object part of the way through the window (typically a satellite re-entering), its
   samples up to the failure are still screened; the failed samples are ignored (v0.2.0; v0.1.0 skipped the
   whole object).
4. Events closer than the threshold are reported with the time of closest approach (TCA), the miss distance,
   the relative speed, and the relative position in the primary's radial / along-track / cross-track frame.

Limits that matter more than the arithmetic: a TLE carries no uncertainty, and its position error is
typically hundreds of metres to a few kilometres at epoch and grows with age. A miss distance computed
here is a screening number, not a collision probability.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from sgp4.api import Satrec, SatrecArray, jday

SEC = 86400.0


def jd_pair(year, month, day, hour=0, minute=0, second=0.0):
    """Julian date as the (jd, fr) pair that sgp4 expects."""
    return jday(year, month, day, hour, minute, second)


def utc_from_jd(jd, fr):
    """ISO string (UTC, whole seconds plus tenths) for a Julian date pair."""
    import datetime as _dt
    tenths = round(((jd - 2440587.5) + fr) * SEC * 10)  # round once, so 59.97 s becomes the next minute, not 59.0
    whole, frac = divmod(tenths, 10)
    d = _dt.datetime(1970, 1, 1) + _dt.timedelta(seconds=int(whole))
    return d.strftime("%Y-%m-%dT%H:%M:%S") + f".{int(frac)}Z"


def tle_epoch_jd(sat: Satrec):
    return sat.jdsatepoch + sat.jdsatepochF


def load_tles(path):
    """Parse a 3-line TLE file. Returns a list of (name, line1, line2). Lines that do not parse are skipped."""
    lines = [ln.rstrip("\r\n") for ln in open(path, encoding="utf-8", errors="replace")]
    out = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].startswith("1 ") and lines[i + 1].startswith("2 "):
            name = f"NORAD {lines[i][2:7].strip()}"
            out.append((name, lines[i], lines[i + 1]))
            i += 2
        elif i + 2 < len(lines) and lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 "):
            out.append((lines[i].strip(), lines[i + 1], lines[i + 2]))
            i += 3
        else:
            i += 1
    return out


@dataclass
class Catalogue:
    names: list
    norad: list
    sats: list
    line1: list = field(default_factory=list)
    line2: list = field(default_factory=list)

    @classmethod
    def from_file(cls, path):
        names, norad, sats, l1, l2 = [], [], [], [], []
        for name, a, b in load_tles(path):
            try:
                s = Satrec.twoline2rv(a, b)
            except Exception:
                continue
            names.append(name)
            norad.append(int(s.satnum))
            sats.append(s)
            l1.append(a)
            l2.append(b)
        return cls(names, norad, sats, l1, l2)

    def index_of(self, norad_id):
        return self.norad.index(int(norad_id))

    def __len__(self):
        return len(self.sats)


def _grid(start, days, step_s):
    jd0, fr0 = start
    n = int(round(days * SEC / step_s)) + 1
    off = np.arange(n) * step_s / SEC
    return np.full(n, jd0), fr0 + off, n


def rtn_of_relative(r1, v1, r2):
    """Position of object 2 relative to object 1 in object 1's radial / along-track / cross-track axes (km)."""
    r1 = np.asarray(r1, float)
    v1 = np.asarray(v1, float)
    dr = np.asarray(r2, float) - r1
    rhat = r1 / np.linalg.norm(r1)
    h = np.cross(r1, v1)
    nhat = h / np.linalg.norm(h)
    that = np.cross(nhat, rhat)
    return np.array([dr @ rhat, dr @ that, dr @ nhat])


def _pos_vel(sat, jd, fr):
    e, r, v = sat.sgp4(jd, fr)
    if e != 0:
        raise ValueError(f"sgp4 error {e}")
    return np.array(r), np.array(v)


def refine_pair(sat1, sat2, jd, fr_lo, fr_hi, tol_s=0.01):
    """Minimise the distance between two satellites for fr in [fr_lo, fr_hi] (days) by golden-section search.

    Returns (fr_tca, miss_km). A distance can have several local minima in a bracket only if the bracket is
    long; the brackets used here are two grid steps, shorter than a fifth of an orbit.
    """
    gr = (math.sqrt(5) - 1) / 2

    def dist(fr):
        r1, _ = _pos_vel(sat1, jd, fr)
        r2, _ = _pos_vel(sat2, jd, fr)
        return float(np.linalg.norm(r2 - r1))

    a, b = fr_lo, fr_hi
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    fc, fd = dist(c), dist(d)
    while (b - a) * SEC > tol_s:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = dist(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = dist(d)
    fr = (a + b) / 2
    return fr, dist(fr)


def screen(cat: Catalogue, primary_idx, start, days=3.0, step_s=30.0, threshold_km=10.0, chunk=250,
           skip_same_norad=True, co_orbiting_fraction=0.5, partial_errors=True, merge_s=60.0):
    """Screen one primary object against the whole catalogue.

    ``start`` is a (jd, fr) pair. Returns a dict with the event list (sorted by TCA) and the screening
    settings. Samples where SGP4 reports an error are ignored; with ``partial_errors=False`` (the v0.1.0
    behaviour) an object with an error at any grid time is skipped entirely. Events of the same object less
    than ``merge_s`` apart are merged, keeping the closest (guards against two equal neighbouring samples).
    """
    jds, frs, n = _grid(start, days, step_s)
    prim = cat.sats[primary_idx]
    arr1 = SatrecArray([prim])
    e1, r1, v1 = arr1.sgp4(jds, frs)
    if (e1 != 0).any():
        raise ValueError("SGP4 error for the primary object inside the window")
    r1, v1 = r1[0], v1[0]
    events = []
    co_orbiting = []
    n_err = 0
    n_partial = 0
    n_screened = 0
    idxs = [i for i in range(len(cat)) if not (skip_same_norad and cat.norad[i] == cat.norad[primary_idx])]
    for k in range(0, len(idxs), chunk):
        part = idxs[k:k + chunk]
        arr = SatrecArray([cat.sats[i] for i in part])
        e, r, v = arr.sgp4(jds, frs)
        badsample = e != 0
        anybad = badsample.any(axis=1)
        allbad = badsample.all(axis=1)
        bad = allbad if partial_errors else anybad
        n_err += int(bad.sum())
        n_partial += int((anybad & ~allbad).sum()) if partial_errors else 0
        d = np.linalg.norm(r - r1[None], axis=2)
        vrel = np.linalg.norm(v - v1[None], axis=2)
        d[badsample] = np.inf
        vrel[badsample] = 0.0
        gate = d - vrel * step_s / 2.0 < threshold_km
        gate[bad] = False
        # Co-orbiting objects (docked modules, a deployed pair still flying together) stay inside the
        # threshold for most of the window. They are not close approaches; list them separately.
        co = (d < threshold_km).mean(axis=1) > co_orbiting_fraction
        for row in np.nonzero(co & ~bad)[0]:
            co_orbiting.append(dict(norad=cat.norad[part[row]], name=cat.names[part[row]],
                                    max_dist_km=float(d[row].max())))
        gate[co] = False
        rows, cols = np.nonzero(gate)
        n_screened += len(part) - int(bad.sum())
        seen = set()
        for row, col in zip(rows, cols):
            # candidate sample: keep only local minima of the sampled distance within the gated run
            lo = max(col - 1, 0)
            hi = min(col + 1, n - 1)
            if d[row, col] > d[row, lo] or d[row, col] > d[row, hi]:
                continue
            if badsample[row, lo] or badsample[row, hi]:
                lo, hi = (col if badsample[row, lo] else lo), (col if badsample[row, hi] else hi)
                if lo == hi:
                    continue
            if (row, col) in seen:
                continue
            seen.add((row, col))
            sat2 = cat.sats[part[row]]
            f_lo = frs[lo]
            f_hi = frs[hi]
            try:
                fr, miss = refine_pair(prim, sat2, jds[0], f_lo, f_hi)
            except ValueError:
                continue
            if miss >= threshold_km:
                continue
            # events at the very edge of the window are clipped; mark them
            clipped = col == 0 or col == n - 1
            ra, va = _pos_vel(prim, jds[0], fr)
            rb, vb = _pos_vel(sat2, jds[0], fr)
            rtn = rtn_of_relative(ra, va, rb)
            events.append(dict(
                norad=cat.norad[part[row]], name=cat.names[part[row]], tca_jd=float(jds[0]), tca_fr=float(fr),
                tca_utc=utc_from_jd(jds[0], fr), miss_km=float(miss),
                rel_speed_kms=float(np.linalg.norm(vb - va)),
                radial_km=float(rtn[0]), along_km=float(rtn[1]), cross_km=float(rtn[2]),
                tle_age_days=float((jds[0] + fr) - tle_epoch_jd(sat2)),
                clipped=bool(clipped)))
    events.sort(key=lambda x: (x["tca_jd"] + x["tca_fr"]))
    merged = []
    for ev in events:
        prev = next((m for m in reversed(merged) if m["norad"] == ev["norad"]
                     and abs((m["tca_jd"] + m["tca_fr"]) - (ev["tca_jd"] + ev["tca_fr"])) * SEC < merge_s), None)
        if prev is None:
            merged.append(ev)
        elif ev["miss_km"] < prev["miss_km"]:
            merged[merged.index(prev)] = ev
    events = merged
    return dict(primary_norad=cat.norad[primary_idx], primary_name=cat.names[primary_idx],
                primary_tle_age_days=float((jds[0] + frs[0]) - tle_epoch_jd(prim)),
                start_utc=utc_from_jd(*start), days=days, step_s=step_s, threshold_km=threshold_km,
                objects_screened=n_screened, objects_skipped_sgp4_error=n_err,
                objects_partial_sgp4_error=n_partial, partial_errors=partial_errors, co_orbiting=co_orbiting, events=events)
