#!/usr/bin/env python3
"""
Injection Rate Sweep Experiment.

Sweeps injection rates for baseline and trojan-enabled configurations
across mesh sizes. Generates data for latency-vs-injection-rate plots.

Usage:
    python3 experiments/injection_sweep.py [--mesh-sizes 4 8 16] [--sim-cycles 100000]
"""

import argparse
import sys
from pathlib import Path

# Add parent dir to import run_experiment
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment import run_experiment

# Injection rates to sweep
INJECTION_RATES = [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]

# Mesh configurations: {mesh_size: {center_routers, edge_routers}}
MESH_CONFIG = {
    4:  {"center": [5, 6, 9, 10],       "edge": [0, 3, 12, 15]},
    8:  {"center": [27, 28, 35, 36],     "edge": [0, 7, 56, 63]},
    16: {"center": [119, 120, 135, 136], "edge": [0, 15, 240, 255]},
}


def run_injection_sweep(mesh_sizes, sim_cycles, trojan_type,
                        trojan_on_cycles, trojan_off_cycles,
                        trojan_probability, trojan_max_hops,
                        placement="center"):
    """Run injection rate sweep for given mesh sizes."""
    gem5_root = Path(__file__).resolve().parent.parent
    results = []

    for mesh_size in mesh_sizes:
        print(f"\n{'#'*70}")
        print(f"# INJECTION SWEEP: {mesh_size}x{mesh_size} mesh")
        print(f"{'#'*70}")

        # Baseline runs (no trojan)
        for inj_rate in INJECTION_RATES:
            out_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "baseline" / f"inj_{inj_rate}"
            result = run_experiment(
                mesh_size=mesh_size,
                injection_rate=inj_rate,
                sim_cycles=sim_cycles,
                trojan_enabled=False,
                output_dir=str(out_dir),
            )
            results.append(result)

        # Trojan runs
        trojan_router = MESH_CONFIG[mesh_size][placement][0]
        for inj_rate in INJECTION_RATES:
            out_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / placement / f"inj_{inj_rate}"
            result = run_experiment(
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
            results.append(result)

    # Summary
    print(f"\n{'='*70}")
    print(f"INJECTION SWEEP COMPLETE")
    print(f"Total experiments: {len(results)}")
    print(f"Successful: {sum(1 for r in results if r['returncode'] == 0)}")
    print(f"Failed: {sum(1 for r in results if r['returncode'] != 0)}")
    print(f"{'='*70}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Injection rate sweep experiment")
    parser.add_argument("--mesh-sizes", nargs="+", type=int, default=[4],
                        help="Mesh sizes to test (e.g. 4 8 16)")
    parser.add_argument("--sim-cycles", type=int, default=100000)
    parser.add_argument("--trojan-type", type=int, default=1, choices=[1, 2])
    parser.add_argument("--trojan-on-cycles", type=int, default=1000)
    parser.add_argument("--trojan-off-cycles", type=int, default=5000)
    parser.add_argument("--trojan-probability", type=float, default=0.3)
    parser.add_argument("--trojan-max-hops", type=int, default=10)
    parser.add_argument("--placement", type=str, default="center",
                        choices=["center", "edge"])
    args = parser.parse_args()

    run_injection_sweep(
        mesh_sizes=args.mesh_sizes,
        sim_cycles=args.sim_cycles,
        trojan_type=args.trojan_type,
        trojan_on_cycles=args.trojan_on_cycles,
        trojan_off_cycles=args.trojan_off_cycles,
        trojan_probability=args.trojan_probability,
        trojan_max_hops=args.trojan_max_hops,
        placement=args.placement,
    )


if __name__ == "__main__":
    main()
