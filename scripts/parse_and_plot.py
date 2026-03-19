import os
import re
import matplotlib.pyplot as plt

MESHES = [4, 8, 16]
RATES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
TROJAN_CASES = ["none", "edge", "center"]
LABELS = {"none": "No Trojan (Baseline)", "edge": "Edge Trojan", "center": "Center Trojan"}
COLORS = {"none": "green", "edge": "orange", "center": "red"}
MARKERS = {"none": "o", "edge": "s", "center": "^"}

def parse_stats(filepath):
    """Parses a gem5 stats.txt file and returns average latency, flits injected, and flits received."""
    if not os.path.exists(filepath):
        return None, None, None
        
    avg_latency = None
    flits_injected = None
    flits_received = None
    
    with open(filepath, 'r') as f:
        for line in f:
            if "system.ruby.network.average_packet_latency" in line:
                match = re.search(r'average_packet_latency\s+([0-9.]+)', line)
                if match:
                    avg_latency = float(match.group(1))
            elif "system.ruby.network.flits_injected::total" in line:
                match = re.search(r'flits_injected::total\s+([0-9]+)', line)
                if match:
                     flits_injected = int(match.group(1))
            elif "system.ruby.network.flits_received::total" in line:
                match = re.search(r'flits_received::total\s+([0-9]+)', line)
                if match:
                     flits_received = int(match.group(1))
            
            if avg_latency is not None and flits_injected is not None and flits_received is not None:
                break
                
    return avg_latency, flits_injected, flits_received

def main():
    base_dir = "m5out/experiments"
    
    # Validation step: Ensure all flit counts match perfectly across cases for the SAME rate
    print("--- Data Validation ---")
    validation_passed = True
    for mesh in MESHES:
        for rate in RATES:
            flits = []
            for case in TROJAN_CASES:
                stats_file = f"{base_dir}/mesh_{mesh}/{case}/rate_{rate:.1f}/stats.txt"
                _, f_injected, _ = parse_stats(stats_file)
                if f_injected is not None:
                    flits.append((case, f_injected))
            
            if len(flits) == 3:
                # Check if all 3 cases injected the EXACT SAME number of flits
                case0, count0 = flits[0]
                for case, count in flits[1:]:
                     if count != count0:
                         print(f"WARNING: Flit count mismatch for Mesh {mesh}x{mesh} Rate {rate:.1f}! {case0}={count0}, {case}={count}")
                         validation_passed = False
    
    if validation_passed:
        print("PASS: Flit counts match perfectly across all Trojan variants for each specific injection rate constraint!")
        print("-----------------------")

    # Plotting step - Create individual plots for latency and throughput for 4x4 and 8x8
    plt.style.use('seaborn-v0_8-whitegrid')
    
    # We only care about 4x4 and 8x8 now
    TARGET_MESHES = [4, 8]
    
    for mesh in TARGET_MESHES:
        # ----- LATENCY PLOT -----
        fig_lat, ax_lat = plt.subplots(figsize=(8, 6))
        
        # ----- THROUGHPUT PLOT -----
        fig_thru, ax_thru = plt.subplots(figsize=(8, 6))
        
        for case in TROJAN_CASES:
            latencies = []
            throughputs = []
            valid_rates = []
            
            for rate in RATES:
                 stats_file = f"{base_dir}/mesh_{mesh}/{case}/rate_{rate:.1f}/stats.txt"
                 latency, _, received = parse_stats(stats_file)
                 if latency is not None and received is not None:
                      latencies.append(latency)
                      
                      total_cycles = 10000
                      num_nodes = mesh * mesh
                      throughput = received / total_cycles / num_nodes
                      throughputs.append(throughput)
                      valid_rates.append(rate)
            
            if latencies:
                 # Plot Latency
                 ax_lat.plot(valid_rates, latencies, label=f"{LABELS[case]}", 
                         marker=MARKERS[case], color=COLORS[case], 
                         linewidth=2, markersize=8, alpha=0.9)
                 
                 # Plot Throughput
                 ax_thru.plot(valid_rates, throughputs, label=f"{LABELS[case]}", 
                         marker=MARKERS[case], color=COLORS[case], 
                         linewidth=2, linestyle='-', markersize=8, alpha=0.9)
                 
        # Configure Latency Figure
        ax_lat.set_title(f"Average Packet Latency ({mesh}x{mesh} Mesh)", fontsize=14, fontweight='bold')
        ax_lat.set_xlabel("Injection Rate Factor (Packets/Node)", fontsize=12)
        ax_lat.set_ylabel("Average Packet Latency (Ticks)", fontsize=12)
        ax_lat.legend(loc='best', fontsize=10)
        ax_lat.grid(True, linestyle='--', alpha=0.7)
        fig_lat.tight_layout()
        out_lat = f"latency_mesh_{mesh}.png"
        fig_lat.savefig(out_lat, dpi=300, bbox_inches='tight')
        plt.close(fig_lat)
        print(f"Plot generated and saved to: {out_lat}")

        # Configure Throughput Figure
        ax_thru.set_title(f"Network Throughput ({mesh}x{mesh} Mesh)", fontsize=14, fontweight='bold')
        ax_thru.set_xlabel("Injection Rate Factor (Packets/Node)", fontsize=12)
        ax_thru.set_ylabel("Throughput (Flits / Node / Cycle)", fontsize=12)
        ax_thru.legend(loc='best', fontsize=10)
        ax_thru.grid(True, linestyle='--', alpha=0.7)
        fig_thru.tight_layout()
        out_thru = f"throughput_mesh_{mesh}.png"
        fig_thru.savefig(out_thru, dpi=300, bbox_inches='tight')
        plt.close(fig_thru)
        print(f"Plot generated and saved to: {out_thru}")

if __name__ == "__main__":
    main()
