"""Certification orchestration: render one dashboard, extract its
displayed values, run the checks, and emit a verdict with evidence
(a screenshot and an extracted-value ledger written to disk)."""

from __future__ import annotations

import json
from pathlib import Path

from . import checks as ck
from . import extract as ex
from . import manifest as mf


def certify(html_path, manifest: dict, out_dir,
            chrome: str | None = None) -> dict:
    """Certify one dashboard HTML file against a spec manifest.

    Writes ``<id>.ledger.json`` and ``<id>.png`` (the rendered
    screenshot) into ``out_dir`` and returns the verdict record.
    """
    chrome = chrome or ex.find_chrome()
    if not chrome:
        raise ex.RenderError(
            "no Chromium/Chrome binary found (set DASHRECKON_CHROME)")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    shot = out / f"{manifest['id']}.png"
    dom = ex.render(chrome, html_path, shot)
    extraction = ex.extract_dom(dom)
    flags = ck.run_checks(manifest, extraction)
    matched, total = ck.value_integrity(manifest, extraction)
    record = {
        "id": manifest["id"],
        "verdict": "PASS" if not flags else "FAIL",
        "flags": flags,
        "extracted": {
            "kpis": [list(k) for k in extraction["kpis"]],
            "table_numbers": extraction["table_numbers"],
            "chart_points": [list(p) for p in extraction["chart_points"]],
            "chart_type": extraction["chart_type"],
            "axis_min": extraction["axis_min"],
        },
        "values_matched": matched,
        "values_total": total,
        "screenshot": str(shot),
        "screenshot_exists": shot.exists() and shot.stat().st_size > 0,
    }
    (out / f"{manifest['id']}.ledger.json").write_text(
        json.dumps(record, indent=1), encoding="utf-8")
    return record


def certify_files(html_path, manifest_path, out_dir,
                  chrome: str | None = None) -> dict:
    """Certify from file paths (dashboard HTML + manifest JSON)."""
    manifest = mf.load_manifest(manifest_path)
    return certify(html_path, manifest, out_dir, chrome=chrome)
