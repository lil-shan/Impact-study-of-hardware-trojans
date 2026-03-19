#!/usr/bin/env python3
"""
Location Sweep Experiment.

Tests the trojan at center vs edge router positions to determine which
placement causes the most severe performance degradation.

Usage:
    python3 experiments/location_sweep.py [--mesh-size 4] [--injection-rate 0.1]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment import run_experiment

# Mesh configurations
MESH_CONFIG = {
    4:  {"center": [5, 6, 9, 10],       "edge": [0, 3, 12, 15]},
    8:  {"center": [27, 28, 35, 36],     "edge": [0, 7, 56, 63]},
    16: {"center": [119, 120, 135, 136], "edge": [0, 15, 240, 255]},
}


def run_location_sweep(mesh_size, injection_rate, sim_cycles,
                        trojan_type, trojan_on_cycles, trojan_off_cycles,
                        trojan_probability):
    """Run trojan at center and edge routers, comparing impact."""
    gem5_root = Path(__file__).resolve().parent.parent
    config = MESH_CONFIG[mesh_size]
    results = {"baseline": None, "center": [], "edge": []}

    print(f"\n{'#'*70}")
    print(f"# LOCATION SWEEP: {mesh_size}x{mesh_size} mesh @ inj_rate={injection_rate}")
    print(f"{'#'*70}")

    # 1. Baseline (no trojan)
    out_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "baseline" / f"inj_{injection_rate}"
    results["baseline"] = run_experiment(
        mesh_size=mesh_size,
        injection_rate=injection_rate,
        sim_cycles=sim_cycles,
        trojan_enabled=False,
        output_dir=str(out_dir),
    )

    # 2. Center routers
    for router_id in config["center"]:
        out_dir = (gem5_root / "results" / f"{mesh_size}x{mesh_size}" /
                   "center" / f"router_{router_id}" / f"inj_{injection_rate}")
        result = run_experiment(
            mesh_size=mesh_size,
            injection_rate=injection_rate,
            sim_cycles=sim_cycles,
            trojan_enabled=True,
            trojan_router=router_id,
            trojan_type=trojan_type,
            trojan_on_cycles=trojan_on_cycles,
            trojan_off_cycles=trojan_off_cycles,
            trojan_probability=trojan_probability,
            output_dir=str(out_dir),
        )
        results["center"].append(result)

    # 3. Edge routers
    for router_id in config["edge"]:
        out_dir = (gem5_root / "results" / f"{mesh_size}x{mesh_size}" /
                   "edge" / f"router_{router_id}" / f"inj_{injection_rate}")
        result = run_experiment(
            mesh_size=mesh_size,
            injection_rate=injection_rate,
            sim_cycles=sim_cycles,
            trojan_enabled=True,
            trojan_router=router_id,
            trojan_type=trojan_type,
            trojan_on_cycles=trojan_on_cycles,
            trojan_off_cycles=trojan_off_cycles,
            trojan_probability=trojan_probability,
            output_dir=str(out_dir),
        )
        results["edge"].append(result)

    # Summary
    print(f"\n{'='*70}")
    print(f"LOCATION SWEEP SUMMARY ({mesh_size}x{mesh_size})")
    print(f"  Baseline: {'✅' if results['baseline']['returncode'] == 0 else '❌'}")
    for placement in ["center", "edge"]:
        ok = sum(1 for r in results[placement] if r["returncode"] == 0)
        total = len(results[placement])
        print(f"  {placement.capitalize()} routers: {ok}/{total} successful")
        for r in results[placement]:
            router = MESH_CONFIG[mesh_size][placement][results[placement].index(r)]
            status = "✅" if r["returncode"] == 0 else "❌"
            print(f"    Router {router}: {status} ({r['trojan_activations']} activations)")
    print(f"{'='*70}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Trojan location sweep experiment")
    parser.add_argument("--mesh-size", type=int, default=4, choices=[4, 8, 16])
    parser.add_argument("--injection-rate", type=float, default=0.1)
    parser.add_argument("--sim-cycles", type=int, default=100000)
    parser.add_argument("--trojan-type", type=int, default=1, choices=[1, 2])
    parser.add_argument("--trojan-on-cycles", type=int, default=1000)
    parser.add_argument("--trojan-off-cycles", type=int, default=5000)
    parser.add_argument("--trojan-probability", type=float, default=0.3)
    args = parser.parse_args()

    run_location_sweep(
        mesh_size=args.mesh_size,
        injection_rate=args.injection_rate,
        sim_cycles=args.sim_cycles,
        trojan_type=args.trojan_type,
        trojan_on_cycles=args.trojan_on_cycles,
        trojan_off_cycles=args.trojan_off_cycles,
        trojan_probability=args.trojan_probability,
    )


if __name__ == "__main__":
    main()
