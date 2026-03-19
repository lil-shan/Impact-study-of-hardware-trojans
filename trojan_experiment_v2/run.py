#!/usr/bin/env python3
"""
Fresh Misrouting Trojan Experiment Runner
-----------------------------------------
Sweeps injection rate 0.03 -> 0.10 (step 0.01)
Trojan Type 2 (Random Misrouting) — NOT bounce-back
Duty cycle: 1000 ticks ON, 40000 ticks OFF
Sim duration: 500,000 ticks (= 500 cycles at 1 GHz)
Meshes: 4x4 and 8x8
Cases: no trojan, edge trojan, center trojan
"""

import os
import subprocess
import sys

# ──────────── CONFIGURATION ────────────
GEM5_BINARY  = "build/Garnet_standalone/gem5.opt"
CONFIG_SCRIPT = "configs/example/garnet_synth_traffic.py"
SIM_CYCLES   = 500000        # 500,000 ticks = 500 cycles @ 1 GHz
TROJAN_TYPE  = 2             # Random misrouting
TROJAN_PROB  = 0.30          # 30 % activation probability during ON phase
TROJAN_ON    = 1000          # ticks
TROJAN_OFF   = 40000         # ticks
OUTPUT_ROOT  = "trojan_experiment_v2/results"

MESHES = [4, 8]
RATES  = [round(0.03 + 0.01 * i, 2) for i in range(8)]   # 0.03 … 0.10
CASES  = ["none", "edge", "center"]

# Router IDs for trojan placement
TROJAN_ROUTERS = {
    4:  {"edge": 0, "center": 5},
    8:  {"edge": 0, "center": 27},
}


def run_one(mesh, rate, case):
    tag = f"mesh{mesh}x{mesh}_{case}_rate{rate:.2f}"
    outdir = os.path.join(OUTPUT_ROOT, f"mesh_{mesh}", case, f"rate_{rate:.2f}")
    os.makedirs(outdir, exist_ok=True)

    cmd = [
        GEM5_BINARY,
        f"--outdir={outdir}",
        CONFIG_SCRIPT,
        "--network=garnet",
        f"--num-cpus={mesh * mesh}",
        f"--num-dirs={mesh * mesh}",
        "--topology=Mesh_XY",
        f"--mesh-rows={mesh}",
        f"--sim-cycles={SIM_CYCLES}",
        "--synthetic=uniform_random",
        f"--injectionrate={rate}",
        "--vcs-per-vnet=4",
        "--inj-vnet=0",
    ]

    env = os.environ.copy()
    if case == "none":
        env["GEM5_TROJAN_ENABLED"] = "0"
    else:
        env["GEM5_TROJAN_ENABLED"]     = "1"
        env["GEM5_TROJAN_TYPE"]        = str(TROJAN_TYPE)
        env["GEM5_TROJAN_PROBABILITY"] = str(TROJAN_PROB)
        env["GEM5_TROJAN_ROUTER"]      = str(TROJAN_ROUTERS[mesh][case])
        env["GEM5_TROJAN_ON_CYCLES"]   = str(TROJAN_ON)
        env["GEM5_TROJAN_OFF_CYCLES"]  = str(TROJAN_OFF)

    print(f"  [{tag}]  ...", end="", flush=True)
    log_path = os.path.join(outdir, "sim_out.log")
    with open(log_path, "w") as log:
        subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    print("  done")


def main():
    if not os.path.exists(GEM5_BINARY):
        sys.exit(f"ERROR: {GEM5_BINARY} not found – compile gem5 first.")

    total = len(MESHES) * len(RATES) * len(CASES)
    print(f"=== Misrouting Trojan Experiment  ({total} runs) ===")
    print(f"    Rates : {RATES}")
    print(f"    Meshes: {['%dx%d' % (m,m) for m in MESHES]}")
    print(f"    Cases : {CASES}")
    print(f"    Trojan: type={TROJAN_TYPE}  prob={TROJAN_PROB}  "
          f"on={TROJAN_ON}  off={TROJAN_OFF}")
    print()

    n = 0
    for mesh in MESHES:
        for rate in RATES:
            for case in CASES:
                n += 1
                print(f"[{n}/{total}]", end="")
                run_one(mesh, rate, case)

    print(f"\n=== All {total} simulations complete ===")
    print(f"Results in: {OUTPUT_ROOT}/")
    print(f"Now run:  python3 trojan_experiment_v2/plot.py")


if __name__ == "__main__":
    main()
