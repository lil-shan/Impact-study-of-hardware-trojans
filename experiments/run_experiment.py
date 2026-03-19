#!/usr/bin/env python3
"""
Core experiment runner for gem5 Garnet NoC Hardware Trojan research.

Sets trojan environment variables and invokes gem5 with the correct
Garnet parameters. Saves stats.txt and terminal output to an organized
results directory.

Usage:
    python3 experiments/run_experiment.py \
        --mesh-size 4 --injection-rate 0.1 \
        --trojan-enabled --trojan-router 6 --trojan-type 1 \
        --output-dir results/4x4/center/inj_0.1
"""

import argparse
import math
import os
import subprocess
import sys
import shutil
from pathlib import Path


def get_gem5_root():
    """Return the absolute path to the gem5 root directory."""
    return Path(__file__).resolve().parent.parent


def run_experiment(
    mesh_size: int,
    injection_rate: float,
    sim_cycles: int = 100000,
    trojan_enabled: bool = False,
    trojan_router: int = -1,
    trojan_type: int = 1,
    trojan_on_cycles: int = 1000,
    trojan_off_cycles: int = 5000,
    trojan_probability: float = 0.3,
    trojan_max_hops: int = 10,
    output_dir: str = None,
    routing_algorithm: int = 0,
    synthetic: str = "uniform_random",
    deadlock_threshold: int = 500000,
    vcs_per_vnet: int = 4,
):
    """Run a single gem5 Garnet experiment.

    Args:
        mesh_size: Number of rows (and columns) in the mesh (e.g. 4 for 4x4).
        injection_rate: Packet injection rate per node per cycle.
        sim_cycles: Number of simulation cycles.
        trojan_enabled: Whether the hardware trojan is active.
        trojan_router: Router ID where the trojan is placed.
        trojan_type: 0=off, 1=bounce-back, 2=random misrouting.
        trojan_on_cycles: Ticks the trojan stays active per duty cycle.
        trojan_off_cycles: Ticks the trojan stays dormant per duty cycle.
        trojan_probability: Probability of trojan action [0.0-1.0].
        trojan_max_hops: Max extra hops before safety override.
        output_dir: Directory to save results (stats.txt, terminal.log).
        routing_algorithm: 0=table, 1=XY, 2=custom.
        synthetic: Traffic pattern name.
        deadlock_threshold: Garnet deadlock detection threshold.
        vcs_per_vnet: Virtual channels per virtual network.

    Returns:
        dict: Parsed experiment metadata (return code, output dir, etc.)
    """
    gem5_root = get_gem5_root()
    num_cpus = mesh_size * mesh_size
    # num_dirs must be power-of-2 for Garnet_standalone protocol
    num_dirs = 2 ** int(math.log2(num_cpus))
    gem5_binary = gem5_root / "build" / "NULL" / "gem5.opt"
    config_script = gem5_root / "configs" / "example" / "garnet_synth_traffic.py"

    if not gem5_binary.exists():
        print(f"ERROR: gem5 binary not found at {gem5_binary}")
        print("Build with: scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)")
        sys.exit(1)

    # Prepare output directory
    if output_dir is None:
        trojan_label = "trojan" if trojan_enabled else "baseline"
        output_dir = gem5_root / "results" / f"{mesh_size}x{mesh_size}" / trojan_label / f"inj_{injection_rate}"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Set up environment variables for trojan configuration
    env = os.environ.copy()
    env["GEM5_TROJAN_ENABLED"] = "1" if trojan_enabled else "0"
    env["GEM5_TROJAN_ROUTER"] = str(trojan_router)
    env["GEM5_TROJAN_ON_CYCLES"] = str(trojan_on_cycles)
    env["GEM5_TROJAN_OFF_CYCLES"] = str(trojan_off_cycles)
    env["GEM5_TROJAN_TYPE"] = str(trojan_type)
    env["GEM5_TROJAN_PROBABILITY"] = str(trojan_probability)
    env["GEM5_TROJAN_MAX_HOPS"] = str(trojan_max_hops)

    # Build gem5 command
    cmd = [
        str(gem5_binary),
        f"--outdir={output_dir}",
        str(config_script),
        f"--network=garnet",
        f"--num-cpus={num_cpus}",
        f"--num-dirs={num_dirs}",
        f"--topology=Mesh_XY",
        f"--mesh-rows={mesh_size}",
        f"--synthetic={synthetic}",
        f"--injectionrate={injection_rate}",
        f"--sim-cycles={sim_cycles}",
        f"--routing-algorithm={routing_algorithm}",
        f"--garnet-deadlock-threshold={deadlock_threshold}",
        f"--vcs-per-vnet={vcs_per_vnet}",
    ]

    # Print experiment info
    print(f"{'='*70}")
    print(f"  Experiment: {mesh_size}x{mesh_size} mesh | inj_rate={injection_rate}")
    if trojan_enabled:
        print(f"  Trojan: type={trojan_type} router={trojan_router} "
              f"on_cycles={trojan_on_cycles} off_cycles={trojan_off_cycles} "
              f"prob={trojan_probability}")
    else:
        print(f"  Trojan: DISABLED (baseline)")
    print(f"  Output: {output_dir}")
    print(f"{'='*70}")

    # Run gem5
    log_path = output_dir / "terminal.log"
    with open(log_path, "w") as log_file:
        result = subprocess.run(
            cmd,
            cwd=str(gem5_root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=3600,  # 1 hour timeout
        )
        log_file.write(result.stdout)

    # Report result
    if result.returncode == 0:
        print(f"  ✅ Completed successfully")
    else:
        print(f"  ❌ Failed with return code {result.returncode}")

    # Count trojan activations from log
    trojan_count = result.stdout.count("TROJAN BOUNCE") + result.stdout.count("TROJAN RANDOM")
    if trojan_enabled and trojan_count > 0:
        print(f"  📊 Trojan activations detected: {trojan_count}")

    return {
        "returncode": result.returncode,
        "output_dir": str(output_dir),
        "trojan_activations": trojan_count,
        "mesh_size": mesh_size,
        "injection_rate": injection_rate,
        "trojan_enabled": trojan_enabled,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run a gem5 Garnet NoC experiment with optional hardware trojan"
    )
    parser.add_argument("--mesh-size", type=int, required=True, help="Mesh dimension (e.g. 4 for 4x4)")
    parser.add_argument("--injection-rate", type=float, required=True, help="Injection rate [0.0-1.0]")
    parser.add_argument("--sim-cycles", type=int, default=100000, help="Simulation cycles")
    parser.add_argument("--trojan-enabled", action="store_true", help="Enable hardware trojan")
    parser.add_argument("--trojan-router", type=int, default=-1, help="Trojan router ID")
    parser.add_argument("--trojan-type", type=int, default=1, choices=[0, 1, 2],
                        help="Trojan type: 0=off, 1=bounce, 2=random")
    parser.add_argument("--trojan-on-cycles", type=int, default=1000,
                        help="Ticks trojan stays active per duty cycle")
    parser.add_argument("--trojan-off-cycles", type=int, default=5000,
                        help="Ticks trojan stays dormant per duty cycle")
    parser.add_argument("--trojan-probability", type=float, default=0.3, help="Trojan probability [0.0-1.0]")
    parser.add_argument("--trojan-max-hops", type=int, default=10, help="Max bounce hops (safety)")
    parser.add_argument("--output-dir", type=str, default=None, help="Output directory")
    parser.add_argument("--routing-algorithm", type=int, default=0, help="Routing: 0=table, 1=XY, 2=custom")
    parser.add_argument("--synthetic", type=str, default="uniform_random", help="Traffic pattern")
    parser.add_argument("--deadlock-threshold", type=int, default=500000, help="Deadlock threshold")

    args = parser.parse_args()

    run_experiment(
        mesh_size=args.mesh_size,
        injection_rate=args.injection_rate,
        sim_cycles=args.sim_cycles,
        trojan_enabled=args.trojan_enabled,
        trojan_router=args.trojan_router,
        trojan_type=args.trojan_type,
        trojan_on_cycles=args.trojan_on_cycles,
        trojan_off_cycles=args.trojan_off_cycles,
        trojan_probability=args.trojan_probability,
        trojan_max_hops=args.trojan_max_hops,
        output_dir=args.output_dir,
        routing_algorithm=args.routing_algorithm,
        synthetic=args.synthetic,
        deadlock_threshold=args.deadlock_threshold,
    )


if __name__ == "__main__":
    main()
