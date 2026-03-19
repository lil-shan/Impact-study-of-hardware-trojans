#!/usr/bin/env python3
"""
Analyze experiment results: compute degradation %, find worst-case router,
summarize center vs edge comparison, and write results/summary.json.

Usage:
    python3 scripts/analyze_results.py [--results-dir results/]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_stats import extract_recursive, extract_from_directory


def find_worst_router(all_data: list, mesh_size: str, placement: str) -> dict:
    """Find the router whose trojan placement causes highest latency increase.

    Returns dict with 'router_id', 'latency', 'degradation_pct'.
    """
    # Get baseline latency at inj=0.1
    baseline_lat = None
    for entry in all_data:
        if (entry.get("mesh_size") == mesh_size and
                entry.get("placement") == "baseline" and
                abs(entry.get("injection_rate", 0) - 0.1) < 0.001):
            baseline_lat = entry.get("avg_packet_latency")
            break

    worst = {"router_id": None, "latency": 0.0, "degradation_pct": 0.0}
    for entry in all_data:
        if (entry.get("mesh_size") == mesh_size and
                entry.get("placement") == placement and
                "trojan_router" in entry and
                abs(entry.get("injection_rate", 0) - 0.1) < 0.001):
            lat = entry.get("avg_packet_latency", 0)
            if lat > worst["latency"]:
                worst["latency"] = lat
                worst["router_id"] = entry["trojan_router"]
                if baseline_lat and baseline_lat > 0:
                    worst["degradation_pct"] = (
                        (lat - baseline_lat) / baseline_lat * 100
                    )
    return worst


def compare_center_vs_edge(all_data: list, mesh_size: str) -> dict:
    """Return per-injection-rate comparison of center vs edge degradation."""
    baseline = {}
    center   = {}
    edge     = {}

    for entry in all_data:
        if entry.get("mesh_size") != mesh_size:
            continue
        inj = entry.get("injection_rate")
        if inj is None:
            continue
        lat = entry.get("avg_packet_latency", 0)
        placement = entry.get("placement", "")
        if placement == "baseline":
            baseline[inj] = lat
        elif placement in ("center", "worst_case"):
            if inj not in center or lat > center[inj]:
                center[inj] = lat
        elif placement == "edge":
            if inj not in edge or lat > edge[inj]:
                edge[inj] = lat

    result = {}
    for inj in sorted(baseline):
        b = baseline.get(inj, 0)
        c = center.get(inj, 0)
        e = edge.get(inj, 0)
        result[inj] = {
            "baseline_latency": b,
            "center_latency": c,
            "edge_latency": e,
            "center_degradation_pct": ((c - b) / b * 100) if b > 0 and c > 0 else None,
            "edge_degradation_pct":   ((e - b) / b * 100) if b > 0 and e > 0 else None,
        }
    return result


def saturation_point(latency_by_rate: dict, threshold_mult: float = 3.0) -> float | None:
    """Return the injection rate where latency exceeds threshold × min latency."""
    if not latency_by_rate:
        return None
    rates = sorted(latency_by_rate)
    min_lat = latency_by_rate[rates[0]]
    threshold = min_lat * threshold_mult
    for r in rates:
        if latency_by_rate[r] >= threshold:
            return r
    return None


def main():
    parser = argparse.ArgumentParser(description="Analyze NoC trojan experiment results")
    parser.add_argument("--results-dir", default="results/")
    parser.add_argument("--output", default="results/summary.json")
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    if not results_dir.exists():
        print(f"ERROR: {results_dir} does not exist")
        sys.exit(1)

    print(f"Loading data from {results_dir}...")
    all_data = extract_recursive(str(results_dir))
    print(f"  Found {len(all_data)} experiment results")

    if not all_data:
        print("No results yet. Run experiments first.")
        sys.exit(1)

    summary = {
        "total_experiments": len(all_data),
        "mesh_sizes": {},
        "worst_case_overall": {},
    }

    mesh_sizes = ["4x4", "8x8", "16x16"]
    for mesh in mesh_sizes:
        mesh_data = [d for d in all_data if d.get("mesh_size") == mesh]
        if not mesh_data:
            continue

        worst_center = find_worst_router(all_data, mesh, "center")
        worst_edge   = find_worst_router(all_data, mesh, "edge")
        comparison   = compare_center_vs_edge(all_data, mesh)

        # Saturation point for worst-case trojan
        worst_lats = {}
        for d in all_data:
            if d.get("mesh_size") == mesh and d.get("placement") in ("center", "worst_case"):
                inj = d.get("injection_rate")
                lat = d.get("avg_packet_latency", 0)
                if inj and lat > worst_lats.get(inj, 0):
                    worst_lats[inj] = lat

        summary["mesh_sizes"][mesh] = {
            "experiments_count": len(mesh_data),
            "worst_center_router": worst_center,
            "worst_edge_router": worst_edge,
            "center_more_devastating": (
                worst_center["degradation_pct"] > worst_edge["degradation_pct"]
                if worst_center["router_id"] and worst_edge["router_id"] else None
            ),
            "comparison_by_injection_rate": comparison,
        }

    # Find absolute worst mesh × placement
    worst_overall = {"mesh": None, "placement": None, "degradation_pct": 0.0, "router_id": None}
    for mesh, mdata in summary["mesh_sizes"].items():
        for placement in ["worst_center_router", "worst_edge_router"]:
            d = mdata.get(placement, {})
            if d.get("degradation_pct", 0) > worst_overall["degradation_pct"]:
                worst_overall = {
                    "mesh": mesh,
                    "placement": placement.replace("worst_", "").replace("_router", ""),
                    "degradation_pct": d["degradation_pct"],
                    "router_id": d["router_id"],
                }
    summary["worst_case_overall"] = worst_overall

    # Write output
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    # Pretty print key findings
    print("\n" + "="*60)
    print("KEY FINDINGS")
    print("="*60)
    for mesh, mdata in summary["mesh_sizes"].items():
        print(f"\n  {mesh} mesh:")
        wc = mdata.get("worst_center_router", {})
        we = mdata.get("worst_edge_router", {})
        if wc.get("router_id") is not None:
            print(f"    Worst CENTER router: {wc['router_id']}  "
                  f"({wc['degradation_pct']:.1f}% latency increase)")
        if we.get("router_id") is not None:
            print(f"    Worst EDGE   router: {we['router_id']}  "
                  f"({we['degradation_pct']:.1f}% latency increase)")
        verdict = mdata.get("center_more_devastating")
        if verdict is not None:
            print(f"    → CENTER more devastating: {verdict}")

    if worst_overall.get("mesh"):
        print(f"\n  ABSOLUTE WORST CASE:")
        print(f"    Mesh={worst_overall['mesh']}, "
              f"Placement={worst_overall['placement']}, "
              f"Router={worst_overall['router_id']}, "
              f"Degradation={worst_overall['degradation_pct']:.1f}%")

    print(f"\nSummary written to {out_path}")


if __name__ == "__main__":
    main()
