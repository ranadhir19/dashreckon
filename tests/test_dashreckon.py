"""Unit tests for dashreckon. Stdlib unittest only.

The check/extraction tests run without a browser by feeding the
extractor static HTML and the checks synthetic extractions. One
integration test renders a real fixture through headless Chromium
and is skipped when no Chromium binary is available.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dashreckon import checks, extract, fixtures, manifest  # noqa: E402


def sales_manifest():
    spec = fixtures.CLEAN[0]
    return manifest.validate_manifest(fixtures.spec_manifest(spec))


def extraction(kpis=(), table=(), points=(), ctype="bar", axis=0):
    return {"kpis": list(kpis), "table_numbers": list(table),
            "chart_points": list(points), "chart_type": ctype,
            "axis_min": axis}


def clean_extraction():
    return extraction(
        kpis=[("Total Revenue", 600), ("Total Orders", 40),
              ("Regions", 4)],
        table=[300, 10, 100, 10, 120, 10, 80, 10],
        points=[("Revenue", "North", 300), ("Revenue", "South", 100),
                ("Revenue", "East", 120), ("Revenue", "West", 80)])


def codes(flags):
    return {f["code"] for f in flags}


class TestParseNumber(unittest.TestCase):
    def test_int_and_separators(self):
        self.assertEqual(extract.parse_number("600"), 600)
        self.assertEqual(extract.parse_number(" 1,234 "), 1234)

    def test_float_and_junk(self):
        self.assertEqual(extract.parse_number("2.5"), 2.5)
        self.assertIsNone(extract.parse_number("n/a"))
        self.assertIsNone(extract.parse_number(""))


class TestManifest(unittest.TestCase):
    def test_derivable(self):
        m = sales_manifest()
        d = manifest.derivable_values(m)
        self.assertIn(600, d)      # declared KPI value / column sum
        self.assertIn(300, d)      # dataset cell
        self.assertNotIn(987, d)   # the seeded invented figure

    def test_expected_points_pair_sequentially(self):
        m = sales_manifest()
        pts = manifest.expected_chart_points(m)
        self.assertEqual(pts[0], ("Revenue", "North", 300))
        self.assertEqual(len(pts), 4)

    def test_invalid_manifest_rejected(self):
        with self.assertRaises(manifest.ManifestError):
            manifest.validate_manifest({"id": "x"})


class TestExtractor(unittest.TestCase):
    def test_clean_sales_dom(self):
        spec, directives = fixtures.battery()[0]
        dom = fixtures.render_html(spec, directives)
        ex = extract.extract_dom(dom)
        self.assertEqual(dict(ex["kpis"])["Total Revenue"], 600)
        self.assertEqual(ex["table_numbers"],
                         [300, 10, 100, 10, 120, 10, 80, 10])
        self.assertEqual(ex["chart_type"], "bar")
        self.assertEqual(ex["axis_min"], 0)
        self.assertEqual(ex["chart_points"][0],
                         ("Revenue", "North", 300))


class TestChecks(unittest.TestCase):
    def test_clean_passes(self):
        flags = checks.run_checks(sales_manifest(), clean_extraction())
        self.assertEqual(flags, [])

    def test_invented_kpi_flagged(self):
        ex = clean_extraction()
        ex["kpis"].append(("Churn Risk Score", 987))
        self.assertIn("INVENTED",
                      codes(checks.run_checks(sales_manifest(), ex)))

    def test_wrong_aggregation_flagged(self):
        ex = clean_extraction()
        ex["kpis"][0] = ("Total Revenue", 150)  # mean shown for sum
        got = codes(checks.run_checks(sales_manifest(), ex))
        self.assertIn("AGG", got)
        self.assertIn("VALUE", got)

    def test_swapped_series_flagged(self):
        ex = clean_extraction()
        ex["chart_points"] = [("Revenue", "North", 100),
                              ("Revenue", "South", 300),
                              ("Revenue", "East", 120),
                              ("Revenue", "West", 80)]
        self.assertIn("SERIES",
                      codes(checks.run_checks(sales_manifest(), ex)))

    def test_pie_for_time_series_flagged(self):
        m = sales_manifest()
        m["chart"] = {"type": "pie",
                      "series": {"Signups": [10, 20, 30, 40]},
                      "categories": ["Jan", "Feb", "Mar", "Apr"],
                      "axis_min": 0}
        ex = clean_extraction()
        ex["chart_type"] = "pie"
        ex["chart_points"] = [(None, "Jan", 10), (None, "Feb", 20),
                              (None, "Mar", 30), (None, "Apr", 40)]
        self.assertIn("CHARTTYPE", codes(checks.run_checks(m, ex)))

    def test_truncated_axis_flagged(self):
        ex = clean_extraction()
        ex["axis_min"] = 50
        self.assertIn("AXIS",
                      codes(checks.run_checks(sales_manifest(), ex)))

    def test_value_integrity_counts(self):
        m = sales_manifest()
        self.assertEqual(checks.value_integrity(m, clean_extraction()),
                         (15, 15))


@unittest.skipUnless(extract.find_chrome(),
                     "no Chromium binary available")
class TestRenderIntegration(unittest.TestCase):
    def test_certify_clean_fixture(self):
        import tempfile
        from dashreckon import certify
        spec, directives = fixtures.battery()[0]
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "dash.html"
            html.write_text(fixtures.render_html(spec, directives),
                            encoding="utf-8")
            rec = certify.certify(html, fixtures.spec_manifest(spec), tmp)
        self.assertEqual(rec["verdict"], "PASS")
        self.assertTrue(rec["screenshot_exists"])
        self.assertEqual((rec["values_matched"], rec["values_total"]),
                         (15, 15))


if __name__ == "__main__":
    unittest.main()
