#!/usr/bin/env python3
"""
Unified experiment runner for NoC Hardware Trojan research.

Runs ALL experiment configurations for 4x4, 8x8, and 16x16 meshes with:
  - Baseline (no trojan)
  - Center trojan placement
  - Edge trojan placement

Produces data for 4 graph types:
  1. Throughput vs Injection Rate
  2. Latency vs Injection Rate
  3. Throughput vs Time (at fixed injection rate)
  4. Latency vs Time (at fixed injection rate)

Usage:
    python3 experiments/run_all_experiments.py [--sim-cycles 100000] [--quick]
"""

import argparse
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment import run_experiment

# ── Configuration ──────────────────────────────────────────────────────────

# Injection rates for sweep experiments
INJECTION_RATES = [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]

# Fixed injection rate for time-series experiments
TIME_SERIES_INJ_RATE = 0.1

# Mesh configurations: {mesh_size: {center_routers, edge_routers}}
MESH_CONFIG = {
    4:  {"center": [5, 6, 9, 10],       "edge": [0, 3, 12, 15]},
    8:  {"center": [27, 28, 35, 36],     "edge": [0, 7, 56, 63]},
    16: {"center": [119, 120, 135, 136], "edge": [0, 15, 240, 255]},
}

# Default trojan parameters
TROJAN_TYPE = 1           # bounce-back
TROJAN_ON_CYCLES = 1000   # active for 1000 ticks
TROJAN_OFF_CYCLES = 5000  # dormant for 5000 ticks
TROJAN_PROB = 0.3
TROJAN_MAX_HOPS = 10

# Tracking
PASSED = []
FAILED = []


# ── Helpers ────────────────────────────────────────────────────────────────

def run_sim(label, mesh, inj, out_dir, trojan_enabled=False, trojan_router=-1,
            sim_cycles=100000, timeout=600):
    """Run a single simulation, skip if already done."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Skip if already done (idempotent)
    if (out_dir / "stats.txt").exists():
        print(f"  [SKIP already done] {label}")
        PASSED.append(label)
        return True

    try:
        r = run_experiment(
            mesh_size=mesh,
            injection_rate=inj,
            sim_cycles=sim_cycles,
            trojan_enabled=trojan_enabled,
            trojan_router=trojan_router,
            trojan_type=TROJAN_TYPE,
            trojan_on_cycles=TROJAN_ON_CYCLES,
            trojan_off_cycles=TROJAN_OFF_CYCLES,
            trojan_probability=TROJAN_PROB,
            trojan_max_hops=TROJAN_MAX_HOPS,
            output_dir=str(out_dir),
        )
        if r["returncode"] == 0:
            PASSED.append(label)
            return True
        else:
            FAILED.append(label)
            return False
    except Exception as e:
        print(f"  ❌ Exception: {e}")
        FAILED.append(label)
        return False


# ── Experiment Phases ──────────────────────────────────────────────────────

def phase_injection_sweep(mesh_size, sim_cycles, gem5_root):
    """Sweep injection rates: baseline + center trojan + edge trojan."""
    print(f"\n{'='*70}")
    print(f"INJECTION RATE SWEEP — {mesh_size}x{mesh_size} mesh")
    print(f"{'='*70}")

    cfg = MESH_CONFIG[mesh_size]
    center_router = cfg["center"][0]
    edge_router = cfg["edge"][0]

    for inj in INJECTION_RATES:
        # Baseline
        run_sim(
            f"{mesh_size}x{mesh_size}/baseline/inj_{inj}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "baseline" / f"inj_{inj}",
            sim_cycles=sim_cycles,
        )
        # Center trojan
        run_sim(
            f"{mesh_size}x{mesh_size}/center/router_{center_router}/inj_{inj}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "center" / f"router_{center_router}" / f"inj_{inj}",
            trojan_enabled=True, trojan_router=center_router,
            sim_cycles=sim_cycles,
        )
        # Edge trojan
        run_sim(
            f"{mesh_size}x{mesh_size}/edge/router_{edge_router}/inj_{inj}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "edge" / f"router_{edge_router}" / f"inj_{inj}",
            trojan_enabled=True, trojan_router=edge_router,
            sim_cycles=sim_cycles,
        )


def phase_time_series(mesh_size, sim_cycles, gem5_root):
    """Run long simulations at fixed injection rate across multiple cycle lengths."""
    print(f"\n{'='*70}")
    print(f"TIME-SERIES RUN — {mesh_size}x{mesh_size} mesh @ inj={TIME_SERIES_INJ_RATE}")
    print(f"{'='*70}")

    cfg = MESH_CONFIG[mesh_size]
    center_router = cfg["center"][0]
    edge_router = cfg["edge"][0]
    inj = TIME_SERIES_INJ_RATE

    # E.g. [20000, 40000, 60000, 80000, 100000]
    steps = 5
    cycle_steps = [int(sim_cycles * (i+1) / steps) for i in range(steps)]
    
    for cyc in cycle_steps:
        # Baseline
        run_sim(
            f"{mesh_size}x{mesh_size}/timeseries/baseline/cyc_{cyc}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "timeseries" / "baseline" / f"cyc_{cyc}",
            sim_cycles=cyc,
        )
        # Center trojan
        run_sim(
            f"{mesh_size}x{mesh_size}/timeseries/center/router_{center_router}/cyc_{cyc}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "timeseries" / "center" / f"router_{center_router}" / f"cyc_{cyc}",
            trojan_enabled=True, trojan_router=center_router,
            sim_cycles=cyc,
        )
        # Edge trojan
        run_sim(
            f"{mesh_size}x{mesh_size}/timeseries/edge/router_{edge_router}/cyc_{cyc}",
            mesh_size, inj,
            gem5_root / "results" / f"{mesh_size}x{mesh_size}" / "timeseries" / "edge" / f"router_{edge_router}" / f"cyc_{cyc}",
            trojan_enabled=True, trojan_router=edge_router,
            sim_cycles=cyc,
        )


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Run all NoC trojan experiments across 4x4, 8x8, 16x16 meshes"
    )
    parser.add_argument("--sim-cycles", type=int, default=100000,
                        help="Simulation cycles per experiment")
    parser.add_argument("--quick", action="store_true",
                        help="Use short sim-cycles (20000) for quick validation")
    parser.add_argument("--mesh-sizes", nargs="+", type=int, default=[4, 8],
                        choices=[4, 8, 16],
                        help="Mesh sizes to test (default: 4 8, add 16 for large)")
    parser.add_argument("--skip-timeseries", action="store_true",
                        help="Skip time-series phase")
    args = parser.parse_args()

    sim_cycles = 20000 if args.quick else args.sim_cycles
    gem5_root = Path(__file__).resolve().parent.parent

    # Check gem5 binary exists
    gem5_bin = gem5_root / "build" / "NULL" / "gem5.opt"
    if not gem5_bin.exists():
        print(f"ERROR: gem5 binary not found at {gem5_bin}")
        print("Build: scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)")
        sys.exit(1)

    print("=" * 70)
    print("  gem5 Garnet NoC Hardware Trojan Research")
    print("  Unified Experiment Runner")
    print("=" * 70)
    print(f"  Mesh sizes  : {args.mesh_sizes}")
    print(f"  Sim cycles  : {sim_cycles}")
    print(f"  Trojan type : {TROJAN_TYPE} (bounce-back)")
    print(f"  Duty cycle  : ON={TROJAN_ON_CYCLES} ticks, OFF={TROJAN_OFF_CYCLES} ticks")
    print(f"  Probability : {TROJAN_PROB}")
    print("=" * 70)

    t_start = time.time()

    # Phase 1: Injection rate sweeps
    for mesh in args.mesh_sizes:
        phase_injection_sweep(mesh, sim_cycles, gem5_root)

    # Phase 2: Time-series runs (longer sim for temporal analysis)
    if not args.skip_timeseries:
        ts_cycles = max(sim_cycles, 50000)  # At least 50k for time-series
        for mesh in args.mesh_sizes:
            phase_time_series(mesh, ts_cycles, gem5_root)

    elapsed = time.time() - t_start

    # Summary
    print(f"\n{'='*70}")
    print(f"ALL EXPERIMENTS COMPLETE — {elapsed/60:.1f} minutes total")
    print(f"  Passed: {len(PASSED)}   Failed: {len(FAILED)}")
    if FAILED:
        print("  Failed experiments:")
        for f in FAILED:
            print(f"    ❌ {f}")
    print(f"{'='*70}")
    print(f"\nNext step: generate plots with:")
    print(f"  python3 scripts/plot_all_graphs.py --results-dir results/ --output-dir plots/")


if __name__ == "__main__":
    main()
