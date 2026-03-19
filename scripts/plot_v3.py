#!/usr/bin/env python3
"""
plot_v3_detailed.py — V3 plots with dual panels:
  Top: Absolute latency/throughput (baseline, center, edge)
  Bottom: Percentage difference from baseline

This makes even tiny Trojan impacts visible.
"""

import os
import re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

RATES = [0.001, 0.002, 0.005, 0.008, 0.01, 0.02, 0.03, 0.05,
         0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]

MESHES = {
    '4x4':  {'center': 'router_5',   'edge': 'router_0'},
    '8x8':  {'center': 'router_27',  'edge': 'router_0'},
    '16x16': {'center': 'router_119', 'edge': 'router_0'},
}

RESULTS = 'results_v3'
PLOT_DIR = 'plots_v3'


def parse_stats(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            content = f.read()
        lat = re.search(r'average_packet_latency\s+(\S+)', content)
        recv = re.search(r'packets_received::total\s+(\S+)', content)
        ticks = re.search(r'simTicks\s+(\S+)', content)
        if not lat or not recv:
            return None
        return {
            'latency': float(lat.group(1)),
            'recv': int(recv.group(1)),
            'ticks': int(ticks.group(1)) if ticks else 1,
        }
    except:
        return None


def load_sweep(mesh, placement, router=None):
    rates, lats, tputs = [], [], []
    for r in RATES:
        if placement == 'baseline':
            path = os.path.join(RESULTS, mesh, 'baseline', f'inj_{r}', 'stats.txt')
        else:
            path = os.path.join(RESULTS, mesh, placement, router, f'inj_{r}', 'stats.txt')
        d = parse_stats(path)
        if d:
            rates.append(r)
            lats.append(d['latency'])
            tputs.append(d['recv'] / d['ticks'] if d['ticks'] > 0 else 0)
    return rates, lats, tputs


def compute_diff(base_r, base_vals, other_r, other_vals):
    """Compute % difference for matching rates."""
    base_dict = dict(zip(base_r, base_vals))
    diff_r, diff_v = [], []
    for r, v in zip(other_r, other_vals):
        if r in base_dict and base_dict[r] != 0:
            pct = ((v - base_dict[r]) / base_dict[r]) * 100
            diff_r.append(r)
            diff_v.append(pct)
    return diff_r, diff_v


def main():
    os.makedirs(PLOT_DIR, exist_ok=True)
    print("Generating V3 detailed plots with difference panels...\n")

    for mesh in ['4x4', '8x8', '16x16']:
        cr = MESHES[mesh]['center']
        er = MESHES[mesh]['edge']

        base_r, base_l, base_t = load_sweep(mesh, 'baseline')
        cent_r, cent_l, cent_t = load_sweep(mesh, 'center', cr)
        edge_r, edge_l, edge_t = load_sweep(mesh, 'edge', er)

        print(f"── {mesh} ── base={len(base_r)} center={len(cent_r)} edge={len(edge_r)}")

        # ── LATENCY: dual panel ──
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10),
                                        gridspec_kw={'height_ratios': [2, 1]})

        # Top: absolute latency
        ax1.plot(base_r, base_l, 'b-o', lw=2.5, ms=7, label='Baseline (No Trojan)', zorder=5)
        ax1.plot(cent_r, cent_l, 'r--s', lw=2, ms=7, label=f'Center Trojan ({cr})', alpha=0.85)
        ax1.plot(edge_r, edge_l, 'g--^', lw=2, ms=7, label=f'Edge Trojan ({er})', alpha=0.85)
        ax1.set_ylabel('Average Packet Latency (cycles)', fontsize=12)
        ax1.set_title(f'{mesh} Mesh — Latency vs Injection Rate\n(V3: Type1 Bounce-Back, 1000 ON / 20000 OFF, 30% prob)',
                      fontsize=14, fontweight='bold')
        ax1.legend(fontsize=10, loc='best')
        ax1.grid(True, alpha=0.3)
        ax1.set_xscale('log')

        # Bottom: % difference from baseline
        cent_diff_r, cent_diff_v = compute_diff(base_r, base_l, cent_r, cent_l)
        edge_diff_r, edge_diff_v = compute_diff(base_r, base_l, edge_r, edge_l)

        ax2.axhline(y=0, color='blue', lw=1.5, alpha=0.5, label='Baseline (0%)')
        ax2.plot(cent_diff_r, cent_diff_v, 'r-s', lw=2, ms=7, label=f'Center Trojan Δ')
        ax2.plot(edge_diff_r, edge_diff_v, 'g-^', lw=2, ms=7, label=f'Edge Trojan Δ')
        ax2.set_xlabel('Injection Rate (packets/cycle/node)', fontsize=12)
        ax2.set_ylabel('Latency Change from Baseline (%)', fontsize=12)
        ax2.set_title('Percentage Difference from Baseline', fontsize=11)
        ax2.legend(fontsize=9, loc='best')
        ax2.grid(True, alpha=0.3)
        ax2.set_xscale('log')

        plt.tight_layout()
        path = os.path.join(PLOT_DIR, f'latency_vs_injection_{mesh}.png')
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"  📊 Saved: {path}")

        # print max diff
        if cent_diff_v:
            max_c = max(cent_diff_v, key=abs)
            print(f"     Center max Δ: {max_c:+.3f}%")
        if edge_diff_v:
            max_e = max(edge_diff_v, key=abs)
            print(f"     Edge max Δ: {max_e:+.3f}%")

        # ── THROUGHPUT: dual panel ──
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10),
                                        gridspec_kw={'height_ratios': [2, 1]})

        ax1.plot(base_r, base_t, 'b-o', lw=2.5, ms=7, label='Baseline (No Trojan)', zorder=5)
        ax1.plot(cent_r, cent_t, 'r--s', lw=2, ms=7, label=f'Center Trojan ({cr})', alpha=0.85)
        ax1.plot(edge_r, edge_t, 'g--^', lw=2, ms=7, label=f'Edge Trojan ({er})', alpha=0.85)
        ax1.set_ylabel('Throughput (packets/tick)', fontsize=12)
        ax1.set_title(f'{mesh} Mesh — Throughput vs Injection Rate\n(V3: Type1 Bounce-Back, 1000 ON / 20000 OFF, 30% prob)',
                      fontsize=14, fontweight='bold')
        ax1.legend(fontsize=10, loc='best')
        ax1.grid(True, alpha=0.3)
        ax1.set_xscale('log')

        cent_diff_r, cent_diff_v = compute_diff(base_r, base_t, cent_r, cent_t)
        edge_diff_r, edge_diff_v = compute_diff(base_r, base_t, edge_r, edge_t)

        ax2.axhline(y=0, color='blue', lw=1.5, alpha=0.5, label='Baseline (0%)')
        ax2.plot(cent_diff_r, cent_diff_v, 'r-s', lw=2, ms=7, label=f'Center Trojan Δ')
        ax2.plot(edge_diff_r, edge_diff_v, 'g-^', lw=2, ms=7, label=f'Edge Trojan Δ')
        ax2.set_xlabel('Injection Rate (packets/cycle/node)', fontsize=12)
        ax2.set_ylabel('Throughput Change from Baseline (%)', fontsize=12)
        ax2.set_title('Percentage Difference from Baseline', fontsize=11)
        ax2.legend(fontsize=9, loc='best')
        ax2.grid(True, alpha=0.3)
        ax2.set_xscale('log')

        plt.tight_layout()
        path = os.path.join(PLOT_DIR, f'throughput_vs_injection_{mesh}.png')
        plt.savefig(path, dpi=150)
        plt.close()
        print(f"  📊 Saved: {path}")
        print()

    print(f"✅ All V3 detailed plots saved to {PLOT_DIR}/")


if __name__ == '__main__':
    main()
