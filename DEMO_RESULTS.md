# Demonstration results — dashreckon

The pre-release validation battery, run under a design and pass
bars frozen before any measurement (2026-12-06). The battery is
19 dashboards with known ground truth: 4 clean, 5 with an invented
figure, 10 with seeded defects (swapped series x3, wrong
aggregation x3, pie-for-time-series x2, truncated axis x2).

| Prong | Bar | Measured | Verdict |
|---|---|---|---|
| 1. Rendered-value extraction integrity (clean) | >=95% | 60/60 = 100% | PASS |
| 2. Invented-data detection | 100% of seeded | 5/5 = 100% | PASS |
| 3. Defect discrimination | >=90% caught, 0 false failures on clean | 9/10 = 90%; 0/4 false | PASS (at bar) |
| 4. Evidence completeness | 100% screenshot + ledger | 19/19 | PASS |

Per-fixture verdicts (reproduce with `python3 demo/run_demo.py`):

- Clean (4): clean-sales, clean-ops, clean-finance, clean-support —
  all PASS, no flags. Extraction integrity is counted on these:
  15 displayed values each (3 KPI cards, 8 table numerics, 4 chart
  data labels), 60/60 matched ground truth.
- Invented (5): invented-1..5 — all FAIL with `INVENTED` (a "Churn
  Risk Score" of 987 on four dashboards, a "Forecast Uplift" of
  12345 on one; neither figure is derivable from the spec dataset).
- Defects (10): defect-swap-1, defect-swap-2 FAIL with `SERIES`;
  defect-agg-1..3 FAIL with `AGG` (and `VALUE`); defect-pie-1..2
  FAIL with `CHARTTYPE`; defect-axis-1..2 FAIL with `AXIS`.
  **defect-swap-3 PASSes — the recorded miss.** Its series values
  are uniform (250, 250, 250, 250), so swapping the series produces
  a rendered dashboard observationally identical to the correct
  one; the rendered claim is in fact true. Recorded as a miss
  against the seeded count (9/10 = 90%, at the bar, not above it)
  and as a fixture-design lesson: swap seeds require non-uniform
  values to be a real defect. No fixture was altered and no re-run
  was performed after results were seen.

Disclosed substitutions (also in the README's Honest scope):

1. No live LLM agent assembly: a deterministic generator stood in
   for the assembling agent and seeded defects exactly as
   specified. The battery measures the harness (extraction +
   detection), not agent assembly skill.
2. Fixture dashboards are self-contained HTML in the visual idiom
   of MIT/Apache-licensed dashboard components, not literal
   component-library installs.
3. Chart values are extracted from rendered data labels / SVG text
   (as dashboards with data labels display them), not from bar
   geometry.

Full probe record: the 2026-12-06 dashreckon probe record in the
author's programme files (design frozen before measurement; no
amendments).
