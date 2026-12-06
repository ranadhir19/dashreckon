"""dashreckon — render-level certification for AI-assembled dashboards.

Renders an assembled dashboard in headless Chromium, extracts the
values actually displayed from the rendered DOM, and checks them
against a ground-truth spec manifest: KPI values and aggregations,
table values, chart series binding, chart-type appropriateness and
axis honesty, plus a provenance rule that flags displayed figures
derivable from nothing in the source data (invented data).

Every verdict carries evidence: a screenshot of the rendered
dashboard and an extracted-value ledger. No verdict rests on source
text alone.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
