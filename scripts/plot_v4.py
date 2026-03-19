#!/usr/bin/env python3
"""
plot_v4.py — Generate V4 plots (Type 1 Bounce-Back, 1000/15000, 60% prob)
4x4 and 8x8 only. Includes injection sweep + timeseries.
Dual panels: absolute values + percentage difference from baseline.
"""

import os, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RATES = [0.002, 0.005, 0.01, 0.02, 0.05, 0.08, 0.1, 0.2, 0.3, 0.5]
TIMESERIES = [50000, 100000, 150000, 200000, 250000, 300000, 400000, 500000]

MESHES = {
    '4x4':  {'center': 'router_5',  'edge': 'router_0'},
    '8x8':  {'center': 'router_27', 'edge': 'router_0'},
}

RESULTS = 'results_v4'
PLOT_DIR = 'plots_v4'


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


def load_timeseries(mesh, placement, router=None):
    times, lats, tputs = [], [], []
    for cyc in TIMESERIES:
        if placement == 'baseline':
            path = os.path.join(RESULTS, mesh, 'timeseries', 'baseline', f'cyc_{cyc}', 'stats.txt')
        else:
            path = os.path.join(RESULTS, mesh, 'timeseries', placement, router, f'cyc_{cyc}', 'stats.txt')
        d = parse_stats(path)
        if d:
            times.append(cyc)
            lats.append(d['latency'])
            tputs.append(d['recv'] / d['ticks'] if d['ticks'] > 0 else 0)
    return times, lats, tputs


def pct_diff(base_x, base_y, other_x, other_y):
    bd = dict(zip(base_x, base_y))
    dr, dv = [], []
    for x, v in zip(other_x, other_y):
        if x in bd and bd[x] != 0:
            dr.append(x)
            dv.append(((v - bd[x]) / bd[x]) * 100)
    return dr, dv


def plot_dual(ax_top, ax_bot, base_x, base_y, cent_x, cent_y, edge_x, edge_y,
              xlabel, ylabel, title, is_log_x=False):
    ax_top.plot(base_x, base_y, 'b-o', lw=2.5, ms=7, label='Baseline', zorder=5)
    if cent_x:
        ax_top.plot(cent_x, cent_y, 'r--s', lw=2, ms=7, label='Center Trojan', alpha=0.85)
    if edge_x:
        ax_top.plot(edge_x, edge_y, 'g--^', lw=2, ms=7, label='Edge Trojan', alpha=0.85)
    ax_top.set_ylabel(ylabel, fontsize=12)
    ax_top.set_title(title, fontsize=13, fontweight='bold')
    ax_top.legend(fontsize=10)
    ax_top.grid(True, alpha=0.3)
    if is_log_x:
        ax_top.set_xscale('log')

    cd_r, cd_v = pct_diff(base_x, base_y, cent_x, cent_y)
    ed_r, ed_v = pct_diff(base_x, base_y, edge_x, edge_y)
    ax_bot.axhline(y=0, color='blue', lw=1.5, alpha=0.5)
    if cd_r:
        ax_bot.plot(cd_r, cd_v, 'r-s', lw=2, ms=7, label='Center Δ')
    if ed_r:
        ax_bot.plot(ed_r, ed_v, 'g-^', lw=2, ms=7, label='Edge Δ')
    ax_bot.set_xlabel(xlabel, fontsize=12)
    ax_bot.set_ylabel('Change from Baseline (%)', fontsize=11)
    ax_bot.legend(fontsize=9)
    ax_bot.grid(True, alpha=0.3)
    if is_log_x:
        ax_bot.set_xscale('log')


def main():
    os.makedirs(PLOT_DIR, exist_ok=True)
    print("Generating V4 plots (Type1 1k/15k, 60% prob)...\n")

    for mesh in ['4x4', '8x8']:
        cr = MESHES[mesh]['center']
        er = MESHES[mesh]['edge']

        # Injection sweep
        base_r, base_l, base_t = load_sweep(mesh, 'baseline')
        cent_r, cent_l, cent_t = load_sweep(mesh, 'center', cr)
        edge_r, edge_l, edge_t = load_sweep(mesh, 'edge', er)

        survived = len(RATES)
        print(f"── {mesh} injection sweep ── base={len(base_r)}/{survived}  center={len(cent_r)}/{survived}  edge={len(edge_r)}/{survived}")

        # Latency vs injection
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={'height_ratios': [2, 1]})
        plot_dual(ax1, ax2, base_r, base_l, cent_r, cent_l, edge_r, edge_l,
                  'Injection Rate (pkts/cycle/node)', 'Avg Packet Latency (cycles)',
                  f'{mesh} — Latency vs Injection Rate\n(V4: Type1 Bounce-Back, 1k ON / 15k OFF, 60% prob)',
                  is_log_x=True)
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'latency_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # Throughput vs injection
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={'height_ratios': [2, 1]})
        plot_dual(ax1, ax2, base_r, base_t, cent_r, cent_t, edge_r, edge_t,
                  'Injection Rate (pkts/cycle/node)', 'Throughput (pkts/tick)',
                  f'{mesh} — Throughput vs Injection Rate\n(V4: Type1 Bounce-Back, 1k ON / 15k OFF, 60% prob)',
                  is_log_x=True)
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'throughput_vs_injection_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # Timeseries
        base_t_x, base_t_l, base_t_tp = load_timeseries(mesh, 'baseline')
        cent_t_x, cent_t_l, cent_t_tp = load_timeseries(mesh, 'center', cr)
        edge_t_x, edge_t_l, edge_t_tp = load_timeseries(mesh, 'edge', er)

        ts_total = len(TIMESERIES)
        print(f"── {mesh} timeseries ── base={len(base_t_x)}/{ts_total}  center={len(cent_t_x)}/{ts_total}  edge={len(edge_t_x)}/{ts_total}")

        # Latency vs time
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={'height_ratios': [2, 1]})
        plot_dual(ax1, ax2, base_t_x, base_t_l, cent_t_x, cent_t_l, edge_t_x, edge_t_l,
                  'Simulation Time (ticks)', 'Avg Packet Latency (cycles)',
                  f'{mesh} — Latency vs Time (inj=0.1)\n(V4: Type1 Bounce-Back, 1k ON / 15k OFF, 60% prob)')
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'latency_vs_time_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        # Throughput vs time
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={'height_ratios': [2, 1]})
        plot_dual(ax1, ax2, base_t_x, base_t_tp, cent_t_x, cent_t_tp, edge_t_x, edge_t_tp,
                  'Simulation Time (ticks)', 'Throughput (pkts/tick)',
                  f'{mesh} — Throughput vs Time (inj=0.1)\n(V4: Type1 Bounce-Back, 1k ON / 15k OFF, 60% prob)')
        plt.tight_layout()
        p = os.path.join(PLOT_DIR, f'throughput_vs_time_{mesh}.png')
        plt.savefig(p, dpi=150); plt.close()
        print(f"  📊 {p}")

        print()

    print(f"✅ All V4 plots saved to {PLOT_DIR}/")


if __name__ == '__main__':
    main()
