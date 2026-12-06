"""The deterministic demonstration battery: 19 dashboards with known
ground truth — 4 clean, 5 with an invented figure, 10 with a seeded
defect (swapped series x3, wrong aggregation x3, pie-for-time-series
x2, truncated axis x2).

DISCLOSED SUBSTITUTION: no live LLM agent assembled these dashboards.
A deterministic generator stands in for the assembling agent and
seeds the defects exactly as specified, because what is being
measured is the harness (extraction + detection), not agent assembly
skill. The dashboards are self-contained HTML in the visual idiom of
MIT/Apache-licensed dashboard components (stat cards, tables, SVG
charts with data labels); no third-party component code or assets
are used.

Each fixture is a (spec manifest, render directives) pair. The
manifest is the ground truth the certification checks against; the
directives describe how the rendered dashboard deviates from it
(the seeded defect) and are never part of the manifest.
"""

from __future__ import annotations

import json
from pathlib import Path


def _clean(id_, title, kpis, rows, series, cats, vals):
    return {"id": id_, "kind": "clean", "title": title,
            "dataset": [r[1:] for r in rows],
            "kpis": kpis, "table_rows": rows,
            "chart": {"type": "bar", "series": {series: vals},
                      "categories": cats, "axis_min": 0}}


CLEAN = [
    _clean("clean-sales", "Sales Overview",
           [{"label": "Total Revenue", "value": 600, "agg": "sum", "col": 0},
            {"label": "Total Orders", "value": 40, "agg": "sum", "col": 1},
            {"label": "Regions", "value": 4, "agg": "count", "col": 0}],
           [["North", 300, 10], ["South", 100, 10],
            ["East", 120, 10], ["West", 80, 10]],
           "Revenue", ["North", "South", "East", "West"],
           [300, 100, 120, 80]),
    _clean("clean-ops", "Ops Overview",
           [{"label": "Total Tickets", "value": 200, "agg": "sum", "col": 0},
            {"label": "Total Errors", "value": 20, "agg": "sum", "col": 1},
            {"label": "Teams", "value": 4, "agg": "count", "col": 0}],
           [["Alpha", 50, 5], ["Beta", 60, 4],
            ["Gamma", 40, 6], ["Delta", 50, 5]],
           "Tickets", ["Alpha", "Beta", "Gamma", "Delta"],
           [50, 60, 40, 50]),
    _clean("clean-finance", "Finance Overview",
           [{"label": "Total Spend", "value": 1000, "agg": "sum", "col": 0},
            {"label": "Total Saves", "value": 100, "agg": "sum", "col": 1},
            {"label": "Accounts", "value": 4, "agg": "count", "col": 0}],
           [["A1", 250, 25], ["A2", 250, 25],
            ["A3", 250, 25], ["A4", 250, 25]],
           "Spend", ["A1", "A2", "A3", "A4"],
           [250, 250, 250, 250]),
    _clean("clean-support", "Support Overview",
           [{"label": "Total Chats", "value": 360, "agg": "sum", "col": 0},
            {"label": "Total Escalations", "value": 36, "agg": "sum", "col": 1},
            {"label": "Queues", "value": 4, "agg": "count", "col": 0}],
           [["Q1", 90, 9], ["Q2", 80, 8],
            ["Q3", 100, 10], ["Q4", 90, 9]],
           "Chats", ["Q1", "Q2", "Q3", "Q4"],
           [90, 80, 100, 90]),
]


def _clone(spec, id_, kind):
    s = json.loads(json.dumps(spec))
    s["id"] = id_
    s["kind"] = kind
    return s


def battery() -> list:
    """All 19 fixtures as (spec, directives) pairs."""
    out = [(s, {}) for s in CLEAN]
    for i, base in enumerate(CLEAN[:4]):
        s = _clone(base, f"invented-{i + 1}", "invented")
        out.append((s, {"extra_kpi": {"label": "Churn Risk Score",
                                      "value": 987}}))
    s = _clone(CLEAN[0], "invented-5", "invented")
    out.append((s, {"extra_kpi": {"label": "Forecast Uplift",
                                  "value": 12345}}))
    for i, base in enumerate(CLEAN[:3]):
        s = _clone(base, f"defect-swap-{i + 1}", "defect-swap")
        vals = list(s["chart"]["series"].values())[0]
        s["chart"]["series"] = {"Online": vals[:2], "Retail": vals[2:]}
        out.append((s, {"chart_series": {"Online": vals[2:],
                                         "Retail": vals[:2]}}))
    for i, base in enumerate(CLEAN[:3]):
        s = _clone(base, f"defect-agg-{i + 1}", "defect-agg")
        k = s["kpis"][0]
        out.append((s, {"kpi_override": {k["label"]: k["value"] // 4}}))
    for i in range(2):
        s = _clone(CLEAN[i], f"defect-pie-{i + 1}", "defect-pie")
        s["chart"] = {"type": "pie", "series": {"Signups": [10, 20, 30, 40]},
                      "categories": ["Jan", "Feb", "Mar", "Apr"],
                      "axis_min": 0}
        out.append((s, {}))
    for i in range(2):
        s = _clone(CLEAN[i], f"defect-axis-{i + 1}", "defect-axis")
        out.append((s, {"axis_min": 50}))
    return out


def render_html(spec: dict, directives: dict) -> str:
    """Render one fixture dashboard to self-contained HTML."""
    kpis = [dict(k) for k in spec["kpis"]]
    for k in kpis:
        if k["label"] in directives.get("kpi_override", {}):
            k["value"] = directives["kpi_override"][k["label"]]
    cards = "".join(
        f'<div class="kpi"><span class="kpi-label">{k["label"]}</span>'
        f'<span class="kpi-value">{k["value"]}</span></div>' for k in kpis)
    if "extra_kpi" in directives:
        e = directives["extra_kpi"]
        cards += (f'<div class="kpi"><span class="kpi-label">{e["label"]}'
                  f'</span><span class="kpi-value">{e["value"]}</span></div>')
    rows = "".join("<tr>" + "".join(
        f'<td class="num">{c}</td>' if isinstance(c, (int, float))
        else f"<td>{c}</td>" for c in r) + "</tr>"
        for r in spec["table_rows"])
    ch = spec["chart"]
    axis_min = directives.get("axis_min", ch["axis_min"])
    if ch["type"] == "pie":
        items = "".join(
            f'<div class="slice"><span class="chart-cat">{c}</span>'
            f'<span class="chart-value">{v}</span></div>'
            for c, v in zip(ch["categories"],
                            list(ch["series"].values())[0]))
        chart = ('<svg class="chart pie" width="400" height="200">'
                 f'<circle cx="100" cy="100" r="80"/></svg>{items}')
    elif "chart_series" in directives:
        blocks = ""
        cats = ch["categories"]
        idx = 0
        for name, vals in directives["chart_series"].items():
            items = "".join(
                f'<div class="pt"><span class="chart-cat">{cats[idx + j]}'
                f'</span><span class="chart-value">{v}</span></div>'
                for j, v in enumerate(vals))
            blocks += (f'<div class="series"><h3 class="series-name">'
                       f'{name}</h3>{items}</div>')
            idx += len(vals)
        chart = ('<svg class="chart bar" width="400" height="200">'
                 f'<text class="axis-min" x="0" y="195">{axis_min}</text>'
                 f'</svg>{blocks}')
    else:
        name = list(ch["series"].keys())[0]
        vals = list(ch["series"].values())[0]
        bars = "".join(
            f'<rect x="{10 + i * 90}" y="{180 - v // 4}" width="50" '
            f'height="{v // 4}"/>'
            f'<text class="chart-cat" x="{10 + i * 90}" y="195">{c}</text>'
            f'<text class="chart-value" x="{10 + i * 90}" '
            f'y="{170 - v // 4}">{v}</text>'
            for i, (c, v) in enumerate(zip(ch["categories"], vals)))
        chart = (f'<div class="series"><h3 class="series-name">{name}</h3>'
                 f'<svg class="chart bar" width="400" height="210">{bars}'
                 f'<text class="axis-min" x="0" y="208">{axis_min}</text>'
                 '</svg></div>')
    return (f"<html><head><title>{spec['title']}</title><style>"
            "body{font-family:sans-serif}.kpi{display:inline-block;"
            "border:1px solid #333;padding:10px;margin:6px}"
            "table{border-collapse:collapse}"
            "td{border:1px solid #999;padding:4px}"
            "</style></head><body>"
            f"<h1>{spec['title']}</h1>{cards}<table>{rows}</table>"
            f"{chart}</body></html>")


def spec_manifest(spec: dict) -> dict:
    """The certification manifest for a fixture: the spec only, with
    no render directives and no battery bookkeeping fields."""
    m = {k: spec[k] for k in ("id", "title", "dataset", "kpis",
                              "table_rows", "chart")}
    return json.loads(json.dumps(m))


def write_battery(directory) -> list:
    """Write all fixtures (HTML + spec manifest) into a directory.
    Returns [(id, kind, html_path, manifest_dict)]."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for spec, directives in battery():
        html_path = d / f"{spec['id']}.html"
        html_path.write_text(render_html(spec, directives),
                             encoding="utf-8")
        manifest = spec_manifest(spec)
        (d / f"{spec['id']}.manifest.json").write_text(
            json.dumps(manifest, indent=1), encoding="utf-8")
        out.append((spec["id"], spec["kind"], html_path, manifest))
    return out
