# dashreckon

**A render-level certification harness for AI-assembled dashboards.**

An AI agent can assemble a dashboard that *looks* right while its
numbers are wrong: a KPI that shows the mean where the sum was
required, two chart series quietly swapped, a figure that comes from
nowhere at all. Static validators check the code or the props; they
never check the rendered claim. dashreckon does: it renders the
assembled dashboard in headless Chromium, extracts the values
actually displayed, and checks them against the data ground truth in
a spec manifest. Every verdict carries evidence — a screenshot of
the rendered dashboard and an extracted-value ledger. No verdict
rests on source text alone.

## What it checks

- **KPI values** — each KPI card displays the value the spec
  declares for it.
- **Aggregations** — a KPI displays the aggregation it claims over
  its source column (a mean shown where the spec requires the sum
  fails).
- **Invented data** — every displayed figure (KPI, table number,
  chart value) must be derivable from the spec's source dataset: a
  data cell, a declared value, or a declared aggregation. A figure
  derivable from nothing is flagged `INVENTED`.
- **Table values** — the displayed table numbers equal the spec's
  rows, in order.
- **Series binding** — the chart's rendered (series, category,
  value) points equal the spec's series-to-values mapping; swapped
  or rebound series fail.
- **Chart type** — a pie chart over a temporal category axis
  (months, quarters, years) fails chart-type appropriateness.
- **Axis honesty** — a bar chart whose rendered axis minimum
  differs from the spec, or sits above zero, fails as a truncated
  axis.

Flags are reported with codes (`VALUE`, `AGG`, `INVENTED`, `TABLE`,
`SERIES`, `CHARTTYPE`, `AXIS`) and a plain-language detail each. A
dashboard with no flags is certified **PASS**.

## Install

Python 3.11+, standard library only — no runtime dependencies.

```bash
pip install -e .
```

dashreckon renders with a Chromium/Chrome binary, which it locates
in this order: the `--chrome` flag, the `DASHRECKON_CHROME`
environment variable, a local Playwright browser cache, then
`chromium` / `google-chrome` on `PATH`. Chromium is an external
tool you supply; it is not vendored or bundled (see
`THIRD_PARTY_NOTICES.md`).

## Usage

```bash
dashreckon certify --html dashboard.html --manifest spec.json \
    --out evidence/
```

This writes `evidence/<id>.ledger.json` (the verdict, flags, and
every extracted value) and `evidence/<id>.png` (the rendered
screenshot), prints the verdict record, and exits 0 on PASS, 1 on
FAIL, 2 on usage or rendering errors.

```bash
dashreckon demo
```

runs the bundled 19-dashboard battery (4 clean, 5 with an invented
figure, 10 with seeded defects) and prints the measured aggregates.
An end-to-end example ships in `examples/` (a sales dashboard and
its manifest).

## Manifest format

The manifest is the ground-truth side of the certification — what
the dashboard was supposed to show:

```json
{
  "id": "sales-overview",
  "title": "Sales Overview",
  "dataset": [[300, 10], [100, 10], [120, 10], [80, 10]],
  "kpis": [
    {"label": "Total Revenue", "value": 600, "agg": "sum", "col": 0},
    {"label": "Total Orders", "value": 40, "agg": "sum", "col": 1},
    {"label": "Regions", "value": 4, "agg": "count", "col": 0}
  ],
  "table_rows": [["North", 300, 10], ["South", 100, 10],
                 ["East", 120, 10], ["West", 80, 10]],
  "chart": {"type": "bar", "series": {"Revenue": [300, 100, 120, 80]},
            "categories": ["North", "South", "East", "West"],
            "axis_min": 0}
}
```

- `dataset`: the source data rows (numeric columns) the dashboard
  was assembled from.
- `kpis`: each KPI's label, expected displayed value, the
  aggregation it claims (`sum`, `mean`, `count`) and the dataset
  column it aggregates.
- `table_rows`: rows as displayed — a label cell followed by
  numeric cells.
- `chart.series`: an ordered mapping of series name to values.
  Values pair with `categories` sequentially across series in
  order: the first series takes the first categories, the next
  series the following ones.

**Extraction contract.** Extraction reads the text labels a
rendered dashboard displays, located by class hooks: `kpi-label` /
`kpi-value` on KPI cards, `num` on numeric table cells,
`chart-value` with `chart-cat` and `series-name` for chart points,
`axis-min` for the axis minimum, and a `chart` class (with `pie`
for pie charts) on the chart element. Data-labelled dashboard
components render this way; values drawn only as bar geometry with
no text label are outside the contract.

## Measured results (2026-12-06 probe)

The harness was validated before release on a frozen 19-dashboard
battery (design and bars fixed before any measurement):

| Prong | Bar | Measured |
|---|---|---|
| Rendered-value extraction (clean) | ≥ 95% | 60/60 = 100% |
| Invented-data detection | 100% of seeded | 5/5 = 100% |
| Defect discrimination | ≥ 90% caught, 0 false failures | 9/10 = 90%, 0/4 false |
| Evidence completeness | 100% | 19/19 |

The one defect not caught is instructive: in `defect-swap-3` the
series values are uniform (250, 250, 250, 250), so swapping the
series produces a rendered dashboard observationally identical to
the correct one — the rendered claim is in fact true. It is
recorded as a miss in `DEMO_RESULTS.md`, not repaired by altering
the fixture. Reproduce the battery with `python3 demo/run_demo.py`
or `dashreckon demo`.

## Honest scope

- dashreckon certifies **rendered values against a spec** — it
  checks that the numbers a dashboard displays are the numbers its
  data and spec require. It does not judge whether the spec itself
  was the right analysis, and it does not measure how well an agent
  assembles dashboards.
- The demonstration battery was assembled by a **deterministic
  generator**, not a live LLM agent: a disclosed substitution. The
  probe measured the harness (extraction + detection), which is the
  claim this tool makes; agent assembly skill was not measured.
- Detection is **deterministic rules over rendered text labels**,
  within the extraction contract above. There is no machine
  learning, no geometry reading, and no claim to catch defect
  classes beyond the checks listed.
- The fixture dashboards are self-contained HTML in the visual
  idiom of MIT/Apache-licensed dashboard components (stat cards,
  tables, SVG charts with data labels) — original in-tree fixtures,
  not third-party component installs.

## License

MIT — see `LICENSE`. The compliance record for this deliverable is
in `COMPLIANCE.md`; the name-collision check is in `NAME_CHECK.md`.
