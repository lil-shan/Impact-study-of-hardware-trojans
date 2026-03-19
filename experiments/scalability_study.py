#!/usr/bin/env python3
"""
Scalability Study: Worst-Case Trojan Analysis Across Mesh Sizes.

Evaluates the trojan's impact across 4x4, 8x8, and 16x16 meshes
with full injection rate sweeps using center (worst-case) placement.

Usage:
    python3 experiments/scalability_study.py [--sim-cycles 100000]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment import run_experiment
from injection_sweep import INJECTION_RATES, MESH_CONFIG


def run_scalability_study(sim_cycles, trojan_type, trojan_on_cycles,
                           trojan_off_cycles, trojan_probability,
                           trojan_max_hops):
    """Run worst-case trojan across all mesh sizes."""
    gem5_root = Path(__file__).resolve().parent.parent
    mesh_sizes = [4, 8, 16]
    all_results = {}

    for mesh_size in mesh_sizes:
        print(f"\n{'#'*70}")
        print(f"# SCALABILITY STUDY: {mesh_size}x{mesh_size} mesh (worst-case center trojan)")
        print(f"{'#'*70}")

        trojan_router = MESH_CONFIG[mesh_size]["center"][0]
        results = {"baseline": [], "trojan": []}

        for inj_rate in INJECTION_RATES:
            # Baseline
            out_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "baseline" / f"inj_{inj_rate}"
            r = run_experiment(
                mesh_size=mesh_size,
                injection_rate=inj_rate,
                sim_cycles=sim_cycles,
                trojan_enabled=False,
                output_dir=str(out_dir),
            )
            results["baseline"].append(r)

            # Worst-case trojan
            out_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "worst_case" / f"inj_{inj_rate}"
            r = run_experiment(
                mesh_size=mesh_size,
                injection_rate=inj_rate,
                sim_cycles=sim_cycles,
                trojan_enabled=True,
                trojan_router=trojan_router,
                trojan_type=trojan_type,
                trojan_on_cycles=trojan_on_cycles,
                trojan_off_cycles=trojan_off_cycles,
                trojan_probability=trojan_probability,
                trojan_max_hops=trojan_max_hops,
                output_dir=str(out_dir),
            )
            results["trojan"].append(r)

        all_results[mesh_size] = results

    # Grand summary
    print(f"\n{'='*70}")
    print(f"SCALABILITY STUDY COMPLETE")
    print(f"{'='*70}")
    for mesh_size in mesh_sizes:
        bl_ok = sum(1 for r in all_results[mesh_size]["baseline"] if r["returncode"] == 0)
        tr_ok = sum(1 for r in all_results[mesh_size]["trojan"] if r["returncode"] == 0)
        total = len(INJECTION_RATES)
        print(f"  {mesh_size}x{mesh_size}: baseline {bl_ok}/{total}, trojan {tr_ok}/{total}")

    return all_results


def main():
    parser = argparse.ArgumentParser(description="Scalability study across mesh sizes")
    parser.add_argument("--sim-cycles", type=int, default=100000)
    parser.add_argument("--trojan-type", type=int, default=1, choices=[1, 2])
    parser.add_argument("--trojan-on-cycles", type=int, default=1000)
    parser.add_argument("--trojan-off-cycles", type=int, default=5000)
    parser.add_argument("--trojan-probability", type=float, default=0.3)
    parser.add_argument("--trojan-max-hops", type=int, default=10)
    args = parser.parse_args()

    run_scalability_study(
        sim_cycles=args.sim_cycles,
        trojan_type=args.trojan_type,
        trojan_on_cycles=args.trojan_on_cycles,
        trojan_off_cycles=args.trojan_off_cycles,
        trojan_probability=args.trojan_probability,
        trojan_max_hops=args.trojan_max_hops,
    )


if __name__ == "__main__":
    main()
