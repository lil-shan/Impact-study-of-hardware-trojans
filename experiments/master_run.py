#!/usr/bin/env python3
"""
master_run.py — runs ALL experiments for the NoC Trojan research.

Execution order:
  1. Quick validation (baseline + trojan, 4x4, inj=0.1)
  2. Location sweep (center vs edge, 4x4)
  3. Injection rate sweep (4x4, 8x8, 16x16  ×  baseline + center + edge)
  4. Scalability study (worst-case center across 4x4, 8x8, 16x16)
  5. Plot all results
  6. Final summary

Usage:
    python3 experiments/master_run.py [--quick-only] [--sim-cycles 50000]
"""

import argparse
import math
import os
import subprocess
import sys
import time
from pathlib import Path

GEM5_ROOT = Path(__file__).resolve().parent.parent
GEM5_BIN  = GEM5_ROOT / "build" / "NULL" / "gem5.opt"
CONFIG    = GEM5_ROOT / "configs" / "example" / "garnet_synth_traffic.py"

# ── Trojan defaults ─────────────────────────────────────────────────────────
TROJAN_ON_CYCLES  = 1000
TROJAN_OFF_CYCLES = 5000
TROJAN_PROB       = 0.3
TROJAN_HOPS       = 10
TROJAN_TYPE       = 1   # bounce-back

INJ_RATES = [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]

MESH_CONFIG = {
    4:  {"center": [5, 6, 9, 10],       "edge": [0, 3, 12, 15]},
    8:  {"center": [27, 28, 35, 36],     "edge": [0, 7, 56, 63]},
    16: {"center": [119, 120, 135, 136], "edge": [0, 15, 240, 255]},
}

PASSED = []
FAILED = []


# ── Helper ───────────────────────────────────────────────────────────────────

def gem5_cmd(mesh, inj, out_dir, trojan_enabled=False, trojan_router=-1,
             sim_cycles=100000):
    num_cpus = mesh * mesh
    num_dirs = 2 ** int(math.log2(num_cpus))
    cmd = [
        str(GEM5_BIN),
        f"--outdir={out_dir}",
        str(CONFIG),
        "--network=garnet",
        f"--num-cpus={num_cpus}",
        f"--num-dirs={num_dirs}",
        "--topology=Mesh_XY",
        f"--mesh-rows={mesh}",
        "--synthetic=uniform_random",
        f"--injectionrate={inj}",
        f"--sim-cycles={sim_cycles}",
        "--routing-algorithm=0",
        "--garnet-deadlock-threshold=500000",
        "--vcs-per-vnet=4",
    ]
    env = os.environ.copy()
    env["GEM5_TROJAN_ENABLED"]     = "1" if trojan_enabled else "0"
    env["GEM5_TROJAN_ROUTER"]      = str(trojan_router)
    env["GEM5_TROJAN_ON_CYCLES"]   = str(TROJAN_ON_CYCLES)
    env["GEM5_TROJAN_OFF_CYCLES"]  = str(TROJAN_OFF_CYCLES)
    env["GEM5_TROJAN_TYPE"]        = str(TROJAN_TYPE)
    env["GEM5_TROJAN_PROBABILITY"] = str(TROJAN_PROB)
    env["GEM5_TROJAN_MAX_HOPS"]    = str(TROJAN_HOPS)
    return cmd, env


def run_sim(label, mesh, inj, out_dir, trojan_enabled=False, trojan_router=-1,
            sim_cycles=100000, timeout=600):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if (out_dir / "stats.txt").exists():
        print(f"  [SKIP already done] {label}")
        PASSED.append(label)
        return True

    cmd, env = gem5_cmd(mesh, inj, out_dir, trojan_enabled, trojan_router, sim_cycles)
    log_path = out_dir / "terminal.log"

    t0 = time.time()
    tag = "TROJAN" if trojan_enabled else "BASE"
    print(f"  [{tag}] {label} ... ", end="", flush=True)

    try:
        with open(log_path, "w") as lf:
            result = subprocess.run(
                cmd, env=env, cwd=str(GEM5_ROOT),
                stdout=lf, stderr=subprocess.STDOUT,
                timeout=timeout
            )
        elapsed = time.time() - t0
        if result.returncode == 0:
            print(f"OK ({elapsed:.0f}s)")
            PASSED.append(label)
            return True
        else:
            print(f"FAIL (rc={result.returncode}, {elapsed:.0f}s)")
            FAILED.append(label)
            return False
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT ({timeout}s)")
        FAILED.append(label)
        return False


# ── Experiment phases ────────────────────────────────────────────────────────

def phase_quick(sim_cycles):
    print("\n" + "="*60)
    print("PHASE 1: Quick Validation (4x4, inj=0.1)")
    print("="*60)
    run_sim("4x4/baseline/inj_0.1", 4, 0.1,
            GEM5_ROOT/"results"/"4x4"/"baseline"/"inj_0.1",
            sim_cycles=sim_cycles)
    run_sim("4x4/center/router_5/inj_0.1", 4, 0.1,
            GEM5_ROOT/"results"/"4x4"/"center"/"router_5"/"inj_0.1",
            trojan_enabled=True, trojan_router=5, sim_cycles=sim_cycles)
    run_sim("4x4/edge/router_0/inj_0.1", 4, 0.1,
            GEM5_ROOT/"results"/"4x4"/"edge"/"router_0"/"inj_0.1",
            trojan_enabled=True, trojan_router=0, sim_cycles=sim_cycles)


def phase_location_sweep(mesh_size=4, inj=0.1, sim_cycles=100000):
    print("\n" + "="*60)
    print(f"PHASE 2: Location Sweep ({mesh_size}x{mesh_size}, inj={inj})")
    print("="*60)
    cfg = MESH_CONFIG[mesh_size]
    run_sim(f"{mesh_size}x{mesh_size}/baseline/inj_{inj}", mesh_size, inj,
            GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"baseline"/f"inj_{inj}",
            sim_cycles=sim_cycles)
    for r in cfg["center"]:
        run_sim(f"{mesh_size}x{mesh_size}/center/router_{r}/inj_{inj}",
                mesh_size, inj,
                GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"center"/f"router_{r}"/f"inj_{inj}",
                trojan_enabled=True, trojan_router=r, sim_cycles=sim_cycles)
    for r in cfg["edge"]:
        run_sim(f"{mesh_size}x{mesh_size}/edge/router_{r}/inj_{inj}",
                mesh_size, inj,
                GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"edge"/f"router_{r}"/f"inj_{inj}",
                trojan_enabled=True, trojan_router=r, sim_cycles=sim_cycles)


def phase_injection_sweep(mesh_size, sim_cycles=100000):
    print("\n" + "="*60)
    print(f"PHASE 3: Injection Sweep ({mesh_size}x{mesh_size})")
    print("="*60)
    cfg = MESH_CONFIG[mesh_size]
    worst_center = cfg["center"][0]
    worst_edge   = cfg["edge"][0]

    for inj in INJ_RATES:
        run_sim(f"{mesh_size}x{mesh_size}/baseline/inj_{inj}", mesh_size, inj,
                GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"baseline"/f"inj_{inj}",
                sim_cycles=sim_cycles)
        run_sim(f"{mesh_size}x{mesh_size}/center/router_{worst_center}/inj_{inj}",
                mesh_size, inj,
                GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"center"/f"router_{worst_center}"/f"inj_{inj}",
                trojan_enabled=True, trojan_router=worst_center, sim_cycles=sim_cycles)
        run_sim(f"{mesh_size}x{mesh_size}/edge/router_{worst_edge}/inj_{inj}",
                mesh_size, inj,
                GEM5_ROOT/"results"/f"{mesh_size}x{mesh_size}"/"edge"/f"router_{worst_edge}"/f"inj_{inj}",
                trojan_enabled=True, trojan_router=worst_edge, sim_cycles=sim_cycles)


def phase_scalability(sim_cycles=100000):
    print("\n" + "="*60)
    print("PHASE 4: Scalability Study (4x4, 8x8, 16x16)")
    print("="*60)
    for mesh in [4, 8, 16]:
        center_r = MESH_CONFIG[mesh]["center"][0]
        for inj in INJ_RATES:
            run_sim(f"{mesh}x{mesh}/baseline/inj_{inj}", mesh, inj,
                    GEM5_ROOT/"results"/f"{mesh}x{mesh}"/"baseline"/f"inj_{inj}",
                    sim_cycles=sim_cycles)
            run_sim(f"{mesh}x{mesh}/worst_case/inj_{inj}", mesh, inj,
                    GEM5_ROOT/"results"/f"{mesh}x{mesh}"/"worst_case"/f"inj_{inj}",
                    trojan_enabled=True, trojan_router=center_r, sim_cycles=sim_cycles)


def phase_plot():
    print("\n" + "="*60)
    print("PHASE 5: Generate Plots")
    print("="*60)
    plot_dir = GEM5_ROOT / "plots"
    plot_dir.mkdir(exist_ok=True)
    r = subprocess.run(
        [sys.executable,
         str(GEM5_ROOT/"scripts"/"plot_all_graphs.py"),
         "--results-dir", str(GEM5_ROOT/"results"),
         "--output-dir",  str(plot_dir),
         "--no-show"],
        cwd=str(GEM5_ROOT), capture_output=True, text=True, timeout=120
    )
    print(r.stdout)
    if r.stderr:
        print("STDERR:", r.stderr[:500])


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick-only", action="store_true",
                        help="Only run quick validation phase")
    parser.add_argument("--sim-cycles", type=int, default=100000)
    parser.add_argument("--skip-8x8", action="store_true",
                        help="Skip 8x8 (slow) experiments")
    args = parser.parse_args()

    if not GEM5_BIN.exists():
        print(f"ERROR: gem5 binary not found: {GEM5_BIN}")
        print("Build: scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)")
        sys.exit(1)

    t_start = time.time()

    phase_quick(args.sim_cycles)
    if args.quick_only:
        phase_plot()
    else:
        phase_location_sweep(4, 0.1, args.sim_cycles)
        for mesh in ([4] if args.skip_8x8 else [4, 8, 16]):
            phase_injection_sweep(mesh, args.sim_cycles)
        phase_scalability(args.sim_cycles)
        phase_plot()

    elapsed = time.time() - t_start
    print("\n" + "="*60)
    print(f"ALL DONE — {elapsed/60:.1f} minutes total")
    print(f"  Passed: {len(PASSED)}   Failed: {len(FAILED)}")
    if FAILED:
        print("  Failed experiments:")
        for f in FAILED:
            print(f"    {f}")
    print("="*60)


if __name__ == "__main__":
    main()
