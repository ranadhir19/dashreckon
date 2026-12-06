"""Rendered-DOM extraction.

The dashboard is rendered in headless Chromium and the values are
read back from the RENDERED DOM (``--dump-dom``) plus a screenshot
(``--screenshot``) — never from the dashboard's source alone, and
never from the manifest. Extraction reads the text labels a rendered
dashboard displays: KPI card labels/values, table numeric cells,
chart data labels paired with their category and series, the chart
type, and the rendered axis minimum.

Extraction contract: dashboard components must expose their displayed
values as text in the DOM under the documented class hooks
(``kpi-label``/``kpi-value``, ``num`` for table cells, ``chart-value``
with ``chart-cat`` and ``series-name`` for chart points, ``axis-min``,
and a ``chart`` class on the chart element carrying ``pie`` when the
chart is a pie). This is how data-labelled dashboard components
render; values drawn only as bar geometry with no text label are
outside the contract and are not read.
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path


class RenderError(RuntimeError):
    """Raised when the dashboard cannot be rendered."""


def find_chrome(explicit: str | None = None) -> str | None:
    """Locate a Chromium/Chrome binary: explicit path, the
    DASHRECKON_CHROME environment variable, the local Playwright
    browser cache, then PATH."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("DASHRECKON_CHROME")
    if env:
        candidates.append(env)
    cache = Path.home() / ".cache" / "ms-playwright"
    candidates += sorted(glob.glob(
        str(cache / "chromium_headless_shell-*" /
            "chrome-headless-shell-linux64" / "chrome-headless-shell")))
    candidates += sorted(glob.glob(
        str(cache / "chromium-*" / "chrome-linux" / "chrome")))
    for name in ("chromium", "chromium-browser", "google-chrome",
                 "google-chrome-stable"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for cand in candidates:
        if cand and Path(cand).exists():
            return cand
    return None


def _chrome(chrome: str, args: list, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        [chrome, "--no-sandbox", "--disable-gpu",
         "--virtual-time-budget=3000"] + args,
        capture_output=True, text=True, timeout=timeout)


def render(chrome: str, html_path, screenshot_path) -> str:
    """Render a dashboard file; return the rendered DOM and write the
    screenshot. Raises RenderError if either artefact is missing."""
    url = Path(html_path).resolve().as_uri()
    dom = _chrome(chrome, ["--dump-dom", url])
    if dom.returncode != 0 or "<html" not in dom.stdout.lower():
        raise RenderError(
            f"render failed for {html_path}: {dom.stderr.strip()[:200]}")
    shot = Path(screenshot_path)
    shot.parent.mkdir(parents=True, exist_ok=True)
    _chrome(chrome, ["--window-size=1000,700", f"--screenshot={shot}", url])
    if not (shot.exists() and shot.stat().st_size > 0):
        raise RenderError(f"screenshot failed for {html_path}")
    return dom.stdout


def parse_number(text: str):
    """Parse a displayed number after formatting normalisation
    (thousands separators and surrounding whitespace removed).
    Returns an int or float, or None when the text is not numeric."""
    t = text.strip().replace(",", "")
    if not t:
        return None
    try:
        return int(t)
    except ValueError:
        pass
    try:
        return float(t)
    except ValueError:
        return None


_CAPTURE_CLASSES = ("kpi-label", "kpi-value", "num", "chart-value",
                    "chart-cat", "series-name", "axis-min")


class Extractor(HTMLParser):
    """Reads displayed values out of a rendered dashboard DOM."""

    def __init__(self):
        super().__init__()
        self.kpis = []            # [(label, value)]
        self.table_numbers = []   # [value] in document order
        self.chart_points = []    # [(series|None, category, value)]
        self.chart_type = None    # "bar" | "pie" | other class token
        self.axis_min = None
        self._capture = None
        self._buf = ""
        self._label = ""
        self._series = None
        self._cat = None

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class", "")
        tokens = cls.split()
        if "chart" in tokens:
            self.chart_type = "pie" if "pie" in tokens else "bar"
        for key in _CAPTURE_CLASSES:
            if key in tokens:
                self._capture = key
                self._buf = ""
                break

    def handle_data(self, data):
        if self._capture:
            self._buf += data

    def handle_endtag(self, tag):
        if not self._capture:
            return
        cap, self._capture = self._capture, None
        text = self._buf.strip()
        if cap == "kpi-label":
            self._label = text
        elif cap == "kpi-value":
            v = parse_number(text)
            if v is not None:
                self.kpis.append((self._label, v))
        elif cap == "num":
            v = parse_number(text)
            if v is not None:
                self.table_numbers.append(v)
        elif cap == "series-name":
            self._series = text
        elif cap == "chart-cat":
            self._cat = text
        elif cap == "chart-value":
            v = parse_number(text)
            if v is not None:
                self.chart_points.append((self._series, self._cat, v))
        elif cap == "axis-min":
            self.axis_min = parse_number(text)


def extract_dom(dom: str) -> dict:
    """Extract displayed values from a rendered DOM string."""
    ex = Extractor()
    ex.feed(dom)
    return {
        "kpis": ex.kpis,
        "table_numbers": ex.table_numbers,
        "chart_points": ex.chart_points,
        "chart_type": ex.chart_type,
        "axis_min": ex.axis_min,
    }
