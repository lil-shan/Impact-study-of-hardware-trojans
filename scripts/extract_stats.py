#!/usr/bin/env python3
"""
Extract metrics from gem5 stats.txt and terminal.log files.

Parses simulation output to extract latency, throughput, and trojan
activation statistics into a structured JSON format.

Usage:
    python3 scripts/extract_stats.py results/4x4/baseline/inj_0.1/
    python3 scripts/extract_stats.py results/ --recursive --output results/all_data.json
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


def parse_stats_file(stats_path: str) -> dict:
    """Parse a gem5 stats.txt file and extract key metrics.

    Args:
        stats_path: Path to the stats.txt file.

    Returns:
        dict: Extracted metrics.
    """
    metrics = {}
    patterns = {
        "packets_injected": r"system\.ruby\.network\.packets_injected::total\s+(\d+)",
        "packets_received": r"system\.ruby\.network\.packets_received::total\s+(\d+)",
        "avg_packet_latency": r"system\.ruby\.network\.average_packet_latency\s+([\d.]+)",
        "avg_flit_latency": r"system\.ruby\.network\.average_flit_latency\s+([\d.]+)",
        "avg_packet_network_latency": r"system\.ruby\.network\.average_packet_network_latency\s+([\d.]+)",
        "avg_packet_queueing_latency": r"system\.ruby\.network\.average_packet_queueing_latency\s+([\d.]+)",
        "avg_hops": r"system\.ruby\.network\.average_hops\s+([\d.]+)",
        "total_hops": r"system\.ruby\.network\.total_hops\s+(\d+)",
        "flits_injected": r"system\.ruby\.network\.flits_injected::total\s+(\d+)",
        "flits_received": r"system\.ruby\.network\.flits_received::total\s+(\d+)",
        "avg_link_utilization": r"system\.ruby\.network\.average_link_utilization\s+([\d.]+)",
        "sim_ticks": r"simTicks\s+(\d+)",
        "sim_seconds": r"simSeconds\s+([\d.e+-]+)",
    }

    try:
        with open(stats_path, "r") as f:
            content = f.read()
    except FileNotFoundError:
        return {"error": f"File not found: {stats_path}"}

    for key, pattern in patterns.items():
        match = re.search(pattern, content)
        if match:
            value = match.group(1)
            # Try to parse as int, then float
            try:
                metrics[key] = int(value)
            except ValueError:
                try:
                    metrics[key] = float(value)
                except ValueError:
                    metrics[key] = value

    # Calculate throughput: packets_received / sim_ticks (in cycles)
    if "packets_received" in metrics and "sim_ticks" in metrics:
        # gem5 ticks are in picoseconds by default (1ps = 1 tick)
        # For Garnet standalone, we use sim_ticks directly as they represent cycles
        sim_ticks = metrics["sim_ticks"]
        if sim_ticks > 0:
            metrics["throughput"] = metrics["packets_received"] / sim_ticks
        else:
            metrics["throughput"] = 0.0

    return metrics


def parse_terminal_log(log_path: str) -> dict:
    """Parse terminal.log for trojan activation information.

    Args:
        log_path: Path to the terminal.log file.

    Returns:
        dict: Trojan-related counts.
    """
    trojan_stats = {
        "trojan_bounces": 0,
        "trojan_random_misroutes": 0,
        "total_trojan_activations": 0,
    }

    try:
        with open(log_path, "r") as f:
            for line in f:
                if "TROJAN BOUNCE" in line:
                    trojan_stats["trojan_bounces"] += 1
                elif "TROJAN RANDOM" in line:
                    trojan_stats["trojan_random_misroutes"] += 1
    except FileNotFoundError:
        trojan_stats["error"] = f"Log not found: {log_path}"
        return trojan_stats

    trojan_stats["total_trojan_activations"] = (
        trojan_stats["trojan_bounces"] + trojan_stats["trojan_random_misroutes"]
    )
    return trojan_stats


def extract_from_directory(result_dir: str) -> dict:
    """Extract all metrics from a single experiment directory.

    Args:
        result_dir: Path to experiment results directory (containing stats.txt).

    Returns:
        dict: Combined metrics from stats.txt and terminal.log.
    """
    result_dir = Path(result_dir)
    data = {"directory": str(result_dir)}

    # Parse stats.txt
    stats_file = result_dir / "stats.txt"
    if stats_file.exists():
        data.update(parse_stats_file(str(stats_file)))
    else:
        data["error_stats"] = "stats.txt not found"

    # Parse terminal.log
    log_file = result_dir / "terminal.log"
    if log_file.exists():
        data.update(parse_terminal_log(str(log_file)))

    # Extract experiment metadata from directory path
    # Expected: results/<mesh>/<placement>/inj_<rate>/
    parts = result_dir.parts
    for i, part in enumerate(parts):
        if "x" in part and part.replace("x", "").isdigit():
            data["mesh_size"] = part
        if part.startswith("inj_"):
            try:
                data["injection_rate"] = float(part.replace("inj_", ""))
            except ValueError:
                pass
        if part in ("baseline", "center", "edge", "worst_case"):
            data["placement"] = part
        if part.startswith("router_"):
            try:
                data["trojan_router"] = int(part.replace("router_", ""))
            except ValueError:
                pass

    return data


def extract_recursive(root_dir: str) -> list:
    """Recursively find all experiment directories and extract metrics.

    Args:
        root_dir: Root results directory.

    Returns:
        list: List of metric dicts for each experiment.
    """
    all_data = []
    root = Path(root_dir)

    for stats_file in sorted(root.rglob("stats.txt")):
        experiment_dir = stats_file.parent
        data = extract_from_directory(str(experiment_dir))
        all_data.append(data)

    return all_data


def main():
    parser = argparse.ArgumentParser(
        description="Extract metrics from gem5 simulation results"
    )
    parser.add_argument("path", help="Path to experiment directory or results root")
    parser.add_argument("--recursive", "-r", action="store_true",
                        help="Recursively search for stats.txt")
    parser.add_argument("--output", "-o", type=str, default=None,
                        help="Output JSON file path")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    if args.recursive:
        data = extract_recursive(args.path)
        print(f"Found {len(data)} experiment(s)")
    else:
        data = extract_from_directory(args.path)

    # Output
    indent = 2 if args.pretty else None
    json_str = json.dumps(data, indent=indent, default=str)

    if args.output:
        with open(args.output, "w") as f:
            f.write(json_str)
        print(f"Results saved to {args.output}")
    else:
        print(json_str)


if __name__ == "__main__":
    main()
