#!/usr/bin/env python3
"""
Interactive Plotting for NoC Hardware Trojan Research.

Generates 4 graph types per mesh size, each comparing baseline vs center
trojan vs edge trojan. Plots are displayed interactively AND saved as PNG.

Graph Types:
  1. Latency vs Injection Rate
  2. Throughput vs Injection Rate
  3. Latency vs Time (at fixed injection rate)
  4. Throughput vs Time (at fixed injection rate)

Usage:
    python3 scripts/plot_all_graphs.py --results-dir results/ --output-dir plots/
    python3 scripts/plot_all_graphs.py --results-dir results/ --no-show   # save only

Requires: matplotlib, numpy
"""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import matplotlib
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and numpy required. Install with:")
    print("  pip install matplotlib numpy")
    sys.exit(1)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_stats import extract_recursive


# ──────────────────────────── Style Config ────────────────────────────

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 12,
    "axes.labelsize": 14,
    "axes.titlesize": 16,
    "legend.fontsize": 11,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "figure.figsize": (10, 7),
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.facecolor": "#fafafa",
})

COLORS = {
    "baseline": "#2196F3",   # Blue
    "center":   "#F44336",   # Red
    "edge":     "#FF9800",   # Orange
}

MARKERS = {
    "baseline": "o",
    "center": "s",
    "edge": "^",
}

LABELS = {
    "baseline": "Baseline (No Trojan)",
    "center":   "Center Trojan",
    "edge":     "Edge Trojan",
}

MESH_SIZES = ["4x4", "8x8", "16x16"]


# ──────────────────────────── Data Loading ────────────────────────────

def load_data(results_dir: str) -> list:
    """Load all experiment data from results directory."""
    data = extract_recursive(results_dir)
    if not data:
        print(f"WARNING: No data found in {results_dir}")
    return data


def group_by_injection_rate(data: list, mesh_filter: str) -> dict:
    """Group data by placement and injection rate for sweep graphs.

    Returns:
        dict: {placement: {injection_rate: metrics_dict}}
    """
    grouped = {}
    for entry in data:
        placement = entry.get("placement", "unknown")
        # Merge 'worst_case' into 'center'
        if placement == "worst_case":
            placement = "center"

        inj_rate = entry.get("injection_rate")
        mesh = entry.get("mesh_size", "")

        if mesh != mesh_filter or inj_rate is None:
            continue

        # Skip timeseries data
        directory = entry.get("directory", "")
        if "timeseries" in directory:
            continue

        if placement not in grouped:
            grouped[placement] = {}
        grouped[placement][inj_rate] = entry

    return grouped


def get_time_series_data(data: list, mesh_size: str) -> dict:
    """Extract time-series latency/throughput data from the loaded data list.

    Returns:
        dict: {placement: [(sim_ticks, latency, throughput), ...]}
    """
    result = {"baseline": [], "center": [], "edge": []}
    for entry in data:
        mesh = entry.get("mesh_size", "")
        if mesh != mesh_size:
            continue
            
        directory = entry.get("directory", "")
        if "timeseries" not in directory:
            continue
            
        placement = entry.get("placement", "unknown")
        if placement == "worst_case":
            placement = "center"
            
        sim_ticks = entry.get("sim_ticks", 0)
        latency = entry.get("avg_packet_latency", 0)
        received = entry.get("packets_received", 0)
        throughput = received / sim_ticks if sim_ticks > 0 else 0
        
        if placement in result and sim_ticks > 0:
            result[placement].append((sim_ticks, latency, throughput))
            
    # Sort each list by sim_ticks
    for p in result:
        result[p].sort(key=lambda x: x[0])
        
    return result


# ──────────────────────────── Plot Functions ────────────────────────────

def plot_latency_vs_injection(data: list, mesh_size: str, output_dir: str):
    """Plot 1: Average packet latency vs injection rate."""
    grouped = group_by_injection_rate(data, mesh_filter=mesh_size)
    if not grouped:
        print(f"  No data for {mesh_size} (latency vs injection)")
        return None

    fig, ax = plt.subplots()

    for placement in ["baseline", "center", "edge"]:
        if placement not in grouped:
            continue
        rates = sorted(grouped[placement].keys())
        latencies = [grouped[placement][r].get("avg_packet_latency", 0)
                     for r in rates]

        if any(l > 0 for l in latencies):
            ax.plot(rates, latencies,
                    marker=MARKERS.get(placement, "o"),
                    color=COLORS.get(placement, "gray"),
                    label=LABELS.get(placement, placement),
                    linewidth=2.5, markersize=8, alpha=0.9)

    ax.set_xlabel("Injection Rate (packets/cycle/node)")
    ax.set_ylabel("Average Packet Latency (cycles)")
    ax.set_title(f"Latency vs Injection Rate — {mesh_size} Mesh")
    ax.legend(loc="upper left", framealpha=0.9, edgecolor="gray")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    out_path = Path(output_dir) / f"latency_vs_injection_{mesh_size}.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_throughput_vs_injection(data: list, mesh_size: str, output_dir: str):
    """Plot 2: Throughput vs injection rate."""
    grouped = group_by_injection_rate(data, mesh_filter=mesh_size)
    if not grouped:
        print(f"  No data for {mesh_size} (throughput vs injection)")
        return None

    fig, ax = plt.subplots()

    for placement in ["baseline", "center", "edge"]:
        if placement not in grouped:
            continue
        rates = sorted(grouped[placement].keys())
        throughputs = []
        for r in rates:
            entry = grouped[placement][r]
            received = entry.get("packets_received", 0)
            sim_ticks = entry.get("sim_ticks", 1)
            tp = received / sim_ticks if sim_ticks > 0 else 0
            throughputs.append(tp)

        if any(t > 0 for t in throughputs):
            ax.plot(rates, throughputs,
                    marker=MARKERS.get(placement, "o"),
                    color=COLORS.get(placement, "gray"),
                    label=LABELS.get(placement, placement),
                    linewidth=2.5, markersize=8, alpha=0.9)

    ax.set_xlabel("Injection Rate (packets/cycle/node)")
    ax.set_ylabel("Throughput (packets/tick)")
    ax.set_title(f"Throughput vs Injection Rate — {mesh_size} Mesh")
    ax.legend(loc="upper left", framealpha=0.9, edgecolor="gray")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    out_path = Path(output_dir) / f"throughput_vs_injection_{mesh_size}.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_latency_vs_time(data: list, mesh_size: str, output_dir: str):
    """Plot 3: Latency vs simulation time at fixed injection rate."""
    ts_data = get_time_series_data(data, mesh_size)
    if not ts_data:
        print(f"  No time-series data for {mesh_size} (latency vs time)")
        return None

    fig, ax = plt.subplots()

    for placement in ["baseline", "center", "edge"]:
        if placement not in ts_data:
            continue
        entries = ts_data[placement]
        ticks = [e[0] for e in entries]
        latencies = [e[1] for e in entries]

        if any(l > 0 for l in latencies):
            ax.plot(ticks, latencies,
                    marker=MARKERS.get(placement, "o"),
                    color=COLORS.get(placement, "gray"),
                    label=LABELS.get(placement, placement),
                    linewidth=2.5, markersize=8, alpha=0.9)

    ax.set_xlabel("Simulation Time (ticks)")
    ax.set_ylabel("Average Packet Latency (cycles)")
    ax.set_title(f"Latency vs Time — {mesh_size} Mesh (inj_rate=0.1)")
    ax.legend(loc="upper left", framealpha=0.9, edgecolor="gray")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    out_path = Path(output_dir) / f"latency_vs_time_{mesh_size}.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_throughput_vs_time(data: list, mesh_size: str, output_dir: str):
    """Plot 4: Throughput vs simulation time at fixed injection rate."""
    ts_data = get_time_series_data(data, mesh_size)
    if not ts_data:
        print(f"  No time-series data for {mesh_size} (throughput vs time)")
        return None

    fig, ax = plt.subplots()

    for placement in ["baseline", "center", "edge"]:
        if placement not in ts_data:
            continue
        entries = ts_data[placement]
        ticks = [e[0] for e in entries]
        throughputs = [e[2] for e in entries]

        if any(t > 0 for t in throughputs):
            ax.plot(ticks, throughputs,
                    marker=MARKERS.get(placement, "o"),
                    color=COLORS.get(placement, "gray"),
                    label=LABELS.get(placement, placement),
                    linewidth=2.5, markersize=8, alpha=0.9)

    ax.set_xlabel("Simulation Time (ticks)")
    ax.set_ylabel("Throughput (packets/tick)")
    ax.set_title(f"Throughput vs Time — {mesh_size} Mesh (inj_rate=0.1)")
    ax.legend(loc="upper left", framealpha=0.9, edgecolor="gray")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    out_path = Path(output_dir) / f"throughput_vs_time_{mesh_size}.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_trojan_impact_summary(data: list, output_dir: str):
    """Summary bar chart: trojan impact (% latency increase) across meshes."""
    fig, ax = plt.subplots(figsize=(12, 7))

    mesh_sizes_present = []
    center_degradations = []
    edge_degradations = []

    for mesh in MESH_SIZES:
        grouped = group_by_injection_rate(data, mesh_filter=mesh)
        if "baseline" not in grouped:
            continue

        # Use injection rate 0.1 as reference
        bl_entry = grouped["baseline"].get(0.1, {})
        bl_lat = bl_entry.get("avg_packet_latency", 0)

        center_lat = 0
        edge_lat = 0
        if "center" in grouped:
            c_entry = grouped["center"].get(0.1, {})
            center_lat = c_entry.get("avg_packet_latency", 0)
        if "edge" in grouped:
            e_entry = grouped["edge"].get(0.1, {})
            edge_lat = e_entry.get("avg_packet_latency", 0)

        if bl_lat > 0:
            mesh_sizes_present.append(mesh)
            center_deg = ((center_lat - bl_lat) / bl_lat * 100) if center_lat > 0 else 0
            edge_deg = ((edge_lat - bl_lat) / bl_lat * 100) if edge_lat > 0 else 0
            center_degradations.append(center_deg)
            edge_degradations.append(edge_deg)

    if not mesh_sizes_present:
        print("  No data for trojan impact summary")
        return None

    x = np.arange(len(mesh_sizes_present))
    width = 0.35

    bars1 = ax.bar(x - width/2, center_degradations, width,
                   label="Center Trojan", color=COLORS["center"], alpha=0.85)
    bars2 = ax.bar(x + width/2, edge_degradations, width,
                   label="Edge Trojan", color=COLORS["edge"], alpha=0.85)

    # Add value labels on bars
    for bar in bars1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2., h + 0.5,
                f'{h:.1f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')
    for bar in bars2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2., h + 0.5,
                f'{h:.1f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_xlabel("Mesh Size")
    ax.set_ylabel("Latency Increase (%)")
    ax.set_title("Trojan Impact Summary — Latency Degradation at inj_rate=0.1")
    ax.set_xticks(x)
    ax.set_xticklabels(mesh_sizes_present)
    ax.legend(framealpha=0.9, edgecolor="gray")
    ax.set_ylim(bottom=0)
    fig.tight_layout()

    out_path = Path(output_dir) / "trojan_impact_summary.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_scalability_comparison(data: list, output_dir: str):
    """Side-by-side: baseline vs center trojan latency across mesh sizes."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

    for mesh_size in MESH_SIZES:
        grouped = group_by_injection_rate(data, mesh_filter=mesh_size)

        for placement, ax, title in [
            ("baseline", ax1, "Baseline (No Trojan)"),
            ("center", ax2, "Center Trojan"),
        ]:
            if placement not in grouped:
                continue
            rates = sorted(grouped[placement].keys())
            latencies = [grouped[placement][r].get("avg_packet_latency", 0)
                         for r in rates]

            if any(l > 0 for l in latencies):
                ax.plot(rates, latencies, marker="o", label=f"{mesh_size}",
                        linewidth=2.5, markersize=7, alpha=0.9)

    for ax, title in [(ax1, "Baseline (No Trojan)"), (ax2, "Center Trojan")]:
        ax.set_xlabel("Injection Rate")
        ax.set_ylabel("Average Packet Latency (cycles)")
        ax.set_title(title)
        ax.legend(framealpha=0.9, edgecolor="gray")
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)

    fig.suptitle("Scalability: Trojan Impact Across Mesh Sizes",
                 fontsize=18, fontweight="bold", y=1.02)
    fig.tight_layout()

    out_path = Path(output_dir) / "scalability_comparison.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


def plot_all_12_panels(data: list, output_dir: str):
    """Plot all 12 graphs in a single figure (4 graph types x 3 mesh sizes)."""
    fig, axes = plt.subplots(4, 3, figsize=(20, 20))
    
    for col, mesh in enumerate(MESH_SIZES):
        # Row 0: Latency vs Injection
        ax = axes[0, col]
        grouped = group_by_injection_rate(data, mesh_filter=mesh)
        for placement in ["baseline", "center", "edge"]:
            if placement in grouped:
                rates = sorted(grouped[placement].keys())
                latencies = [grouped[placement][r].get("avg_packet_latency", 0) for r in rates]
                if any(l > 0 for l in latencies):
                    ax.plot(rates, latencies, marker=MARKERS.get(placement, "o"),
                            color=COLORS.get(placement, "gray"), label=LABELS.get(placement, placement),
                            linewidth=2.5, markersize=8, alpha=0.9)
        ax.set_title(f"Latency vs Inj Rate — {mesh}")
        ax.set_xlabel("Injection Rate")
        ax.set_ylabel("Latency (cycles)")
        if col == 0: ax.legend(framealpha=0.9)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        
        # Row 1: Throughput vs Injection
        ax = axes[1, col]
        for placement in ["baseline", "center", "edge"]:
            if placement in grouped:
                rates = sorted(grouped[placement].keys())
                tps = []
                for r in rates:
                    entry = grouped[placement][r]
                    sim_ticks = entry.get("sim_ticks", 1)
                    tp = entry.get("packets_received", 0) / sim_ticks if sim_ticks > 0 else 0
                    tps.append(tp)
                if any(t > 0 for t in tps):
                    ax.plot(rates, tps, marker=MARKERS.get(placement, "o"),
                            color=COLORS.get(placement, "gray"), label=LABELS.get(placement, placement),
                            linewidth=2.5, markersize=8, alpha=0.9)
        ax.set_title(f"Throughput vs Inj Rate — {mesh}")
        ax.set_xlabel("Injection Rate")
        ax.set_ylabel("Throughput (pkts/tick)")
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        
        # Row 2: Latency vs Time
        ax = axes[2, col]
        ts_data = get_time_series_data(data, mesh)
        for placement in ["baseline", "center", "edge"]:
            if placement in ts_data and ts_data[placement]:
                ticks = [e[0] for e in ts_data[placement]]
                latencies = [e[1] for e in ts_data[placement]]
                if any(l > 0 for l in latencies):
                    ax.plot(ticks, latencies, marker=MARKERS.get(placement, "o"),
                            color=COLORS.get(placement, "gray"), label=LABELS.get(placement, placement),
                            linewidth=2.5, markersize=8, alpha=0.9)
        ax.set_title(f"Latency vs Time — {mesh}")
        ax.set_xlabel("Time (ticks)")
        ax.set_ylabel("Latency (cycles)")
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        
        # Row 3: Throughput vs Time
        ax = axes[3, col]
        for placement in ["baseline", "center", "edge"]:
            if placement in ts_data and ts_data[placement]:
                ticks = [e[0] for e in ts_data[placement]]
                tps = [e[2] for e in ts_data[placement]]
                if any(l > 0 for l in tps):
                    ax.plot(ticks, tps, marker=MARKERS.get(placement, "o"),
                            color=COLORS.get(placement, "gray"), label=LABELS.get(placement, placement),
                            linewidth=2.5, markersize=8, alpha=0.9)
        ax.set_title(f"Throughput vs Time — {mesh}")
        ax.set_xlabel("Time (ticks)")
        ax.set_ylabel("Throughput (pkts/tick)")
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)

    fig.tight_layout()
    out_path = Path(output_dir) / "all_12_panels_summary.png"
    fig.savefig(str(out_path), bbox_inches="tight")
    print(f"  📊 Saved: {out_path}")
    return fig


# ──────────────────────────── Main ────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Generate interactive plots from experiment data"
    )
    parser.add_argument("--results-dir", type=str, default="results/",
                        help="Root results directory")
    parser.add_argument("--output-dir", type=str, default="plots/",
                        help="Directory to save PNG plots")
    parser.add_argument("--no-show", action="store_true",
                        help="Don't show interactive plots (save only)")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Loading experiment data...")
    data = load_data(args.results_dir)
    print(f"  Found {len(data)} experiment result(s)")

    if not data:
        print("No data found. Run experiments first:")
        print("  python3 experiments/run_all_experiments.py")
        sys.exit(1)

    all_figs = []

    # Per-mesh graphs
    for mesh in MESH_SIZES:
        print(f"\n{'─'*50}")
        print(f"Generating plots for {mesh} mesh...")
        print(f"{'─'*50}")

        fig = plot_latency_vs_injection(data, mesh, str(output_dir))
        if fig:
            all_figs.append(fig)

        fig = plot_throughput_vs_injection(data, mesh, str(output_dir))
        if fig:
            all_figs.append(fig)

        fig = plot_latency_vs_time(data, mesh, str(output_dir))
        if fig:
            all_figs.append(fig)

        fig = plot_throughput_vs_time(data, mesh, str(output_dir))
        if fig:
            all_figs.append(fig)

    # Summary graphs
    print(f"\n{'─'*50}")
    print("Generating summary plots...")
    print(f"{'─'*50}")

    fig = plot_trojan_impact_summary(data, str(output_dir))
    if fig:
        all_figs.append(fig)

    fig = plot_scalability_comparison(data, str(output_dir))
    if fig:
        all_figs.append(fig)

    fig = plot_all_12_panels(data, str(output_dir))
    if fig:
        all_figs.append(fig)

    print(f"\n{'='*50}")
    print(f"All plots saved to {output_dir}/")
    print(f"Total: {len(all_figs)} graphs generated")
    print(f"{'='*50}")

    # Show interactive
    if not args.no_show and all_figs:
        print("\nDisplaying plots interactively (close windows to exit)...")
        plt.show()


if __name__ == "__main__":
    main()
