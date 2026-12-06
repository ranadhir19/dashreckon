"""Spec manifests: the ground-truth side of a certification.

A manifest declares what an assembled dashboard was supposed to show:

- ``dataset``: the source data as rows of numeric columns (the values
  the assembling agent was given);
- ``kpis``: the KPI cards it must display, each ``{label, value, agg,
  col}`` where ``agg`` is the aggregation the KPI claims over dataset
  column ``col`` (``sum``, ``mean`` or ``count``) and ``value`` is the
  expected displayed number;
- ``table_rows``: the table rows as displayed, first cell a row label,
  the remaining cells numeric;
- ``chart``: ``{type, series, categories, axis_min}`` — the chart type
  (``bar``, ``pie``, ...), an ordered mapping of series name to its
  values, the category labels, and the expected axis minimum. Series
  values pair with categories sequentially across series in order:
  the first series takes the first ``len(values)`` categories, the
  next series the following ones, and so on.
"""

from __future__ import annotations

import json
from pathlib import Path


class ManifestError(ValueError):
    """Raised when a spec manifest is missing fields or malformed."""


def load_manifest(path) -> dict:
    """Load and validate a spec manifest from a JSON file."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"cannot read manifest {path}: {exc}") from exc
    return validate_manifest(data)


def validate_manifest(m) -> dict:
    if not isinstance(m, dict):
        raise ManifestError("manifest must be a JSON object")
    for key in ("id", "dataset", "kpis", "table_rows", "chart"):
        if key not in m:
            raise ManifestError(f"manifest missing required field: {key}")
    if not isinstance(m["dataset"], list) or not m["dataset"]:
        raise ManifestError("dataset must be a non-empty list of rows")
    for row in m["dataset"]:
        if not isinstance(row, list) or not row:
            raise ManifestError("each dataset row must be a non-empty list")
        for cell in row:
            if not isinstance(cell, (int, float)):
                raise ManifestError("dataset cells must be numbers")
    for kpi in m["kpis"]:
        for key in ("label", "value", "agg", "col"):
            if key not in kpi:
                raise ManifestError(f"KPI missing field: {key}")
        if kpi["agg"] not in ("sum", "mean", "count"):
            raise ManifestError(f"unknown KPI aggregation: {kpi['agg']}")
        col = kpi["col"]
        if not isinstance(col, int) or col < 0 or col >= len(m["dataset"][0]):
            raise ManifestError(f"KPI column out of range: {col}")
    chart = m["chart"]
    for key in ("type", "series", "categories", "axis_min"):
        if key not in chart:
            raise ManifestError(f"chart missing field: {key}")
    if not isinstance(chart["series"], dict) or not chart["series"]:
        raise ManifestError("chart.series must be a non-empty object")
    total = sum(len(v) for v in chart["series"].values())
    if total != len(chart["categories"]):
        raise ManifestError(
            "chart series values must pair with categories: "
            f"{total} values for {len(chart['categories'])} categories")
    return m


def column(manifest: dict, col: int) -> list:
    return [row[col] for row in manifest["dataset"]]


def aggregate(manifest: dict, agg: str, col: int):
    values = column(manifest, col)
    if agg == "sum":
        return sum(values)
    if agg == "count":
        return len(values)
    if agg == "mean":
        return sum(values) / len(values)
    raise ManifestError(f"unknown aggregation: {agg}")


def derivable_values(manifest: dict) -> set:
    """Every number a displayed figure could legitimately come from:
    a dataset cell, a spec-declared KPI value, a spec-declared chart
    series value, or an aggregation of a dataset column of a kind the
    spec itself declares for some KPI.
    A displayed figure outside this set is derivable from nothing in
    the spec — the invented-data condition."""
    out = set()
    for row in manifest["dataset"]:
        out.update(row)
    declared_aggs = set()
    for kpi in manifest["kpis"]:
        out.add(kpi["value"])
        declared_aggs.add((kpi["agg"], kpi["col"]))
    for agg, col in declared_aggs:
        out.add(aggregate(manifest, agg, col))
    for values in manifest["chart"]["series"].values():
        out.update(values)
    return out


def expected_chart_points(manifest: dict) -> list:
    """The (series, category, value) triples the chart must display,
    pairing series values with categories sequentially in order."""
    chart = manifest["chart"]
    points = []
    idx = 0
    for name, values in chart["series"].items():
        for v in values:
            points.append((name, chart["categories"][idx], v))
            idx += 1
    return points


def expected_table_numbers(manifest: dict) -> list:
    return [c for row in manifest["table_rows"] for c in row
            if isinstance(c, (int, float))]
