#!/usr/bin/env python3
"""
plot_comparison.py — Compare 3 Trojan configs side by side.

Generates latency vs injection rate and throughput vs injection rate
for each mesh, plus combined comparison panels.

Reads from:
  - results_v2/ (V2: Type 3 equal-prob, 500/25000)
  - results_v3/ (V3: Type 1 bounce-back, 1000/20000)

Baseline is shared (uses results_v2 baseline).
"""

import os
import sys
import re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INJECTION_RATES = [0.001, 0.002, 0.005, 0.008, 0.01, 0.02, 0.03, 0.05,
                   0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]

MESHES = {
    '4x4':  {'center': 'router_5',   'edge': 'router_0'},
    '8x8':  {'center': 'router_27',  'edge': 'router_0'},
    '16x16': {'center': 'router_119', 'edge': 'router_0'},
}

PLOT_DIR = 'plots_comparison'


def parse_stats(stats_path):
    """Extract latency, packets_received, simTicks from stats.txt."""
    if not os.path.exists(stats_path):
        return None
    try:
        with open(stats_path) as f:
            content = f.read()
        lat_match = re.search(r'average_packet_latency\s+(\S+)', content)
        recv_match = re.search(r'packets_received::total\s+(\S+)', content)
        ticks_match = re.search(r'simTicks\s+(\S+)', content)
        if not lat_match or not recv_match:
            return None
        lat = float(lat_match.group(1))
        recv = int(recv_match.group(1))
        ticks = int(ticks_match.group(1)) if ticks_match else 1
        return {'latency': lat, 'recv': recv, 'ticks': ticks,
                'throughput': recv / ticks if ticks > 0 else 0}
    except:
        return None


def load_data(results_dir, mesh, placement, router=None):
    """Load injection rate sweep data."""
    rates, lats, tputs = [], [], []
    for rate in INJECTION_RATES:
        if placement == 'baseline':
            path = os.path.join(results_dir, mesh, 'baseline', f'inj_{rate}', 'stats.txt')
        else:
            path = os.path.join(results_dir, mesh, placement, router, f'inj_{rate}', 'stats.txt')
        data = parse_stats(path)
        if data:
            rates.append(rate)
            lats.append(data['latency'])
            tputs.append(data['throughput'])
    return rates, lats, tputs


def plot_mesh_comparison(mesh):
    """Generate latency and throughput plots comparing V2 vs V3 for one mesh."""
    router_center = MESHES[mesh]['center']
    router_edge = MESHES[mesh]['edge']

    # Load V2 data (Type 3 equal-prob 500/25000)
    v2_base_r, v2_base_lat, v2_base_tp = load_data('results_v2', mesh, 'baseline')
    v2_center_r, v2_center_lat, v2_center_tp = load_data('results_v2', mesh, 'center', router_center)
    v2_edge_r, v2_edge_lat, v2_edge_tp = load_data('results_v2', mesh, 'edge', router_edge)

    # Load V3 data (Type 1 bounce-back 1000/20000)
    v3_base_r, v3_base_lat, v3_base_tp = load_data('results_v3', mesh, 'baseline')
    v3_center_r, v3_center_lat, v3_center_tp = load_data('results_v3', mesh, 'center', router_center)
    v3_edge_r, v3_edge_lat, v3_edge_tp = load_data('results_v3', mesh, 'edge', router_edge)

    # Use V2 baseline as primary (should be same as V3 baseline)
    base_r, base_lat, base_tp = v2_base_r, v2_base_lat, v2_base_tp

    # ── Latency vs Injection Rate ──
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.plot(base_r, base_lat, 'b-o', linewidth=2, markersize=6, label='Baseline (No Trojan)', zorder=5)

    # V2 center & edge
    if v2_center_r:
        ax.plot(v2_center_r, v2_center_lat, 'r--s', linewidth=2, markersize=6,
                label=f'V2 Center (Type3 500/25k)', alpha=0.8)
    if v2_edge_r:
        ax.plot(v2_edge_r, v2_edge_lat, 'r-^', linewidth=1.5, markersize=5,
                label=f'V2 Edge (Type3 500/25k)', alpha=0.6)

    # V3 center & edge
    if v3_center_r:
        ax.plot(v3_center_r, v3_center_lat, 'g--D', linewidth=2, markersize=6,
                label=f'V3 Center (Type1 1k/20k)', alpha=0.8)
    if v3_edge_r:
        ax.plot(v3_edge_r, v3_edge_lat, 'g-v', linewidth=1.5, markersize=5,
                label=f'V3 Edge (Type1 1k/20k)', alpha=0.6)

    ax.set_xlabel('Injection Rate (packets/cycle/node)', fontsize=13)
    ax.set_ylabel('Average Packet Latency (cycles)', fontsize=13)
    ax.set_title(f'{mesh} Mesh — Latency vs Injection Rate (V2 vs V3 Trojan)', fontsize=14, fontweight='bold')
    ax.legend(fontsize=10, loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_xscale('log')
    plt.tight_layout()
    path = os.path.join(PLOT_DIR, f'latency_vs_injection_{mesh}_comparison.png')
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'  📊 Saved: {path}')

    # ── Throughput vs Injection Rate ──
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.plot(base_r, base_tp, 'b-o', linewidth=2, markersize=6, label='Baseline (No Trojan)', zorder=5)

    if v2_center_r:
        ax.plot(v2_center_r, v2_center_tp, 'r--s', linewidth=2, markersize=6,
                label=f'V2 Center (Type3 500/25k)', alpha=0.8)
    if v2_edge_r:
        ax.plot(v2_edge_r, v2_edge_tp, 'r-^', linewidth=1.5, markersize=5,
                label=f'V2 Edge (Type3 500/25k)', alpha=0.6)

    if v3_center_r:
        ax.plot(v3_center_r, v3_center_tp, 'g--D', linewidth=2, markersize=6,
                label=f'V3 Center (Type1 1k/20k)', alpha=0.8)
    if v3_edge_r:
        ax.plot(v3_edge_r, v3_edge_tp, 'g-v', linewidth=1.5, markersize=5,
                label=f'V3 Edge (Type1 1k/20k)', alpha=0.6)

    ax.set_xlabel('Injection Rate (packets/cycle/node)', fontsize=13)
    ax.set_ylabel('Throughput (packets/tick)', fontsize=13)
    ax.set_title(f'{mesh} Mesh — Throughput vs Injection Rate (V2 vs V3 Trojan)', fontsize=14, fontweight='bold')
    ax.legend(fontsize=10, loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_xscale('log')
    plt.tight_layout()
    path = os.path.join(PLOT_DIR, f'throughput_vs_injection_{mesh}_comparison.png')
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'  📊 Saved: {path}')

    return {
        'v2_center_count': len(v2_center_r),
        'v2_edge_count': len(v2_edge_r),
        'v3_center_count': len(v3_center_r),
        'v3_edge_count': len(v3_edge_r),
    }


def plot_combined_summary():
    """Generate a 6-panel summary (3 meshes × 2 metrics)."""
    fig, axes = plt.subplots(3, 2, figsize=(20, 18))

    for idx, mesh in enumerate(['4x4', '8x8', '16x16']):
        router_center = MESHES[mesh]['center']
        router_edge = MESHES[mesh]['edge']

        base_r, base_lat, base_tp = load_data('results_v2', mesh, 'baseline')
        v2_center_r, v2_center_lat, v2_center_tp = load_data('results_v2', mesh, 'center', router_center)
        v2_edge_r, v2_edge_lat, v2_edge_tp = load_data('results_v2', mesh, 'edge', router_edge)
        v3_center_r, v3_center_lat, v3_center_tp = load_data('results_v3', mesh, 'center', router_center)
        v3_edge_r, v3_edge_lat, v3_edge_tp = load_data('results_v3', mesh, 'edge', router_edge)

        # Latency
        ax = axes[idx, 0]
        ax.plot(base_r, base_lat, 'b-o', linewidth=2, markersize=5, label='Baseline')
        if v2_center_r:
            ax.plot(v2_center_r, v2_center_lat, 'r--s', linewidth=2, markersize=5, label='V2 Center', alpha=0.8)
        if v2_edge_r:
            ax.plot(v2_edge_r, v2_edge_lat, 'r-^', linewidth=1.5, markersize=4, label='V2 Edge', alpha=0.6)
        if v3_center_r:
            ax.plot(v3_center_r, v3_center_lat, 'g--D', linewidth=2, markersize=5, label='V3 Center', alpha=0.8)
        if v3_edge_r:
            ax.plot(v3_edge_r, v3_edge_lat, 'g-v', linewidth=1.5, markersize=4, label='V3 Edge', alpha=0.6)
        ax.set_title(f'{mesh} — Latency vs Injection Rate', fontsize=12, fontweight='bold')
        ax.set_xlabel('Injection Rate')
        ax.set_ylabel('Latency (cycles)')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
        ax.set_xscale('log')

        # Throughput
        ax = axes[idx, 1]
        ax.plot(base_r, base_tp, 'b-o', linewidth=2, markersize=5, label='Baseline')
        if v2_center_r:
            ax.plot(v2_center_r, v2_center_tp, 'r--s', linewidth=2, markersize=5, label='V2 Center', alpha=0.8)
        if v2_edge_r:
            ax.plot(v2_edge_r, v2_edge_tp, 'r-^', linewidth=1.5, markersize=4, label='V2 Edge', alpha=0.6)
        if v3_center_r:
            ax.plot(v3_center_r, v3_center_tp, 'g--D', linewidth=2, markersize=5, label='V3 Center', alpha=0.8)
        if v3_edge_r:
            ax.plot(v3_edge_r, v3_edge_tp, 'g-v', linewidth=1.5, markersize=4, label='V3 Edge', alpha=0.6)
        ax.set_title(f'{mesh} — Throughput vs Injection Rate', fontsize=12, fontweight='bold')
        ax.set_xlabel('Injection Rate')
        ax.set_ylabel('Throughput (pkts/tick)')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
        ax.set_xscale('log')

    fig.suptitle('V2 (Type3 Equal-Prob 500/25k) vs V3 (Type1 Bounce-Back 1k/20k) — All Meshes',
                 fontsize=15, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    path = os.path.join(PLOT_DIR, 'all_comparison_summary.png')
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'  📊 Saved: {path}')


if __name__ == '__main__':
    os.makedirs(PLOT_DIR, exist_ok=True)

    print('Generating comparison plots...\n')

    for mesh in ['4x4', '8x8', '16x16']:
        print(f'── {mesh} ──')
        stats = plot_mesh_comparison(mesh)
        total = len(INJECTION_RATES)
        print(f'   V2: center {stats["v2_center_count"]}/{total} survived, edge {stats["v2_edge_count"]}/{total}')
        print(f'   V3: center {stats["v3_center_count"]}/{total} survived, edge {stats["v3_edge_count"]}/{total}')
        print()

    print('── Summary ──')
    plot_combined_summary()

    print(f'\n✅ All comparison plots saved to {PLOT_DIR}/')
