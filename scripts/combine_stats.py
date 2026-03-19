#!/usr/bin/env python3
import sys
from pathlib import Path
import re

def combine(results_dir):
    results_dir = Path(results_dir)
    stats_files = sorted(results_dir.rglob("stats.txt"))
    pattern = re.compile(r'simTicks|system\.ruby\.network\.(average_hops|average_packet_latency|flits_injected|flits_received|packets_received)')
    
    out_file = results_dir / "combined_stats.txt"
    with open(out_file, "w") as out:
        for f in stats_files:
            out.write("================================================================\n")
            out.write(f"SOURCE: {f}\n")
            out.write("================================================================\n")
            try:
                with open(f, "r") as inf:
                    for line in inf:
                        if pattern.search(line):
                            out.write(line)
            except Exception as e:
                pass
            out.write("\n")
    print(f"Stats combined into {out_file} from {len(stats_files)} files")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        combine(sys.argv[1])
    else:
        print("Usage: python3 combine_stats.py <results_dir>")
