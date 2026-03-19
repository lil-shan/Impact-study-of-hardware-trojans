#!/usr/bin/env python3
"""
plot_v6.py — V6 plots for Port+1 Misrouting Trojan (Type 5)

Plots (matching reference paper format):
1. Effective Avg Packet Latency (EAPL) vs Injection Rate
2. Effective Avg Deflected Packet Latency (EADPL) vs Injection Rate
3. Throughput vs Injection Rate

For baseline, center trojan, and edge trojan across 4x4, 8x8.
"""

import os, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RATES = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.1]
MESHES = {
    '4x4':  {'center': 'router_5',  'edge': 'router_0', 'num_routers': 16},
    '8x8':  {'center': 'router_27', 'edge': 'router_0', 'num_routers': 64},
}

RESULTS = 'results_v6'
PLOT_DIR = 'plots_v6'


def parse_stats(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return None
    try:
        lat_val = "0"
        recv_val = "0"
        ticks_val = "1"
        defl_recv_val = "0"
        defl_lat_val = "0"

        with open(path) as f:
            for line in f:
                if 'average_packet_latency' in line:
                    lat_val = line.split()[1]
                elif 'packets_received::total' in line:
                    recv_val = line.split()[1]
                elif 'simTicks' in line:
                    ticks_val = line.split()[1]
                elif 'deflected_packets_received' in line:
                    defl_recv_val = line.split()[1]
                elif 'average_deflected_packet_latency' in line:
                    defl_lat_val = line.split()[1]
        
        if lat_val in ('nan', 'inf', 'no_value', 'system.ruby.network.average_packet_latency'): lat_val = "0"
        if defl_lat_val in ('nan', 'inf', 'no_value', 'system.ruby.network.average_deflected_packet_latency'): defl_lat_val = "0"
        
        return {
            'latency': float(lat_val),
            'pkts_recv': int(recv_val),
            'ticks': int(ticks_val),
            'defl_pkts': int(defl_recv_val),
            'defl_avg_lat': float(defl_lat_val),
        }
    except Exception as e:
        print(f"Error parsing {path}: {e}")
        return None


def load_sweep(mesh, placement, router=None):
    rates, lats, pkts, ticks_list, defl_pkts, defl_lats = [], [], [], [], [], []
    for r in RATES:
        if placement == 'baseline':
            base = os.path.join(RESULTS, mesh, 'baseline', f'inj_{r}')
        else:
            base = os.path.join(RESULTS, mesh, placement, router, f'inj_{r}')
        d = parse_stats(os.path.join(base, 'stats.txt'))
        # Only add to plot if the simulation didn't crash
        # We consider it a valid run if we parsed it properly AND received packets > 0
        if d and d['pkts_recv'] > 0:
            rates.append(r)
            lats.append(d['latency'])
            pkts.append(d['pkts_recv'])
            ticks_list.append(d['ticks'])
            defl_pkts.append(d['defl_pkts'])
            defl_lats.append(d['defl_avg_lat'])
    return {
        'rates': rates, 'lats': lats, 'pkts': pkts,
        'ticks': ticks_list, 'defl_pkts': defl_pkts, 'defl_lats': defl_lats,
    }


def main():
    os.makedirs(PLOT_DIR, exist_ok=True)
    print("Generating V6 plots (Type5 Port+1, 500/25000)...\n")
    
    for mesh in ['4x4', '8x8']:
        print(f"Loading data for {mesh}...")

    for mesh in ['4x4', '8x8']:
        cr = MESHES[mesh]['center']
        er = MESHES[mesh]['edge']
        num_routers = MESHES[mesh]['num_routers']

        base = load_sweep(mesh, 'baseline')
        cent = load_sweep(mesh, 'center', cr)
        edge = load_sweep(mesh, 'edge', er)

        survived = len(RATES)
        print(f"── {mesh} ── base={len(base['rates'])}/{survived}  "
              f"center={len(cent['rates'])}/{survived}  edge={len(edge['rates'])}/{survived}")

        # Build baseline pkts lookup for EAPL scaling
        base_pkts_dict = dict(zip(base['rates'], base['pkts']))

        # ── Helper to compute EAPL ──
        def compute_eapl(data):
            eapl = []
            for i, r in enumerate(data['rates']):
                bp = base_pkts_dict.get(r, data['pkts'][i])
                ratio = bp / data['pkts'][i] if data['pkts'][i] > 0 else 1
                eapl.append(data['lats'][i] * ratio)
            return eapl

        base_eapl = compute_eapl(base)  # ratio=1 for baseline
        cent_eapl = compute_eapl(cent)
        edge_eapl = compute_eapl(edge)

        # ── PLOT 1: EAPL vs Injection Rate ──
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(base['rates'], base_eapl, 'b-o', lw=2.5, ms=7,
                label='Baseline', zorder=2)
        if cent['rates']:
            ax.plot(cent['rates'], cent_eapl, 'r-s', lw=2, ms=7,
                    label=f'HT Center ({cr})', zorder=4)
        if edge['rates']:
            ax.plot(edge['rates'], edge_eapl, 'g-^', lw=2, ms=7,
                    label=f'HT Edge ({er})', zorder=5)
        ax.set_xlabel('Packet Injection Rate', fontsize=13)
        ax.set_ylabel('Eff. Avg. Pkt. Lat. (Cycles)', fontsize=13)
        ax.set_title(f'{mesh} — Effective Average Packet Latency\n'
                     f'(V6: Port+1 Misroute, 500 ON / 5000 OFF (30%))',
                     fontsize=13, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.ticklabel_format(axis='y', style='plain')
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'eapl_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # ── PLOT 2: EADPL vs Injection Rate ──
        # For baseline: ADPL ≈ APL (since no deflections, use normal latency)
        # For HT: use the tracked average_deflected_packet_latency
        # Apply EADPL = ADPL × (baseline_defl_pkts / trojan_defl_pkts)
        # Since baseline has no deflections, we use APL as baseline ADPL
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.plot(base['rates'], base['lats'], 'b-o', lw=2.5, ms=7,
                label='Baseline', zorder=2)
        if cent['rates']:
            cent_eadpl = []
            for i, r in enumerate(cent['rates']):
                if cent['defl_pkts'][i] > 0 and cent['defl_lats'][i] > 0:
                    # Scale: EADPL = ADPL × (base_pkts_thru_R / defl_pkts)
                    # Approximate base_pkts_thru_R ≈ base_pkts / num_routers
                    bp = base_pkts_dict.get(r, 1)
                    base_thru_r = max(bp / num_routers, 1)
                    ratio = base_thru_r / cent['defl_pkts'][i] if cent['defl_pkts'][i] > 0 else 1
                    cent_eadpl.append(cent['defl_lats'][i] * ratio)
                else:
                    cent_eadpl.append(cent['lats'][i])
            ax.plot(cent['rates'], cent_eadpl, 'r-s', lw=2, ms=7,
                    label=f'HT Center ({cr})', zorder=4)
        if edge['rates']:
            edge_eadpl = []
            for i, r in enumerate(edge['rates']):
                if edge['defl_pkts'][i] > 0 and edge['defl_lats'][i] > 0:
                    bp = base_pkts_dict.get(r, 1)
                    base_thru_r = max(bp / num_routers, 1)
                    ratio = base_thru_r / edge['defl_pkts'][i] if edge['defl_pkts'][i] > 0 else 1
                    edge_eadpl.append(edge['defl_lats'][i] * ratio)
                else:
                    edge_eadpl.append(edge['lats'][i])
            ax.plot(edge['rates'], edge_eadpl, 'g-^', lw=2, ms=7,
                    label=f'HT Edge ({er})', zorder=5)
        ax.set_xlabel('Packet Injection Rate', fontsize=13)
        ax.set_ylabel('Eff. Avg. Defl. Pkt. Lat. (Cycles)', fontsize=13)
        ax.set_title(f'{mesh} — Effective Average Deflected Packet Latency\n'
                     f'(V6: Port+1 Misroute, 500 ON / 5000 OFF (30%))',
                     fontsize=13, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        ax.set_yscale('log')
        ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.ticklabel_format(axis='y', style='plain')
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'eadpl_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # ── PLOT 3: Throughput vs Injection Rate ──
        # Throughput = packets_received / (num_routers × sim_cycles)
        fig, ax = plt.subplots(figsize=(10, 6))
        if base['rates']:
            base_tp = [base['pkts'][i] / max(1.0, float(num_routers) * float(base['ticks'][i]))
                       for i in range(len(base['rates']))]
            ax.plot(base['rates'], base_tp, 'b-o', lw=2.5, ms=7,
                    label='Baseline', zorder=2)
        if cent['rates']:
            cent_tp = [cent['pkts'][i] / max(1.0, float(num_routers) * float(cent['ticks'][i]))
                       for i in range(len(cent['rates']))]
            ax.plot(cent['rates'], cent_tp, 'r-s', lw=2, ms=7,
                    label=f'HT Center ({cr})', zorder=4)
        if edge['rates']:
            edge_tp = [edge['pkts'][i] / max(1.0, float(num_routers) * float(edge['ticks'][i]))
                       for i in range(len(edge['rates']))]
            ax.plot(edge['rates'], edge_tp, 'g-^', lw=2, ms=7,
                    label=f'HT Edge ({er})', zorder=5)
        ax.set_xlabel('Packet Injection Rate', fontsize=13)
        ax.set_ylabel('Throughput (Packets/Router/Cycle)', fontsize=13)
        ax.set_title(f'{mesh} — Throughput\n'
                     f'(V6: Port+1 Misroute, 500 ON / 5000 OFF (30%))',
                     fontsize=13, fontweight='bold')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        ax.yaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.ticklabel_format(axis='y', style='plain')
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'throughput_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # ── Print deflection summary ──
        print(f"  Deflection stats for {mesh}:")
        for label, data in [('Center', cent), ('Edge', edge)]:
            total_defl = sum(data['defl_pkts'])
            total_pkts = sum(data['pkts'])
            print(f"    {label}: {total_defl} deflected packets out of {total_pkts} total")
        print()

    print(f"✅ All V6 plots saved to {PLOT_DIR}/")


if __name__ == '__main__':
    main()
