/* Orbit conjunction screen dashboard. Data: window.DATA, built from results/ by dashboard/build.py. */
(function () {
  "use strict";
  var D = window.DATA, NS = "http://www.w3.org/2000/svg", CLOSE = 2;
  function $(s) { return document.querySelector(s); }
  function el(tag, attrs, text) { var n = document.createElement(tag); Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); }); if (text != null) n.textContent = text; return n; }
  function sv(tag, attrs, text) { var n = document.createElementNS(NS, tag); Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); }); if (text != null) n.textContent = text; return n; }
  function f(v, d) { return Number(v).toFixed(d); }
  function src() {
    var d = el("div", { class: "src" }), seen = [];
    Array.prototype.forEach.call(arguments, function (it) { var s = typeof it === "string" ? it : it.source + (it.path && it.path !== "*" ? " → " + it.path : ""); if (seen.indexOf(s) < 0) seen.push(s); });
    d.append("Source: "); seen.forEach(function (s, i) { if (i) d.append("; "); d.appendChild(el("code", null, s)); });
    return d;
  }
  function svg(box, W, H, label) { box.textContent = ""; var s = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": label }); box.appendChild(s); return s; }
  function tipFor(box) {
    var t = el("div", { class: "tip", role: "status" }); box.appendChild(t);
    return function (x, y, text, W) {
      if (text == null) { t.classList.remove("on"); return; }
      var k = box.querySelector("svg").getBoundingClientRect().width / W;
      t.textContent = text; t.style.left = Math.min(Math.max(14 + x * k - box.scrollLeft, 120), box.clientWidth - 120) + "px"; t.style.top = 14 + y * k + "px"; t.classList.add("on");
    };
  }
  var P = D.primaries, cur = P[0];
  var iss = P.filter(function (p) { return p.norad === 25544; })[0];
  var all = 0; P.forEach(function (p) { all += p.events.length; });
  $("#lede").textContent = "Each of " + P.length + " spacecraft was screened against " + iss.screened.toLocaleString("en-US") +
    " public satellite orbits for " + iss.days + " days from " + iss.start_utc.slice(0, 10) + ", flagging every pass closer than " + iss.threshold_km +
    " km. The orbits are public two-line element sets with no uncertainty attached, so these are screening numbers, not collision risks.";

  P.forEach(function (p) {
    var b = el("button", { type: "button", "aria-pressed": p === cur ? "true" : "false" });
    b.appendChild(el("b", null, p.label));
    var uniq = {}; p.events.forEach(function (e) { uniq[e.norad] = 1; });
    b.appendChild(el("span", null, p.events.length + " approach" + (p.events.length === 1 ? "" : "es") + " by " + Object.keys(uniq).length + " object" + (Object.keys(uniq).length === 1 ? "" : "s")));
    b.addEventListener("click", function () { cur = p; document.querySelectorAll("#pick button").forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); }); render(); });
    $("#pick").appendChild(b);
  });

  var sortKey = "hours", sortDir = 1;
  function render() {
    var p = cur, ev = p.events, uniq = {}; ev.forEach(function (e) { uniq[e.norad] = (uniq[e.norad] || 0) + 1; });
    var closest = ev.reduce(function (a, e) { return !a || e.miss_km < a.miss_km ? e : a; }, null);
    var fx = $("#facts"); fx.textContent = "";
    [["Approaches below " + p.threshold_km + " km", ev.length], ["Different objects", Object.keys(uniq).length],
     ["Closest", closest ? f(closest.miss_km, 2) + " km" : "none"], ["Spacecraft TLE age at start", f(p.primary_tle_age_days, 1) + " days"]].forEach(function (x) {
      var s = el("span"); s.appendChild(el("b", null, String(x[1]))); s.append(" " + x[0]); fx.appendChild(s);
    });
    var rep = Object.keys(uniq).filter(function (k) { return uniq[k] > 1; }).length;
    $("#tl-note").textContent = rep ? rep + " objects come back on successive orbits: their orbits nearly cross the spacecraft's, so the same object passes again about every revolution, a little further along each time." : "";
    timeline(p); table(p); geometry(p);
  }

  function timeline(p) {
    var box = $("#timeline"), W = 1080, H = 260, m = { l: 52, r: 14, t: 14, b: 34 };
    var s = svg(box, W, H, "Close approaches over time with miss distance, " + p.label);
    var x = function (h) { return m.l + h / (p.days * 24) * (W - m.l - m.r); }, y = function (v) { return H - m.b - v / p.threshold_km * (H - m.t - m.b); };
    for (var v = 0; v <= p.threshold_km; v += 2) { s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), class: "grid" })); s.appendChild(sv("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, v + " km")); }
    for (var d = 0; d <= p.days * 24; d += 12) s.appendChild(sv("text", { x: x(d), y: H - 10, "text-anchor": "middle" }, "+" + d + " h"));
    var tip = tipFor(box);
    p.events.forEach(function (e) {
      var c = e.miss_km < CLOSE, cx = x(e.hours), cy = y(e.miss_km);
      var g = sv("circle", { cx: cx, cy: cy, r: c ? 5 : 3.5, fill: c ? "var(--amber)" : "var(--indigo)", stroke: "#fff", "stroke-width": 1.2, tabindex: 0,
        "aria-label": e.name + " " + e.tca_utc + " " + f(e.miss_km, 2) + " km" });
      var show = function () { tip(cx, cy, e.name + ", " + e.tca_utc.replace("T", " ").slice(0, 19) + " UTC: " + f(e.miss_km, 2) + " km at " + f(e.rel_speed_kms, 1) + " km/s", W); };
      g.addEventListener("mouseenter", show); g.addEventListener("focus", show); g.addEventListener("mouseleave", function () { tip(); }); g.addEventListener("blur", function () { tip(); });
      s.appendChild(g);
    });
  }

  var COLS = [["tca_utc", "Time of closest approach (UTC)"], ["name", "Object"], ["miss_km", "Miss (km)"], ["rel_speed_kms", "Speed (km/s)"],
    ["radial_km", "Radial (km)"], ["along_km", "Along (km)"], ["cross_km", "Cross (km)"], ["tle_age_days", "TLE age (days)"]];
  function table(p) {
    var t = $("#ev-table"); t.textContent = "";
    var tr = el("tr"); COLS.forEach(function (c) {
      var th = el("th", { scope: "col", tabindex: 0, "aria-sort": (sortKey === c[0] || (sortKey === "hours" && c[0] === "tca_utc")) ? (sortDir > 0 ? "ascending" : "descending") : "none" }, c[1]);
      var go = function () { var k = c[0] === "tca_utc" ? "hours" : c[0]; sortDir = sortKey === k ? -sortDir : 1; sortKey = k; table(p); };
      th.addEventListener("click", go); th.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
      tr.appendChild(th);
    });
    var th = el("thead"); th.appendChild(tr); t.appendChild(th);
    var rows = p.events.slice().sort(function (a, b) { var x = a[sortKey], y = b[sortKey]; return (x > y ? 1 : x < y ? -1 : 0) * sortDir; });
    var tb = el("tbody");
    rows.forEach(function (e) {
      var r = el("tr", e.miss_km < CLOSE ? { class: "close" } : null);
      [e.tca_utc.replace("T", " ").slice(0, 21), e.name + " (" + e.norad + ")", f(e.miss_km, 2), f(e.rel_speed_kms, 2), f(e.radial_km, 2), f(e.along_km, 2), f(e.cross_km, 2), f(e.tle_age_days, 1)]
        .forEach(function (v) { r.appendChild(el("td", null, v)); });
      tb.appendChild(r);
    });
    if (!rows.length) { var r = el("tr"); r.appendChild(el("td", { colspan: 8 }, "No approach below the threshold.")); tb.appendChild(r); }
    t.appendChild(tb);
    $("#ev-src").textContent = ""; $("#ev-src").appendChild(src(p.source));
  }

  function geometry(p) {
    [["#geo-ra", "along_km", "Along-track (km, direction of flight)"], ["#geo-rc", "cross_km", "Cross-track (km, out of the orbit plane)"]].forEach(function (g) {
      var box = $(g[0]), W = 520, H = 440, m = { l: 50, r: 14, t: 14, b: 44 }, L = p.threshold_km;
      var s = svg(box, W, H, "Radial against " + g[2]);
      var cx0 = (m.l + W - m.r) / 2, cy0 = (m.t + H - m.b) / 2, sc = Math.min(W - m.l - m.r, H - m.t - m.b) / (2 * L);
      var x = function (v) { return cx0 + v * sc; }, y = function (v) { return cy0 - v * sc; };
      for (var v = -L; v <= L; v += 5) {
        s.appendChild(sv("line", { x1: x(v), x2: x(v), y1: y(L), y2: y(-L), class: "grid" })); s.appendChild(sv("line", { x1: x(-L), x2: x(L), y1: y(v), y2: y(v), class: "grid" }));
        s.appendChild(sv("text", { x: x(v), y: y(-L) + 16, "text-anchor": "middle" }, v)); s.appendChild(sv("text", { x: x(-L) - 6, y: y(v) + 4, "text-anchor": "end" }, v));
      }
      s.appendChild(sv("circle", { cx: x(0), cy: y(0), r: L * sc, fill: "none", stroke: "var(--slate)", "stroke-dasharray": "4 4" }));
      s.appendChild(sv("path", { d: "M" + (x(0) - 6) + " " + y(0) + "h12M" + x(0) + " " + (y(0) - 6) + "v12", stroke: "var(--ink)", "stroke-width": 2 }));
      p.events.forEach(function (e) {
        var c = sv("circle", { cx: x(e[g[1]]), cy: y(e.radial_km), r: 3.5, fill: e.miss_km < CLOSE ? "var(--amber)" : "var(--indigo)", "fill-opacity": 0.75 });
        c.appendChild(sv("title", null, e.name + ": radial " + f(e.radial_km, 2) + ", along " + f(e.along_km, 2) + ", cross " + f(e.cross_km, 2) + " km"));
        s.appendChild(c);
      });
      s.appendChild(sv("text", { x: cx0, y: H - 6, "text-anchor": "middle" }, g[2]));
      s.appendChild(sv("text", { transform: "translate(14 " + cy0 + ") rotate(-90)", "text-anchor": "middle" }, "Radial (km, up)"));
    });
  }

  (function distribution() {
    var Dd = D.distribution.value, box = $("#dist"), W = 1080, H = 300, m = { l: 56, r: 16, t: 14, b: 40 };
    var pts = Dd.edges.map(function (e, i) { return [e, Dd.counts[i]]; }).filter(function (q) { return q[1] > 0; });
    $("#dist-text").textContent = "Over the same " + iss.days + " days with a wider " + Dd.threshold + " km net, the ISS had " + Dd.miss.length +
      " approaches. The count inside a distance d grows about as d to the power " + f(Dd.exponent, 1) +
      " here. Objects crossing at random would give a power near 2; with this few events and a catalogue concentrated in shells, that is a rough sanity check, not a measurement.";
    var s = svg(box, W, H, "Cumulative number of ISS approaches against miss distance, log scales");
    var lx = function (v) { return Math.log10(v); }, x0 = lx(2), x1 = lx(Dd.threshold * 1.05), y0 = 0, y1 = lx(Math.max.apply(null, Dd.counts) * 1.3);
    var x = function (v) { return m.l + (lx(v) - x0) / (x1 - x0) * (W - m.l - m.r); }, y = function (v) { return H - m.b - (lx(v) - y0) / (y1 - y0) * (H - m.t - m.b); };
    [1, 2, 5, 10, 20, 50, 100].forEach(function (c) { if (lx(c) <= y1) { s.appendChild(sv("line", { x1: m.l, x2: W - m.r, y1: y(c), y2: y(c), class: "grid" })); s.appendChild(sv("text", { x: m.l - 8, y: y(c) + 4, "text-anchor": "end" }, c)); } });
    Dd.edges.forEach(function (e) { s.appendChild(sv("text", { x: x(e), y: H - m.b + 16, "text-anchor": "middle" }, e + " km")); });
    var last = pts[pts.length - 1], ref = [[pts[0][0], last[1] * Math.pow(pts[0][0] / last[0], 2)], [last[0], last[1]]];
    s.appendChild(sv("line", { x1: x(ref[0][0]), y1: y(ref[0][1]), x2: x(ref[1][0]), y2: y(ref[1][1]), stroke: "var(--slate)", "stroke-dasharray": "5 4" }));
    s.appendChild(sv("text", { x: x(ref[0][0]) + 6, y: y(ref[0][1]) + 14 }, "slope of d², for reference"));
    s.appendChild(sv("polyline", { points: pts.map(function (q) { return x(q[0]) + "," + y(q[1]); }).join(" "), fill: "none", stroke: "var(--indigo)", "stroke-width": 2 }));
    pts.forEach(function (q) { var c = sv("circle", { cx: x(q[0]), cy: y(q[1]), r: 4, fill: "var(--indigo)", stroke: "#fff", "stroke-width": 1.5 }); c.appendChild(sv("title", null, q[1] + " approaches closer than " + q[0] + " km")); s.appendChild(c); });
    s.appendChild(sv("text", { x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle" }, "approaches closer than d (cumulative), log scales"));
    $("#dist-src").appendChild(src(D.distribution));
  })();

  (function checks() {
    var V = D.validation, sk = V.skyfield.value, bf = V.brute.value, g = V.grid.value;
    var cards = [
      ["Same answer as Skyfield", sk.met, sk.n + " approaches recomputed with Skyfield. Largest differences: " + f(sk.dt * 1000, 1) + " ms in time and " + f(sk.dm * 1000, 0) +
        " mm in distance. Skyfield uses the same SGP4 code, so this checks the search, not the orbit model."],
      ["Nothing missed by a brute-force scan", bf.met, bf.objects + " objects scanned every 2 s with no shortcut. The planned check (no miss below 5 km) tested nothing: there was no such pass that day (" +
        bf.below5 + "). A check added afterwards at 20 km: " + bf.below20 + " passes, " + bf.misses20 + " missed. Consistency failures: " + bf.failures + "."],
      ["Same events on a finer time grid", g.agree, "The full catalogue screened again every 10 s instead of 30 s: " + g.n10 + " events against " + g.n30 +
        ", the same objects, times within " + f(g.dt * 1000, 1) + " ms and distances within " + f(g.dm * 1e6, 0) + " mm."]];
    cards.forEach(function (c, i) {
      var d = el("div", { class: "check" + (i === 1 ? " warn" : "") });
      d.appendChild(el("h3", null, c[0])); d.appendChild(el("p", { class: "verdict" }, c[1] ? "Criterion met" : "Criterion not met")); d.appendChild(el("p", null, c[2]));
      $("#check-cards").appendChild(d);
    });
    $("#check-src").appendChild(src(V.skyfield, V.brute, V.grid));
    $("#co").textContent = P.map(function (p) { return p.label + ": " + (p.co_orbiting.length ? p.co_orbiting.join(", ") : "none"); }).join(". ") + ".";
  })();
  D.limits.forEach(function (l) { $("#limits-list").appendChild(el("li", null, l)); });
  render();
})();
