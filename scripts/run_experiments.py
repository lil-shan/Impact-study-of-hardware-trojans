#!/usr/bin/env python3
import os
import subprocess
import itertools

# --- CONFIGURATION ---
NUM_SIM_CYCLES = 10000000 # 10 Million ticks = 10,000 clock cycles at 1GHz
TROJAN_PROBABILITY = 0.10 # 10%

MESHES = [4, 8, 16]
RATES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
TROJAN_CASES = ["none", "edge", "center"]

# Define mapping for Target Trojan Routers
# Format: { mesh_size: { "edge": router_id, "center": router_id } }
TROJAN_ROUTERS = {
    4:  {"edge": 0, "center": 5},
    8:  {"edge": 0, "center": 27},
    16: {"edge": 0, "center": 119}
}

GEM5_EXEC = "build/Garnet_standalone/gem5.opt"
CFG_SCRIPT = "configs/example/garnet_synth_traffic.py"

def run_experiment(mesh, rate, case):
    # Scale max packets by the rate to ensure equal packets across cases for the SAME rate
    # e.g., Rate 0.1 -> 100 packets. Rate 1.0 -> 1000 packets.
    num_packets_max = int(rate * 1000)
    
    # Setup Output Directory
    outdir = f"m5out/experiments/mesh_{mesh}/{case}/rate_{rate:.1f}"
    os.makedirs(outdir, exist_ok=True)
    
    # Base command
    cmd = [
        GEM5_EXEC,
        f"--outdir={outdir}",
        CFG_SCRIPT,
        f"--network=garnet",
        f"--num-cpus={mesh * mesh}",
        f"--num-dirs={mesh * mesh}",
        f"--topology=Mesh_XY",
        f"--mesh-rows={mesh}",
        f"--sim-cycles={NUM_SIM_CYCLES}",
        f"--synthetic=uniform_random",
        f"--injectionrate={rate}",
        f"--num-packets-max={num_packets_max}",
        # Single flit vnet to cleanly track latency (vnet 0 or 1)
        f"--vcs-per-vnet=4",
        f"--inj-vnet=0" 
    ]
    
    # Environment variables for Trojan configuration
    env = os.environ.copy()
    
    if case == "none":
        env["GEM5_TROJAN_ENABLED"] = "0"
    else:
        env["GEM5_TROJAN_ENABLED"] = "1"
        env["GEM5_TROJAN_TYPE"] = "5" # U-Turn/Deflection is now Type 5
        env["GEM5_TROJAN_PROBABILITY"] = str(TROJAN_PROBABILITY)
        env["GEM5_TROJAN_ROUTER"] = str(TROJAN_ROUTERS[mesh][case])
        # Force Always ON by making OFF cycles 0
        env["GEM5_TROJAN_ON_CYCLES"] = "500"
        env["GEM5_TROJAN_OFF_CYCLES"] = "0"

    print(f"Running: Mesh={mesh}x{mesh} | Case={case:<6} | Rate={rate:<4} | Target Pkts/Node={num_packets_max}")
    
    # Run simulation
    with open(f"{outdir}/sim_out.log", "w") as log_file:
        subprocess.run(cmd, env=env, stdout=log_file, stderr=subprocess.STDOUT)

def main():
    if not os.path.exists(GEM5_EXEC):
        print(f"ERROR: {GEM5_EXEC} not found. Please compile gem5 first:")
        print("scons build/Garnet_standalone/gem5.opt -j$(nproc)")
        return

    # Total combinations: 3 meshes * 3 cases * 10 rates = 90 simulations
    combinations = list(itertools.product(MESHES, RATES, TROJAN_CASES))
    
    print(f"Starting batch of {len(combinations)} simulations...")
    
    for i, (mesh, rate, case) in enumerate(combinations):
        print(f"[{i+1}/{len(combinations)}] ", end="")
        run_experiment(mesh, rate, case)
        
    print("All experiments completed! Run parse_and_plot.py to view results.")

if __name__ == "__main__":
    main()
