#!/usr/bin/env python3
"""
plot_v5.py — V5 plots for Always-North Trojan (Type 4)

Plots:
1. Effective Avg Packet Latency vs Injection Rate
   effective_latency = avg_latency × (pkts_received_baseline / pkts_received_trojan)
2. Throughput vs Packet Latency
3. Flit misroute summary table

For baseline, center trojan, and edge trojan across 4x4, 8x8, 16x16.
"""

import os, re, subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RATES = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.1]
MESHES = {
    '4x4':  {'center': 'router_5',   'edge': 'router_0'},
    '8x8':  {'center': 'router_27',  'edge': 'router_0'},
    '16x16': {'center': 'router_119', 'edge': 'router_0'},
}

RESULTS = 'results_v5'
PLOT_DIR = 'plots_v5'


def parse_stats(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            content = f.read()
        lat = re.search(r'average_packet_latency\s+(\S+)', content)
        recv = re.search(r'packets_received::total\s+(\S+)', content)
        ticks = re.search(r'simTicks\s+(\S+)', content)
        flits_inj = re.search(r'flits_injected::total\s+(\S+)', content)
        flits_recv = re.search(r'flits_received::total\s+(\S+)', content)
        if not lat or not recv:
            return None
        return {
            'latency': float(lat.group(1)),
            'pkts_recv': int(recv.group(1)),
            'ticks': int(ticks.group(1)) if ticks else 1,
            'flits_inj': int(flits_inj.group(1)) if flits_inj else 0,
            'flits_recv': int(flits_recv.group(1)) if flits_recv else 0,
        }
    except:
        return None


def count_deflections(log_path):
    """Count TROJAN NORTH lines in terminal log."""
    if not os.path.exists(log_path):
        return 0
    try:
        result = subprocess.run(['grep', '-c', 'TROJAN NORTH', log_path],
                                capture_output=True, text=True)
        return int(result.stdout.strip()) if result.returncode == 0 else 0
    except:
        return 0


def load_sweep(mesh, placement, router=None):
    rates, lats, tputs, pkts, flits_i, flits_r, deflections = [], [], [], [], [], [], []
    for r in RATES:
        if placement == 'baseline':
            base = os.path.join(RESULTS, mesh, 'baseline', f'inj_{r}')
        else:
            base = os.path.join(RESULTS, mesh, placement, router, f'inj_{r}')
        d = parse_stats(os.path.join(base, 'stats.txt'))
        if d:
            rates.append(r)
            lats.append(d['latency'])
            tputs.append(d['pkts_recv'] / d['ticks'] if d['ticks'] > 0 else 0)
            pkts.append(d['pkts_recv'])
            flits_i.append(d['flits_inj'])
            flits_r.append(d['flits_recv'])
            deflections.append(count_deflections(os.path.join(base, 'terminal.log')))
    return {
        'rates': rates, 'lats': lats, 'tputs': tputs,
        'pkts': pkts, 'flits_inj': flits_i, 'flits_recv': flits_r,
        'deflections': deflections
    }


def main():
    os.makedirs(PLOT_DIR, exist_ok=True)
    print("Generating V5 plots (Type4 Always-North, 500/25k)...\n")

    all_summary = []  # for flit count table

    for mesh in ['4x4', '8x8', '16x16']:
        cr = MESHES[mesh]['center']
        er = MESHES[mesh]['edge']

        base = load_sweep(mesh, 'baseline')
        cent = load_sweep(mesh, 'center', cr)
        edge = load_sweep(mesh, 'edge', er)

        survived = len(RATES)
        print(f"── {mesh} ── base={len(base['rates'])}/{survived}  "
              f"center={len(cent['rates'])}/{survived}  edge={len(edge['rates'])}/{survived}")

        # Build baseline pkts lookup for effective latency
        base_pkts_dict = dict(zip(base['rates'], base['pkts']))

        # ── PLOT 1: Effective Avg Packet Latency vs Injection Rate ──
        fig, ax = plt.subplots(figsize=(12, 7))

        # Baseline effective latency = just normal latency (ratio=1)
        ax.plot(base['rates'], base['lats'], 'b-o', lw=2.5, ms=8,
                label='Baseline (No Trojan)', zorder=5)

        # Center: effective_lat = lat × (base_pkts / trojan_pkts)
        if cent['rates']:
            eff_lats_c = []
            for i, r in enumerate(cent['rates']):
                bp = base_pkts_dict.get(r, cent['pkts'][i])
                ratio = bp / cent['pkts'][i] if cent['pkts'][i] > 0 else 1
                eff_lats_c.append(cent['lats'][i] * ratio)
            ax.plot(cent['rates'], eff_lats_c, 'r--s', lw=2, ms=8,
                    label=f'Center Trojan ({cr})', alpha=0.85)

        # Edge: effective_lat = lat × (base_pkts / trojan_pkts)
        if edge['rates']:
            eff_lats_e = []
            for i, r in enumerate(edge['rates']):
                bp = base_pkts_dict.get(r, edge['pkts'][i])
                ratio = bp / edge['pkts'][i] if edge['pkts'][i] > 0 else 1
                eff_lats_e.append(edge['lats'][i] * ratio)
            ax.plot(edge['rates'], eff_lats_e, 'g--^', lw=2, ms=8,
                    label=f'Edge Trojan ({er})', alpha=0.85)

        ax.set_xlabel('Injection Rate (packets/cycle/node)', fontsize=13)
        ax.set_ylabel('Effective Avg Packet Latency (cycles)', fontsize=13)
        ax.set_title(f'{mesh} Mesh — Effective Latency vs Injection Rate\n'
                     f'(V5: Always-North, 500 ON / 25000 OFF)\n'
                     f'Effective Latency = Avg Latency × (Baseline Pkts / Trojan Pkts)',
                     fontsize=13, fontweight='bold')
        ax.legend(fontsize=11, loc='best')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'effective_latency_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # ── PLOT 2: Throughput vs Packet Latency (parametric) ──
        fig, ax = plt.subplots(figsize=(12, 7))

        if base['lats']:
            ax.plot(base['lats'], base['tputs'], 'b-o', lw=2.5, ms=8,
                    label='Baseline', zorder=5)
        if cent['lats']:
            ax.plot(cent['lats'], cent['tputs'], 'r--s', lw=2, ms=8,
                    label=f'Center Trojan ({cr})', alpha=0.85)
        if edge['lats']:
            ax.plot(edge['lats'], edge['tputs'], 'g--^', lw=2, ms=8,
                    label=f'Edge Trojan ({er})', alpha=0.85)

        ax.set_xlabel('Average Packet Latency (cycles)', fontsize=13)
        ax.set_ylabel('Throughput (packets/tick)', fontsize=13)
        ax.set_title(f'{mesh} Mesh — Throughput vs Latency\n'
                     f'(V5: Always-North, 500 ON / 25000 OFF)',
                     fontsize=13, fontweight='bold')
        ax.legend(fontsize=11, loc='best')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'throughput_vs_latency_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # ── Collect flit summary ──
        for label, data in [('Center', cent), ('Edge', edge)]:
            for i, r in enumerate(data['rates']):
                bp = base_pkts_dict.get(r, 0)
                all_summary.append({
                    'mesh': mesh, 'placement': label, 'inj': r,
                    'flits_inj': data['flits_inj'][i],
                    'flits_recv': data['flits_recv'][i],
                    'deflections': data['deflections'][i],
                    'base_pkts': bp,
                    'trojan_pkts': data['pkts'][i],
                })

        print()

    # ── Write flit summary to file ──
    summary_path = os.path.join(PLOT_DIR, 'flit_summary.txt')
    with open(summary_path, 'w') as f:
        f.write(f"{'Mesh':<8} {'Place':<8} {'InjRate':<8} {'FlitsInj':>10} {'FlitsRecv':>10} "
                f"{'Deflected':>10} {'BasePkts':>10} {'TrojanPkts':>10} {'Ratio':>8}\n")
        f.write("=" * 90 + "\n")
        for s in all_summary:
            ratio = s['base_pkts'] / s['trojan_pkts'] if s['trojan_pkts'] > 0 else float('inf')
            f.write(f"{s['mesh']:<8} {s['placement']:<8} {s['inj']:<8.2f} "
                    f"{s['flits_inj']:>10} {s['flits_recv']:>10} "
                    f"{s['deflections']:>10} {s['base_pkts']:>10} {s['trojan_pkts']:>10} "
                    f"{ratio:>8.4f}\n")
    print(f"📋 Flit summary: {summary_path}")
    print(f"\n✅ All V5 plots saved to {PLOT_DIR}/")


if __name__ == '__main__':
    main()
