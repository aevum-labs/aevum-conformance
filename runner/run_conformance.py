#!/usr/bin/env python3
"""
Aevum Conformance Suite Runner

Orchestrates all conformance layers and produces an EARL-compatible JSON report.

Usage:
    uv run python runner/run_conformance.py
    uv run python runner/run_conformance.py --layers 1,2s,3
    uv run python runner/run_conformance.py --report report.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).parent.parent

LAYERS = {
    "1":  ("Layer 1 — Wire Format",          ["layer1_wire"]),
    "2s": ("Layer 2s — Semantic Functions",   ["layer2_semantic"]),
    "2h": ("Layer 2h — HTTP API",             []),  # Phase 3b
    "3":  ("Layer 3 — Invariants",            ["layer3_invariants"]),
    "4":  ("Layer 4 — Policy",                ["layer4_policy"]),
    "5":  ("Layer 5 — Agent Protocol",        ["layer5_agent"]),
}


def run_layer(name: str, dirs: list[str]) -> dict:
    if not dirs:
        return {
            "layer": name,
            "status": "skipped",
            "reason": "Not yet available — see layer README for phase dependency",
            "passed": 0,
            "failed": 0,
            "skipped": 0,
        }

    cmd = [
        "uv", "run", "pytest",
        "--tb=short",
        "-q",
    ] + dirs

    result = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)

    # Parse summary from stdout
    import re as _re
    passed = int(m.group(1)) if (m := _re.search(r"(\d+) passed", result.stdout)) else 0
    failed = int(m.group(1)) if (m := _re.search(r"(\d+) failed", result.stdout)) else 0
    skipped = int(m.group(1)) if (m := _re.search(r"(\d+) skipped", result.stdout)) else 0

    return {
        "layer": name,
        "status": "failed" if result.returncode != 0 else "passed",
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "output": result.stdout[-2000:] if result.stdout else "",
    }


def generate_report(results: list[dict], report_path: str) -> dict:
    total_passed = sum(r.get("passed", 0) for r in results)
    total_failed = sum(r.get("failed", 0) for r in results)
    total_skipped = sum(r.get("skipped", 0) for r in results)
    overall = "passed" if total_failed == 0 else "failed"

    report = {
        "@context": "https://aevum.build/conformance/earl-context.json",
        "@type": "ConformanceReport",
        "specification": "https://github.com/aevum-labs/aevum-spec",
        "generated": datetime.now(timezone.utc).isoformat(),
        "overall": overall,
        "summary": {
            "passed": total_passed,
            "failed": total_failed,
            "skipped": total_skipped,
        },
        "layers": results,
    }

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Aevum conformance suite runner")
    parser.add_argument(
        "--layers",
        default="all",
        help="Layers to run: comma-separated (1,2s,2h,3,4,5) or 'all'",
    )
    parser.add_argument(
        "--report",
        default="conformance-report.json",
        help="Path to write EARL-compatible JSON report",
    )
    parser.add_argument("--implementation", default="", help="Implementation module (unused in Phase 2)")
    args = parser.parse_args()

    if args.layers == "all":
        layer_keys = list(LAYERS.keys())
    else:
        layer_keys = [k.strip() for k in args.layers.split(",")]

    print(f"\n{'='*60}")
    print("Aevum Protocol Conformance Suite")
    print(f"{'='*60}\n")

    results = []
    for key in layer_keys:
        if key not in LAYERS:
            print(f"Unknown layer: {key}")
            continue
        name, dirs = LAYERS[key]
        print(f"Running {name}...")
        result = run_layer(name, dirs)
        results.append(result)
        status_icon = "✓" if result["status"] == "passed" else ("⊘" if result["status"] == "skipped" else "✗")
        print(f"  {status_icon} {result['status'].upper()} — "
              f"{result.get('passed', 0)} passed, "
              f"{result.get('failed', 0)} failed, "
              f"{result.get('skipped', 0)} skipped\n")

    report = generate_report(results, args.report)

    print(f"{'='*60}")
    print(f"Overall: {report['overall'].upper()}")
    print(f"Report:  {args.report}")
    print(f"{'='*60}\n")

    if report["overall"] == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
