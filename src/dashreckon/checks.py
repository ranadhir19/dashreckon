"""The certification checks. Generic rules only — no per-dashboard
verdicts. Each flag is a dict ``{code, detail}``; a dashboard with no
flags is certified PASS.

- VALUE: a spec KPI is missing, or displays a number other than the
  value the spec declares for it.
- AGG: a KPI displays a number other than the aggregation it claims
  over its source column (for example a mean where the spec requires
  the sum).
- INVENTED: a displayed figure — an undeclared KPI, a table number or
  a chart value — that is derivable from nothing in the spec's source
  dataset (no cell, no declared value, no declared aggregation).
- TABLE: the displayed table numbers differ from the spec's rows.
- SERIES: the rendered chart's (series, category, value) points
  differ from the spec's series binding — swapped or rebound series.
- CHARTTYPE: a pie chart used for a temporal category axis (months,
  quarters, years) — a chart-type appropriateness failure.
- AXIS: the rendered bar-chart axis minimum differs from the spec,
  or is above zero (a truncated axis exaggerates differences).
"""

from __future__ import annotations

import re

from . import manifest as mf

_TEMPORAL = re.compile(
    r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*$"
    r"|^q[1-4]$|^(19|20)\d\d$",
    re.IGNORECASE)


def _num_eq(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) < 1e-9


def run_checks(manifest: dict, ex: dict) -> list:
    flags = []

    def flag(code, detail):
        flags.append({"code": code, "detail": detail})

    displayed_kpis = {}
    for label, value in ex["kpis"]:
        displayed_kpis.setdefault(label, value)
    derivable = mf.derivable_values(manifest)

    # KPI value + aggregation + provenance
    spec_labels = set()
    for kpi in manifest["kpis"]:
        spec_labels.add(kpi["label"])
        disp = displayed_kpis.get(kpi["label"])
        if disp is None:
            flag("VALUE", f"KPI '{kpi['label']}' not displayed")
            continue
        if not _num_eq(disp, kpi["value"]):
            flag("VALUE",
                 f"KPI '{kpi['label']}' displays {disp}, "
                 f"spec declares {kpi['value']}")
        expected_agg = mf.aggregate(manifest, kpi["agg"], kpi["col"])
        if not _num_eq(disp, expected_agg):
            flag("AGG",
                 f"KPI '{kpi['label']}' displays {disp}, but its "
                 f"declared {kpi['agg']} over column {kpi['col']} "
                 f"is {expected_agg}")
    for label, value in ex["kpis"]:
        if label not in spec_labels and value not in derivable:
            flag("INVENTED",
                 f"KPI '{label}' displays {value}, which is derivable "
                 "from nothing in the spec dataset")

    # Table values: sequence match + provenance
    expected_nums = mf.expected_table_numbers(manifest)
    if len(ex["table_numbers"]) != len(expected_nums) or any(
            not _num_eq(a, b)
            for a, b in zip(ex["table_numbers"], expected_nums)):
        flag("TABLE",
             f"displayed table numbers {ex['table_numbers']} differ "
             f"from spec rows {expected_nums}")
    dataset_cells = {c for row in manifest["dataset"] for c in row}
    for v in ex["table_numbers"]:
        if v not in dataset_cells:
            flag("INVENTED",
                 f"table displays {v}, which appears nowhere in the "
                 "spec dataset")

    # Chart: series binding, value provenance, type, axis
    expected_points = mf.expected_chart_points(manifest)
    series_names = list(manifest["chart"]["series"].keys())
    extracted_points = []
    for series, cat, value in ex["chart_points"]:
        if series is None and len(series_names) == 1:
            series = series_names[0]
        extracted_points.append((series, cat, value))
    if len(extracted_points) != len(expected_points) or any(
            s1 != s2 or c1 != c2 or not _num_eq(v1, v2)
            for (s1, c1, v1), (s2, c2, v2)
            in zip(extracted_points, expected_points)):
        flag("SERIES",
             f"rendered chart points {extracted_points} differ from "
             f"spec series binding {expected_points}")
    for _, _, value in extracted_points:
        if value not in derivable:
            flag("INVENTED",
                 f"chart displays {value}, which is derivable from "
                 "nothing in the spec dataset")

    cats = [c for _, c, _ in extracted_points]
    if ex["chart_type"] == "pie" and any(_TEMPORAL.match(str(c))
                                          for c in cats):
        flag("CHARTTYPE",
             "pie chart used for a temporal category axis "
             f"({cats})")
    chart = manifest["chart"]
    if ex["chart_type"] == "bar" and ex["axis_min"] is not None:
        if not _num_eq(ex["axis_min"], chart["axis_min"]):
            flag("AXIS",
                 f"bar chart axis minimum renders as {ex['axis_min']}, "
                 f"spec declares {chart['axis_min']}")
        elif float(ex["axis_min"]) > 0:
            flag("AXIS",
                 f"bar chart axis minimum is {ex['axis_min']} (> 0): "
                 "truncated axis")

    return flags


def value_integrity(manifest: dict, ex: dict) -> tuple:
    """(matched, total) displayed values that equal the spec's
    expectation, across KPIs, table numbers and chart points."""
    matched = total = 0
    displayed_kpis = dict(ex["kpis"])
    for kpi in manifest["kpis"]:
        total += 1
        if _num_eq(displayed_kpis.get(kpi["label"]), kpi["value"]):
            matched += 1
    expected_nums = mf.expected_table_numbers(manifest)
    total += len(expected_nums)
    matched += sum(1 for a, b in zip(ex["table_numbers"], expected_nums)
                   if _num_eq(a, b))
    expected_points = mf.expected_chart_points(manifest)
    series_names = list(manifest["chart"]["series"].keys())
    extracted_points = [
        (series_names[0] if s is None and len(series_names) == 1 else s,
         c, v) for s, c, v in ex["chart_points"]]
    total += len(expected_points)
    matched += sum(
        1 for (s1, c1, v1), (s2, c2, v2)
        in zip(extracted_points, expected_points)
        if s1 == s2 and c1 == c2 and _num_eq(v1, v2))
    return matched, total
