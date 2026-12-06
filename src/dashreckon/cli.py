"""dashreckon command line.

    dashreckon certify --html DASHBOARD.html --manifest SPEC.json \
        --out EVIDENCE_DIR
    dashreckon demo [--out EVIDENCE_DIR]

``certify`` renders one dashboard, extracts the values it actually
displays, checks them against the spec manifest, and writes the
evidence (screenshot + extracted-value ledger) to the output
directory. Exit code 0 when the dashboard is certified PASS, 1 when
it FAILs, 2 on usage or rendering errors.

``demo`` runs the bundled 19-dashboard battery (4 clean, 5 with an
invented figure, 10 with seeded defects) and prints the measured
prong aggregates.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import __version__
from . import certify as cf
from . import extract as ex
from . import fixtures as fx
from . import manifest as mf


def _cmd_certify(args) -> int:
    try:
        record = cf.certify_files(args.html, args.manifest, args.out,
                                  chrome=args.chrome)
    except (mf.ManifestError, ex.RenderError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(record, indent=1))
    return 0 if record["verdict"] == "PASS" else 1


def run_battery(out_dir) -> dict:
    """Run the demonstration battery; return the aggregate record."""
    out = Path(out_dir)
    with tempfile.TemporaryDirectory() as tmp:
        fixtures = fx.write_battery(tmp)
        records = {}
        for fid, kind, html_path, manifest in fixtures:
            records[fid] = (kind, cf.certify(html_path, manifest, out))
    clean = [r for _, (k, r) in records.items() if k == "clean"]
    invented = [r for _, (k, r) in records.items() if k == "invented"]
    defects = [(fid, r) for fid, (k, r) in records.items()
               if k.startswith("defect")]
    aggregates = {
        "extraction": [sum(r["values_matched"] for r in clean),
                       sum(r["values_total"] for r in clean)],
        "invented": [sum(1 for r in invented
                         if any(f["code"] == "INVENTED"
                                for f in r["flags"])),
                     len(invented)],
        "defects_caught": [sum(1 for _, r in defects if r["flags"]),
                           len(defects)],
        "defect_misses": [fid for fid, r in defects if not r["flags"]],
        "clean_false_failures": sum(1 for r in clean if r["flags"]),
        "evidence": [sum(1 for _, (_, r) in records.items()
                         if r["screenshot_exists"]),
                     len(records)],
    }
    return {"records": records, "aggregates": aggregates}


def _cmd_demo(args) -> int:
    out = args.out or tempfile.mkdtemp(prefix="dashreckon-demo-")
    try:
        result = run_battery(out)
    except ex.RenderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    agg = result["aggregates"]
    for fid, (kind, r) in sorted(result["records"].items()):
        codes = ",".join(sorted({f["code"] for f in r["flags"]})) or "-"
        print(f"{fid:16s} {kind:12s} {r['verdict']:4s} flags: {codes}")
    e, i, d = agg["extraction"], agg["invented"], agg["defects_caught"]
    print(f"\nExtraction integrity (clean): {e[0]}/{e[1]}")
    print(f"Invented-data detection:      {i[0]}/{i[1]}")
    print(f"Defect discrimination:        {d[0]}/{d[1]} caught, "
          f"{agg['clean_false_failures']} false failures on clean")
    print(f"Evidence completeness:        "
          f"{agg['evidence'][0]}/{agg['evidence'][1]} "
          "screenshots + ledgers")
    print(f"Evidence written to: {out}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="dashreckon",
        description="Render-level certification for AI-assembled "
                    "dashboards.")
    parser.add_argument("--version", action="version",
                        version=f"dashreckon {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("certify", help="certify one dashboard")
    p.add_argument("--html", required=True, help="dashboard HTML file")
    p.add_argument("--manifest", required=True,
                   help="spec manifest JSON file")
    p.add_argument("--out", required=True, help="evidence output dir")
    p.add_argument("--chrome", default=None,
                   help="Chromium/Chrome binary path")
    p.set_defaults(func=_cmd_certify)

    p = sub.add_parser("demo", help="run the 19-dashboard battery")
    p.add_argument("--out", default=None, help="evidence output dir")
    p.set_defaults(func=_cmd_demo)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
