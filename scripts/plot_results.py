#!/usr/bin/env python3
"""
Publication-Quality Plotting for Hardware Trojan Research.

Generates latency-vs-injection-rate, throughput-vs-injection-rate, trojan
impact heatmaps, and scalability comparison plots from experiment data.

Usage:
    python3 scripts/plot_results.py --results-dir results/ --output-dir plots/

Requires: matplotlib, numpy
    pip install matplotlib numpy
"""

import argparse
import json
import sys
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")  # Non-interactive backend
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and numpy required. Install with:")
    print("  pip install matplotlib numpy")
    sys.exit(1)

# Add scripts directory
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
    "figure.figsize": (8, 6),
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3,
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


# ──────────────────────────── Data Loading ────────────────────────────

def load_data(results_dir: str) -> list:
    """Load all experiment data from results directory."""
    data = extract_recursive(results_dir)
    if not data:
        print(f"WARNING: No data found in {results_dir}")
    return data


def group_data(data: list, mesh_filter: str = None) -> dict:
    """Group data by placement and injection rate.

    Returns:
        dict: {placement: {injection_rate: metrics_dict}}
    """
    grouped = {}
    for entry in data:
        placement = entry.get("placement", "unknown")
        
        # Merge 'worst_case' into 'center' as they represent the same placement
        if placement == "worst_case":
            placement = "center"

        inj_rate = entry.get("injection_rate")
        mesh = entry.get("mesh_size", "")

        if mesh_filter and mesh != mesh_filter:
            continue
        if inj_rate is None:
            continue

        if placement not in grouped:
            grouped[placement] = {}
        grouped[placement][inj_rate] = entry

    return grouped


# ──────────────────────────── Plot Functions ────────────────────────────

def plot_latency_vs_injection(data: list, mesh_size: str, output_dir: str):
    """Plot average packet latency vs injection rate (baseline vs trojan).

    Args:
        data: List of experiment result dicts.
        mesh_size: e.g. "4x4".
        output_dir: Directory to save plot.
    """
    grouped = group_data(data, mesh_filter=mesh_size)
    if not grouped:
        print(f"  No data for {mesh_size}")
        return

    fig, ax = plt.subplots()

    for placement in ["baseline", "center", "edge"]:
        if placement not in grouped:
            continue
        rates = sorted(grouped[placement].keys())
        latencies = [grouped[placement][r].get("avg_packet_latency", 0) for r in rates]

        if any(l > 0 for l in latencies):
            ax.plot(rates, latencies,
                    marker=MARKERS.get(placement, "o"),
                    color=COLORS.get(placement, "gray"),
                    label=placement.replace("_", " ").title(),
                    linewidth=2, markersize=7)

    ax.set_xlabel("Injection Rate (packets/cycle/node)")
    ax.set_ylabel("Average Packet Latency (cycles)")
    ax.set_title(f"Latency vs Injection Rate — {mesh_size} Mesh")
    ax.legend(loc="upper left")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)

    out_path = Path(output_dir) / f"latency_vs_injection_{mesh_size}.png"
    fig.savefig(str(out_path))
    plt.close(fig)
    print(f"  Saved: {out_path}")


def plot_throughput_vs_injection(data: list, mesh_size: str, output_dir: str):
    """Plot throughput vs injection rate (baseline vs trojan).

    Args:
        data: List of experiment result dicts.
        mesh_size: e.g. "4x4".
        output_dir: Directory to save plot.
    """
    grouped = group_data(data, mesh_filter=mesh_size)
    if not grouped:
        return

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
                    label=placement.replace("_", " ").title(),
                    linewidth=2, markersize=7)

    ax.set_xlabel("Injection Rate (packets/cycle/node)")
    ax.set_ylabel("Throughput (packets/tick)")
    ax.set_title(f"Throughput vs Injection Rate — {mesh_size} Mesh")
    ax.legend(loc="upper left")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)

    out_path = Path(output_dir) / f"throughput_vs_injection_{mesh_size}.png"
    fig.savefig(str(out_path))
    plt.close(fig)
    print(f"  Saved: {out_path}")


def plot_scalability_comparison(data: list, output_dir: str):
    """Plot latency across mesh sizes for worst-case trojan vs baseline.

    Shows how trojan impact scales with network size.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    for mesh_size in ["4x4", "8x8", "16x16"]:
        grouped = group_data(data, mesh_filter=mesh_size)

        for placement, ax, title in [
            ("baseline", ax1, "Baseline (No Trojan)"),
            ("center", ax2, "Center Trojan"),
        ]:
            if placement not in grouped:
                continue

            rates = sorted(grouped[placement].keys())
            latencies = [grouped[placement][r].get("avg_packet_latency", 0) for r in rates]

            if any(l > 0 for l in latencies):
                ax.plot(rates, latencies, marker="o", label=f"{mesh_size}",
                        linewidth=2, markersize=6)

    for ax, title in [(ax1, "Baseline (No Trojan)"), (ax2, "Center Trojan")]:
        ax.set_xlabel("Injection Rate")
        ax.set_ylabel("Average Packet Latency (cycles)")
        ax.set_title(title)
        ax.legend()
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)

    fig.suptitle("Scalability: Trojan Impact Across Mesh Sizes", fontsize=16, y=1.02)
    fig.tight_layout()

    out_path = Path(output_dir) / "scalability_comparison.png"
    fig.savefig(str(out_path))
    plt.close(fig)
    print(f"  Saved: {out_path}")


def plot_trojan_heatmap(data: list, mesh_size: str, output_dir: str):
    """Plot heatmap showing trojan impact by router position.

    Requires data from location_sweep with per-router results.
    """
    # Filter to this mesh size and find per-router data
    mesh_dim = int(mesh_size.split("x")[0])
    router_data = {}

    for entry in data:
        if entry.get("mesh_size") != mesh_size:
            continue
        if "trojan_router" not in entry:
            continue
        router_id = entry["trojan_router"]
        latency = entry.get("avg_packet_latency", 0)
        router_data[router_id] = latency

    if not router_data:
        print(f"  No per-router data for heatmap ({mesh_size})")
        return

    # Get baseline latency
    baseline_latency = 0
    for entry in data:
        if entry.get("mesh_size") == mesh_size and entry.get("placement") == "baseline":
            baseline_latency = entry.get("avg_packet_latency", 0)
            break

    # Build grid
    grid = np.zeros((mesh_dim, mesh_dim))
    for router_id, latency in router_data.items():
        row = router_id // mesh_dim
        col = router_id % mesh_dim
        if baseline_latency > 0:
            grid[row][col] = ((latency - baseline_latency) / baseline_latency) * 100
        else:
            grid[row][col] = latency

    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(grid, cmap="YlOrRd", interpolation="nearest")
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Latency Increase (%)" if baseline_latency > 0 else "Avg Latency (cycles)")

    # Annotate cells
    for i in range(mesh_dim):
        for j in range(mesh_dim):
            router_id = i * mesh_dim + j
            if router_id in router_data:
                ax.text(j, i, f"R{router_id}\n{grid[i][j]:.1f}%",
                        ha="center", va="center", fontsize=9, fontweight="bold")
            else:
                ax.text(j, i, f"R{router_id}\n—",
                        ha="center", va="center", fontsize=9, color="gray")

    ax.set_title(f"Trojan Impact Heatmap — {mesh_size} Mesh")
    ax.set_xlabel("Column")
    ax.set_ylabel("Row")
    ax.set_xticks(range(mesh_dim))
    ax.set_yticks(range(mesh_dim))

    out_path = Path(output_dir) / f"trojan_heatmap_{mesh_size}.png"
    fig.savefig(str(out_path))
    plt.close(fig)
    print(f"  Saved: {out_path}")


def plot_degradation_bar(data: list, output_dir: str):
    """Bar chart comparing center vs edge trojan degradation."""
    fig, ax = plt.subplots(figsize=(10, 6))

    mesh_sizes = ["4x4", "8x8", "16x16"]
    x = np.arange(len(mesh_sizes))
    width = 0.25

    for i, placement in enumerate(["baseline", "center", "edge"]):
        latencies = []
        for mesh in mesh_sizes:
            grouped = group_data(data, mesh_filter=mesh)
            if placement in grouped:
                # Use injection rate 0.1 as reference
                entry = grouped[placement].get(0.1, {})
                latencies.append(entry.get("avg_packet_latency", 0))
            else:
                latencies.append(0)

        if any(l > 0 for l in latencies):
            bars = ax.bar(x + i * width, latencies, width,
                          label=placement.replace("_", " ").title(),
                          color=COLORS.get(placement, "gray"))

    ax.set_xlabel("Mesh Size")
    ax.set_ylabel("Average Packet Latency (cycles)")
    ax.set_title("Trojan Placement Impact Comparison (inj_rate=0.1)")
    ax.set_xticks(x + width)
    ax.set_xticklabels(mesh_sizes)
    ax.legend()

    out_path = Path(output_dir) / "degradation_comparison.png"
    fig.savefig(str(out_path))
    plt.close(fig)
    print(f"  Saved: {out_path}")


# ──────────────────────────── Main ────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Generate publication-quality plots from experiment data"
    )
    parser.add_argument("--results-dir", type=str, default="results/",
                        help="Root results directory")
    parser.add_argument("--output-dir", type=str, default="plots/",
                        help="Directory to save plots")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Loading experiment data...")
    data = load_data(args.results_dir)
    print(f"  Found {len(data)} experiment result(s)")

    if not data:
        print("No data found. Run experiments first.")
        sys.exit(1)

    print("\nGenerating plots...")

    for mesh in ["4x4", "8x8", "16x16"]:
        plot_latency_vs_injection(data, mesh, str(output_dir))
        plot_throughput_vs_injection(data, mesh, str(output_dir))
        plot_trojan_heatmap(data, mesh, str(output_dir))

    plot_scalability_comparison(data, str(output_dir))
    plot_degradation_bar(data, str(output_dir))

    print(f"\nAll plots saved to {output_dir}/")


if __name__ == "__main__":
    main()
