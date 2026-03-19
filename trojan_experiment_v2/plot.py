#!/usr/bin/env python3
"""
Fresh Misrouting Trojan — Parse & Plot
---------------------------------------
Reads stats.txt + sim_out.log from each run.
Plots:
  1) Effective Avg Packet Latency vs Injection Rate  (per mesh)
  2) Prints table of flits injected + deflected flits
"""

import os
import re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

MESHES = [4, 8]
RATES  = [round(0.03 + 0.01 * i, 2) for i in range(8)]
CASES  = ["none", "edge", "center"]
RESULTS_DIR = "trojan_experiment_v2/results"
PLOTS_DIR   = "trojan_experiment_v2/plots"

LABELS  = {"none": "No Trojan (Baseline)", "edge": "Edge Trojan (Router 0)", "center": "Center Trojan"}
COLORS  = {"none": "#2ecc71", "edge": "#e67e22", "center": "#e74c3c"}
MARKERS = {"none": "o", "edge": "s", "center": "^"}

TICKS_PER_CYCLE = 1000  # 1 GHz => 1000 ticks = 1 cycle


def parse_one(mesh, case, rate):
    """Return (eff_latency_cycles, flits_injected, deflected_flits) or Nones."""
    base = os.path.join(RESULTS_DIR, f"mesh_{mesh}", case, f"rate_{rate:.2f}")
    stats_file = os.path.join(base, "stats.txt")
    log_file   = os.path.join(base, "sim_out.log")

    avg_latency_ticks = None
    flits_injected    = None

    # --- parse stats.txt ---
    if os.path.exists(stats_file):
        with open(stats_file) as f:
            for line in f:
                if "system.ruby.network.average_packet_latency" in line:
                    m = re.search(r'average_packet_latency\s+([0-9.]+)', line)
                    if m:
                        avg_latency_ticks = float(m.group(1))
                elif "system.ruby.network.flits_injected::total" in line:
                    m = re.search(r'flits_injected::total\s+([0-9]+)', line)
                    if m:
                        flits_injected = int(m.group(1))
                if avg_latency_ticks is not None and flits_injected is not None:
                    break

    # --- count deflected flits from sim log ---
    deflected = 0
    if os.path.exists(log_file):
        with open(log_file) as f:
            for line in f:
                if "*** TROJAN" in line:
                    deflected += 1

    eff_latency = avg_latency_ticks

    return eff_latency, flits_injected, deflected


def main():
    os.makedirs(PLOTS_DIR, exist_ok=True)

    # ─── Collect all data ───
    data = {}  # data[mesh][case] = {"rates":[], "latencies":[], "flits":[], "deflected":[]}
    for mesh in MESHES:
        data[mesh] = {}
        for case in CASES:
            rates_ok, lats, flits_list, defl_list = [], [], [], []
            for rate in RATES:
                lat, flits, defl = parse_one(mesh, case, rate)
                if lat is not None:
                    rates_ok.append(rate)
                    lats.append(lat)
                    flits_list.append(flits)
                    defl_list.append(defl)
            data[mesh][case] = {
                "rates": rates_ok,
                "latencies": lats,
                "flits": flits_list,
                "deflected": defl_list,
            }

    # ─── Print summary table ───
    print("\n" + "=" * 90)
    print(f"{'Mesh':<8} {'Case':<10} {'Rate':<8} {'Avg Latency (Ticks)':<20} {'Flits Injected':<18} {'Deflected Flits'}")
    print("=" * 90)
    for mesh in MESHES:
        for case in CASES:
            d = data[mesh][case]
            for i, rate in enumerate(d["rates"]):
                print(f"{mesh}x{mesh:<4} {case:<10} {rate:<8.2f} "
                      f"{d['latencies'][i]:<20.4f} "
                      f"{d['flits'][i]:<18} "
                      f"{d['deflected'][i]}")
        print("-" * 90)

    # ─── Plot: Average Packet Latency vs Injection Rate ───
    plt.style.use('seaborn-v0_8-whitegrid')

    for mesh in MESHES:
        fig, ax = plt.subplots(figsize=(9, 6))

        for case in CASES:
            d = data[mesh][case]
            if d["rates"]:
                ax.plot(d["rates"], d["latencies"],
                        label=LABELS[case],
                        marker=MARKERS[case], color=COLORS[case],
                        linewidth=2.5, markersize=9, alpha=0.9)

        ax.set_title(f"Average Packet Latency — {mesh}x{mesh} Mesh\n"
                     f"(Misrouting Trojan · 1000 ON / 40000 OFF · 30% prob)",
                     fontsize=13, fontweight='bold')
        ax.set_xlabel("Injection Rate (flits/node/cycle)", fontsize=12)
        ax.set_ylabel("Average Packet Latency (Ticks)", fontsize=12)
        ax.legend(fontsize=10, loc='upper left')
        ax.grid(True, linestyle='--', alpha=0.6)

        out = os.path.join(PLOTS_DIR, f"latency_{mesh}x{mesh}.png")
        fig.tight_layout()
        fig.savefig(out, dpi=300, bbox_inches='tight')
        plt.close(fig)
        print(f"\nPlot saved → {out}")

    print(f"\nAll plots saved in:  {PLOTS_DIR}/")


if __name__ == "__main__":
    main()
