#!/usr/bin/env python3
"""Run the dashreckon demonstration battery and compare the measured
aggregates with demo/expected.json.

The battery is the 19-dashboard fixture set from the 2026-12-06
probe: 4 clean dashboards, 5 with an invented figure, 10 with seeded
defects. The recorded miss is defect-swap-3: its series values are
uniform (250, 250, 250, 250), so swapping the series produces a
rendered dashboard observationally identical to the correct one —
the rendered claim is in fact true. It is recorded as a miss, not
repaired by altering the fixture.

Run: python3 demo/run_demo.py
"""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dashreckon.cli import run_battery  # noqa: E402


def main() -> int:
    expected = json.loads((ROOT / "demo" / "expected.json")
                          .read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        result = run_battery(tmp)
    agg = result["aggregates"]
    for fid, (kind, r) in sorted(result["records"].items()):
        codes = ",".join(sorted({f["code"] for f in r["flags"]})) or "-"
        print(f"{fid:16s} {kind:12s} {r['verdict']:4s} flags: {codes}")
    print(f"extraction: {agg['extraction']}  invented: {agg['invented']}"
          f"  defects: {agg['defects_caught']}  misses: "
          f"{agg['defect_misses']}  clean false failures: "
          f"{agg['clean_false_failures']}  evidence: {agg['evidence']}")
    ok = all(agg[k] == expected[k] for k in expected)
    print("DEMO RESULT: MATCHES demo/expected.json" if ok
          else f"DEMO RESULT: MISMATCH — expected {expected}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
