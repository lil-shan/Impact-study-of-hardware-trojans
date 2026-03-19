# Hardware Trojan Analysis in gem5 Garnet NoC

A reproducible research framework for measuring the performance impact of hardware misrouting trojans on Network-on-Chip architectures, built on gem5 v23.1.0.0's Garnet 3.0 simulator.

---

## Table of Contents

1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Trojan Mechanism — Time-Cycle Duty Cycle](#trojan-mechanism--time-cycle-duty-cycle)
4. [Modified Source Files — Detailed Walkthrough](#modified-source-files--detailed-walkthrough)
5. [Configuration via Environment Variables](#configuration-via-environment-variables)
6. [Build Instructions](#build-instructions)
7. [Running Experiments](#running-experiments)
8. [Output Graphs — What They Show](#output-graphs--what-they-show)
9. [Data Extraction & Plotting](#data-extraction--plotting)
10. [Mesh Topologies Reference](#mesh-topologies-reference)
11. [Directory Structure](#directory-structure)
12. [Troubleshooting](#troubleshooting)
13. [Extending This Framework](#extending-this-framework)
14. [Future Work — SPEC CPU Benchmarks](#future-work--spec-cpu-benchmarks)

---

## Overview

### Research Motivation

Hardware trojans in NoC routers can silently degrade system performance by misrouting packets, increasing latency and reducing throughput, without triggering obvious failures. This framework systematically quantifies that impact across multiple mesh sizes and trojan placements.

### What This Framework Does

1. **Injects** a configurable hardware trojan into a specific Garnet router at the C++ level.
2. **Uses time-cycle-based duty cycling** — the trojan turns ON and OFF periodically based on simulation time (ticks), not packet count. This models real-world trojans that activate based on time/clock signals.
3. **Supports two payload types**: direction-aware bounce-back (type 1) and random misrouting (type 2).
4. **Prevents deadlock** via probabilistic activation, time-gated triggering, and port-validity checks.
5. **Tests 3 mesh sizes**: 4×4 (16 nodes), 8×8 (64 nodes), 16×16 (256 nodes).
6. **Compares 3 configurations** per mesh: baseline (no trojan), center trojan, edge trojan.
7. **Generates 4 graph types** per mesh: latency vs injection rate, throughput vs injection rate, latency vs time, throughput vs time.
8. **Calculates trojan impact** as percentage degradation compared to baseline.
9. **Displays plots interactively** via matplotlib AND saves them as publication-quality PNGs.

### Design Decision: Environment Variables vs SimObject Params

The trojan is configured via `GEM5_TROJAN_*` environment variables read in the `RoutingUnit` constructor, rather than modifying gem5's Python SimObject parameter system (`GarnetNetwork.py`, `GarnetRouter`). This avoids:
- Touching the SLICC/SConscript parameter regeneration pipeline.
- Modifying Python bindings and header auto-generation.
- Breaking compatibility with upstream gem5.

The trade-off is that parameters aren't visible via `m5.params` introspection, but for a research prototype this is acceptable.

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                     Experiment Driver Layer                        │
│  ┌──────────────────┐ ┌──────────────┐ ┌───────────────────────┐  │
│  │run_all_           │ │injection_    │ │location_sweep.py      │  │
│  │experiments.py     │ │sweep.py      │ │scalability_study.py   │  │
│  │(unified runner)   │ │              │ │                       │  │
│  └──────┬───────────┘ └──────┬───────┘ └─────────┬─────────────┘  │
│         │                    │                    │                │
│         └────────────────────┴────────────────────┘                │
│                          │                                         │
│                 ┌────────▼────────┐                                │
│                 │run_experiment.py│  ← Sets GEM5_TROJAN_* env vars │
│                 │  • num_dirs fix │    and invokes gem5 binary     │
│                 │  • time-cycle   │                                │
│                 └────────┬────────┘                                │
└──────────────────────────┼─────────────────────────────────────────┘
                           │
                     ┌─────▼──────┐
                     │  gem5.opt  │
                     │  (C++ sim) │
                     └─────┬──────┘
                           │  RoutingUnit constructor reads
                           │  GEM5_TROJAN_* from std::getenv()
                     ┌─────▼──────────────────────────────┐
                     │        Garnet 3.0 NoC Model         │
                     │  ┌──────────┐    ┌──────────────┐   │
                     │  │  Router   │───│RoutingUnit   │   │
                     │  │  (per-hop)│   │.outportCompute│  │
                     │  └──────────┘   │  ↓ time-cycle │   │
                     │                  │  duty cycle   │   │
                     │                  │  trojan here  │   │
                     │                  └──────────────┘   │
                     │  flit.hh: path tracking (m_path)    │
                     │  InputUnit.cc: path logging         │
                     └─────────────────────────────────────┘
                           │
                     ┌─────▼──────┐
                     │  m5out/    │  stats.txt, terminal.log
                     └─────┬──────┘
                           │
           ┌───────────────┴──────────────┐
           │                              │
    ┌──────▼───────┐             ┌────────▼────────────┐
    │extract_stats │             │plot_all_graphs.py   │
    │.py           │────────────▶│(matplotlib, 4 types)│
    └──────────────┘  JSON data  │ + interactive show  │
                                 └─────────────────────┘
```

---

## Trojan Mechanism — Time-Cycle Duty Cycle

The trojan operates on a **time-cycle duty cycle** — it alternates between active (ON) and dormant (OFF) phases based on simulation time (ticks), modeling real-world trojans that activate based on clock signals.

### Duty Cycle Diagram

```
     ON_CYCLES          OFF_CYCLES          ON_CYCLES          OFF_CYCLES
  ┌────────────┐   ┌─────────────────┐   ┌────────────┐   ┌─────────────────┐
  │ TROJAN ON  │   │   TROJAN OFF    │   │ TROJAN ON  │   │   TROJAN OFF    │
  │ (misroutes │   │ (normal routing │   │ (misroutes │   │ (normal routing │
  │  packets)  │   │  preserved)    │   │  packets)  │   │  preserved)    │
  └────────────┘   └─────────────────┘   └────────────┘   └─────────────────┘
  |← 1000 ticks →|←    5000 ticks     →|← 1000 ticks →|←    5000 ticks     →|
  ^               ^                     ^               ^
  tick 0          tick 1000             tick 6000         tick 7000
```

### How It Works (Step by Step)

1. **Phase Check**: On every packet routed through the infected router, the trojan computes:
   ```
   total_period = ON_CYCLES + OFF_CYCLES
   phase = curTick() % total_period
   trojan_active = (phase < ON_CYCLES)
   ```

2. **Probabilistic Gate**: If the trojan is in its ON phase, a random value (0–99) is checked against `TROJAN_PROBABILITY × 100`. With default 30%, roughly 1 in 3 packets during ON windows gets misrouted.

3. **Payload Execution** (if probability passes):
   - **Type 1 (Bounce-Back)**: Sends the packet back the way it came (e.g., if it arrived from "East", it exits via the "East" output port, going back where it came from).
   - **Type 2 (Random Misrouting)**: Picks a random output port that is neither the correct one nor the input port.

4. **Safety Checks**: 
   - Never deflects packets arriving from "Local" (destination packets)
   - Validates output port is in range
   - Falls back to correct routing if trojan produces an invalid port

### Default Parameters

| Parameter | Default | Description |
|---|---|---|
| ON cycles | 1000 ticks | Duration trojan stays active |
| OFF cycles | 5000 ticks | Duration trojan stays dormant |
| Probability | 0.3 (30%) | Chance of misrouting during ON phase |
| Type | 1 | Bounce-back (recommended for research) |

With defaults: the trojan is active for ~16.7% of simulation time (1000 / 6000), and within that window, 30% of packets get misrouted, giving an effective misrouting rate of ~5% of all packets through the infected router.

---

## Modified Source Files — Detailed Walkthrough

### 1. `src/mem/ruby/network/garnet/flit.hh`

**Change**: Added `get_path()` accessor (line 77) and `add_to_path()` (line 76).

```cpp
void add_to_path(int router_id) { m_path.push_back(router_id); }
const std::vector<int>& get_path() const { return m_path; }
```

**Why**: The trojan and analysis tools need to inspect how many hops a flit has taken. `m_path` accumulates router IDs as the flit traverses the network.

---

### 2. `src/mem/ruby/network/garnet/RoutingUnit.hh`

**Change**: Configurable time-cycle trojan parameter set and stat accessors.

```cpp
// === HARDWARE TROJAN CONFIG ===
bool m_trojan_enabled;           // Master enable flag
int m_trojan_router;             // Target router ID (-1 = disabled)
int m_trojan_on_cycles;          // Ticks trojan stays active
int m_trojan_off_cycles;         // Ticks trojan stays dormant
int m_trojan_type;               // 0=off, 1=bounce-back, 2=random
float m_trojan_probability;      // Activation probability [0.0–1.0]
int m_max_bounce_hops;           // Path-length limit (deadlock safety)
int m_trojan_activations;        // Total trojan trigger count
int m_trojan_deflections;        // Total deflected packet count
```

---

### 3. `src/mem/ruby/network/garnet/RoutingUnit.cc`

This is the core file. Two sections were modified:

#### 3a. Constructor — Environment Variable Initialization

Reads trojan config from environment variables set by experiment scripts:
```cpp
const char* env_on_cycles  = std::getenv("GEM5_TROJAN_ON_CYCLES");
const char* env_off_cycles = std::getenv("GEM5_TROJAN_OFF_CYCLES");
```

#### 3b. `outportCompute()` — Time-Cycle Trojan Trigger

The trojan code runs **after** the normal routing algorithm computes `outport` but **before** the function returns. It uses `curTick()` to determine the current phase:

```cpp
// Time-cycle-based duty cycle
Tick total_period = (Tick)m_trojan_on_cycles + (Tick)m_trojan_off_cycles;
Tick phase = curTick() % total_period;
bool trojan_in_on_phase = (phase < (Tick)m_trojan_on_cycles);

if (trojan_in_on_phase) {
    // Probabilistic check + payload execution
}
```

**Payload types**:

| Type | Name | How it works |
|---|---|---|
| 1 | Bounce-Back | Uses direction maps to send packet back the way it came. Looks up inport's direction → finds outport with same direction. |
| 2 | Random | Collects all outports except correct one and inport, picks randomly. |

**Why bounce-back uses direction maps, not `outport = inport`**: In Garnet, inport and outport indices are *not* the same even for the same physical direction. The direction-map approach correctly reverses the packet's travel direction.

---

### 4. XY/YX Routing Assertion Comments

In `outportComputeXY()` and `outportComputeYX()`, directional assertions have been **commented out**. This is necessary because the trojan sends packets in non-standard directions, which would violate these assertions.

---

## Configuration via Environment Variables

| Variable | Type | Default | Description |
|---|---|---|---|
| `GEM5_TROJAN_ENABLED` | `"0"` / `"1"` | `"0"` | Master on/off switch |
| `GEM5_TROJAN_ROUTER` | int | `-1` | Router ID to infect |
| `GEM5_TROJAN_TYPE` | `0` / `1` / `2` | `0` | 0=off, 1=bounce-back, 2=random |
| `GEM5_TROJAN_ON_CYCLES` | int | `1000` | Ticks the trojan stays active per cycle |
| `GEM5_TROJAN_OFF_CYCLES` | int | `5000` | Ticks the trojan stays dormant per cycle |
| `GEM5_TROJAN_PROBABILITY` | float | `0.3` | Probability of misrouting during ON phase |
| `GEM5_TROJAN_MAX_HOPS` | int | `10` | Max bounce hops (reserved for future use) |

---

## Build Instructions

```bash
cd ~/gem5

# Full build (~10 min on 8 cores)
scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)

# Clean rebuild (if headers changed)
rm -rf build/NULL
scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)
```

**Only `RoutingUnit.cc` causes incremental recompile** for trojan logic changes. If you only modify `.cc` files (not `.hh`), the rebuild is fast (~30 seconds).

---

## Running Experiments

### Quick Verification Test

```bash
python3 experiments/quick_test.py
```

Runs 3 fast tests: baseline, trojan bounce-back, trojan random. All should pass with `✅`.

### Quick Manual Test

```bash
# Baseline (no trojan) — 4x4 mesh
GEM5_TROJAN_ENABLED=0 \
./build/NULL/gem5.opt configs/example/garnet_synth_traffic.py \
  --network=garnet --num-cpus=16 --num-dirs=16 \
  --topology=Mesh_XY --mesh-rows=4 \
  --synthetic=uniform_random --injectionrate=0.1 \
  --sim-cycles=20000

# Trojan bounce-back at Router 6 (time-cycle: ON=1000, OFF=5000)
GEM5_TROJAN_ENABLED=1 GEM5_TROJAN_ROUTER=6 GEM5_TROJAN_TYPE=1 \
GEM5_TROJAN_ON_CYCLES=1000 GEM5_TROJAN_OFF_CYCLES=5000 \
GEM5_TROJAN_PROBABILITY=0.3 \
./build/NULL/gem5.opt configs/example/garnet_synth_traffic.py \
  --network=garnet --num-cpus=16 --num-dirs=16 \
  --topology=Mesh_XY --mesh-rows=4 \
  --synthetic=uniform_random --injectionrate=0.1 \
  --sim-cycles=20000
```

**Expected output**: `*** TROJAN BOUNCE ***` messages in stderr for the trojan run.

### Run All Experiments (Recommended)

```bash
# Full run across 4x4, 8x8, 16x16 meshes (takes ~30-60 min)
python3 experiments/run_all_experiments.py --sim-cycles 100000

# Quick validation (short sim cycles)
python3 experiments/run_all_experiments.py --quick

# Specific mesh sizes only (16x16 is slow, skip if needed)
python3 experiments/run_all_experiments.py --mesh-sizes 4 8 --sim-cycles 50000

# Include 16x16 (large, slower)
python3 experiments/run_all_experiments.py --mesh-sizes 4 8 16 --sim-cycles 50000
```

The unified runner (`run_all_experiments.py`) executes:
1. **Injection rate sweep** for each mesh (9 rates × 3 configs = 27 runs per mesh)
2. **Time-series run** at fixed inj=0.1 for latency/throughput vs time

### Individual Experiment Scripts

```bash
# Injection rate sweep
python3 experiments/injection_sweep.py --mesh-sizes 4 8 --sim-cycles 20000

# Location sweep (center vs edge routers)
python3 experiments/location_sweep.py --mesh-size 4 --injection-rate 0.1

# Scalability study (worst-case center across meshes)
python3 experiments/scalability_study.py --sim-cycles 20000
```

### Experiment Matrix

For each mesh size (4×4, 8×8, 16×16), experiments run:

| Configuration | Router | Injection Rates | Purpose |
|---|---|---|---|
| Baseline (no trojan) | — | 0.01 – 0.5 | Reference measurement |
| Center trojan | See mesh table | 0.01 – 0.5 | Worst-case impact |
| Edge trojan | See mesh table | 0.01 – 0.5 | Peripheral impact |
| Baseline (time-series) | — | 0.1 (fixed) | Temporal behavior |
| Center trojan (time-series) | See mesh table | 0.1 (fixed) | Trojan cycling visible |
| Edge trojan (time-series) | See mesh table | 0.1 (fixed) | Peripheral temporal |

---

## Output Graphs — What They Show

The plotting system generates **4 graph types per mesh size** (12 graphs for 3 meshes) plus summary graphs. Each graph shows 3 lines: Baseline (blue), Center Trojan (red), Edge Trojan (orange).

### Graph 1: Latency vs Injection Rate

- **X-axis**: Injection rate (packets per cycle per node), swept from 0.01 to 0.5
- **Y-axis**: Average packet latency (cycles — the average time for a flit to reach its destination)
- **What to look for**: 
  - At low injection rates, latency is flat (~10-20 cycles for baseline)
  - At moderate rates, trojan lines rise above baseline: this is the trojan's impact
  - At high rates, all lines spike as the network saturates
  - **Center trojan should show more degradation than edge**, since center routers handle more traffic

### Graph 2: Throughput vs Injection Rate

- **X-axis**: Injection rate
- **Y-axis**: Throughput (packets delivered per tick)
- **What to look for**:
  - Throughput should increase linearly then flatten at saturation
  - Trojan lines should flatten earlier (lower saturation point)
  - Gap between baseline and trojan throughput = lost capacity

### Graph 3: Latency vs Time

- **X-axis**: Simulation time (ticks)
- **Y-axis**: Average packet latency
- **What to look for**:
  - Baseline should be relatively flat
  - Trojan lines may show periodic structure due to the ON/OFF duty cycle
  - Useful for understanding temporal behavior of the trojan

### Graph 4: Throughput vs Time

- **X-axis**: Simulation time (ticks)
- **Y-axis**: Throughput
- **What to look for**: 
  - Similar periodic effects from trojan duty cycle
  - Throughput drops during trojan ON phases

### Summary Graphs

- **Trojan Impact Summary**: Bar chart showing % latency increase for center and edge trojans across all mesh sizes at inj_rate=0.1
- **Scalability Comparison**: Side-by-side line plots of baseline vs center trojan latency across mesh sizes

---

## Data Extraction & Plotting

### Extracting Metrics

```bash
# Single experiment
python3 scripts/extract_stats.py results/4x4/baseline/inj_0.1/

# All experiments (recursive)
python3 scripts/extract_stats.py results/ --recursive --output results/all_data.json --pretty
```

**Metrics extracted** from `stats.txt`:
- `avg_packet_latency`, `avg_flit_latency`, `avg_packet_network_latency`, `avg_packet_queueing_latency`
- `packets_injected`, `packets_received`, `avg_hops`, `total_hops`
- `flits_injected`, `flits_received`, `avg_link_utilization`
- `sim_ticks`, `sim_seconds`, `throughput` (calculated)

**Metrics extracted** from `terminal.log`:
- `trojan_bounces`, `trojan_random_misroutes`, `total_trojan_activations`

### Generating Plots

```bash
pip install matplotlib numpy  # if not installed

# Generate AND display interactively
python3 scripts/plot_all_graphs.py --results-dir results/ --output-dir plots/

# Save only (no interactive display)
python3 scripts/plot_all_graphs.py --results-dir results/ --output-dir plots/ --no-show
```

**Plots generated per mesh** (4×4, 8×8, 16×16):

| Plot | File | Description |
|---|---|---|
| Latency vs Injection Rate | `latency_vs_injection_<N>x<N>.png` | 3 lines: baseline, center, edge |
| Throughput vs Injection Rate | `throughput_vs_injection_<N>x<N>.png` | 3 lines: baseline, center, edge |
| Latency vs Time | `latency_vs_time_<N>x<N>.png` | Time-series at fixed inj_rate=0.1 |
| Throughput vs Time | `throughput_vs_time_<N>x<N>.png` | Time-series at fixed inj_rate=0.1 |

**Summary plots**:

| Plot | File | Description |
|---|---|---|
| Trojan Impact Summary | `trojan_impact_summary.png` | % degradation bar chart |
| Scalability Comparison | `scalability_comparison.png` | Across mesh sizes |

### Analyzing Results

```bash
python3 scripts/analyze_results.py --results-dir results/ --output results/summary.json
```

Computes:
- Per-mesh worst-case router identification
- Center vs edge degradation comparison
- Saturation point detection
- Overall worst-case scenario ranking

---

## Mesh Topologies Reference

### 4×4 Mesh (16 routers, 16 dirs)

```
 0 ── 1 ── 2 ── 3
 │    │    │    │
 4 ── 5 ── 6 ── 7
 │    │    │    │
 8 ── 9 ──10 ──11
 │    │    │    │
12 ──13 ──14 ──15
```
- **Center**: 5, 6, 9, 10
- **Edge/Corner**: 0, 3, 12, 15
- **CLI**: `--num-cpus=16 --num-dirs=16 --mesh-rows=4`
- **Power-of-2**: ✅ 16 CPUs = 16 dirs (perfect match)

### 16×16 Mesh (256 routers, 256 dirs)

```
  0──  1──  2──  3──  4──  5──  6──  7──  8──  9── 10── 11── 12── 13── 14── 15
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
 16── 17── ... ─────────────────────────────────────────────────── ... ── 31
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
 ...  (rows 2–5 omitted for brevity)
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
 96── 97── ...──112──113──114──115──116──117──118──119──120──121──  ... ──111
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
  ... (rows 7–8 with center routers 119, 120, 135, 136)
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
128──129── ...──132──133──134──135──136──137──138──139──140──141── ... ──143
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
  ... (rows 9–14 omitted)
  │    │    │    │    │    │    │    │    │    │    │    │    │    │    │    │
240──241──242──243──244──245──246──247──248──249──250──251──252──253──254──255
```
- **Center**: 119, 120, 135, 136
- **Edge/Corner**: 0, 15, 240, 255
- **CLI**: `--num-cpus=256 --num-dirs=256 --mesh-rows=16`
- **Power-of-2**: ✅ 256 CPUs = 256 dirs (perfect match)
- **Note**: 16×16 simulations are slower (~10x vs 8×8). Use `--skip-timeseries` or shorter `--sim-cycles` for faster runs.

### Why These Mesh Sizes?

| Mesh | Nodes | Purpose |
|---|---|---|
| 4×4 | 16 | Small network — fast simulation, clear trojan impact |
| 8×8 | 64 | Medium network — scalability baseline |
| 16×16 | 256 | Large network — how trojan impact scales with size |

---

## Directory Structure

```
~/gem5/
├── src/mem/ruby/network/garnet/
│   ├── RoutingUnit.cc          # Trojan payload: time-cycle duty cycle
│   ├── RoutingUnit.hh          # Trojan config: on_cycles, off_cycles
│   ├── flit.hh                 # Path tracking (get_path, add_to_path)
│   ├── flit.cc                 # Flit ID counter
│   ├── InputUnit.cc            # Path logging to /tmp/gem5_paths.txt
│   ├── Router.hh/cc            # Router (unmodified for trojan)
│   └── NetworkInterface.cc     # NI (unmodified for trojan)
├── experiments/
│   ├── run_experiment.py       # Core driver: env vars → gem5 → results
│   ├── run_all_experiments.py  # Unified runner: all meshes × all cases
│   ├── injection_sweep.py      # Sweep injection rates
│   ├── location_sweep.py       # Sweep router positions
│   ├── scalability_study.py    # Cross-mesh-size analysis
│   └── quick_test.py           # Quick build verification
├── scripts/
│   ├── extract_stats.py        # Parse stats.txt → JSON
│   ├── plot_all_graphs.py      # 4 graph types + interactive display
│   ├── plot_results.py         # (legacy) publication-quality plots
│   └── analyze_results.py      # Compute degradation %, worst-case
├── configs/example/
│   └── garnet_synth_traffic.py # gem5 Garnet standalone config
├── results/                    # (generated) experiment outputs
│   └── <N>x<N>/
│       ├── baseline/inj_<rate>/
│       │   ├── stats.txt
│       │   └── terminal.log
│       ├── center/router_<id>/inj_<rate>/
│       ├── edge/router_<id>/inj_<rate>/
│       └── timeseries/
│           ├── baseline/
│           ├── center/router_<id>/
│           └── edge/router_<id>/
├── plots/                      # (generated) PNG + interactive plots
│   ├── latency_vs_injection_4x4.png
│   ├── throughput_vs_injection_4x4.png
│   ├── latency_vs_time_4x4.png
│   ├── throughput_vs_time_4x4.png
│   ├── ... (same for 8x8 and 16x16)
│   ├── trojan_impact_summary.png
│   └── scalability_comparison.png
├── README.md                   # This file
├── README_TESTING.md           # Testing documentation
└── .gitignore
```

---

## Troubleshooting

### Simulation hangs (deadlock)

- **Increase deadlock threshold**: `--garnet-deadlock-threshold=1000000`
- **Reduce trojan aggressiveness**: increase `GEM5_TROJAN_OFF_CYCLES`, lower `GEM5_TROJAN_PROBABILITY`
- **Check VCs**: `--vcs-per-vnet=4` (default) should be sufficient

### No trojan messages in output

- Verify `GEM5_TROJAN_ENABLED=1` is set in the **same shell** as the gem5 command
- Verify `GEM5_TROJAN_ROUTER` matches a valid router ID for your mesh size
- Trojan messages go to **stderr**. If piping output, ensure stderr is captured
- With time-cycle triggering, messages will cluster during ON phases and be absent during OFF phases

### 6×6 and other non-power-of-2 meshes

The MI_example protocol used with Garnet_standalone requires `num_dirs` to be a power-of-2. Non-power-of-2 mesh sizes (5×5, 6×6, etc.) will fail with "could not create system for ruby protocol MI_example". Stick to 4×4, 8×8, 16×16.

### Build errors after modifying headers

```bash
rm -rf build/NULL
scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j$(nproc)
```

### High injection rates cause zero throughput

At saturation (typically > 0.3 for mesh networks), the network becomes congested. Use `--sim-cycles=100000` or higher.

### Plots not showing interactively

- Ensure your system has a display (X11/Wayland). On headless servers, use `--no-show` flag
- Install a matplotlib backend: `pip install PyQt5` or `pip install tk`

---

## Extending This Framework

### Adding a new trojan type

1. Add a new `m_trojan_type` value (e.g., `3`) in `RoutingUnit.cc:outportCompute()` as an `else if` block after type 2.
2. Use the same safety pattern: validate `outport` is in range and differs from original.
3. Log with `std::cerr << "*** TROJAN MYTYPE ***"` for terminal.log parsing.
4. Update `extract_stats.py:parse_terminal_log()` to count your new log prefix.

### Changing the duty cycle

Adjust trojan timing without rebuilding gem5:
```bash
# More aggressive: ON most of the time
GEM5_TROJAN_ON_CYCLES=5000 GEM5_TROJAN_OFF_CYCLES=1000 ...

# Stealthier: ON briefly, OFF for long
GEM5_TROJAN_ON_CYCLES=500 GEM5_TROJAN_OFF_CYCLES=10000 ...
```

### Adding new environment variables

1. Add `const char* env_myvar = std::getenv("GEM5_TROJAN_MYVAR");` in the constructor.
2. Add the corresponding member variable in `RoutingUnit.hh`.
3. Update `run_experiment.py:run_experiment()` to pass the new env var.

### Adding a new experiment sweep

1. Create a new script in `experiments/` that imports `from run_experiment import run_experiment`.
2. Loop over your parameter space, call `run_experiment()` for each configuration.
3. Follow the directory convention: `results/<mesh>/<label>/inj_<rate>/`.

---

## Future Work — SPEC CPU Benchmarks

The current framework uses **synthetic traffic** (uniform random) via Garnet's standalone mode. To test with real workloads:

### What's Needed

1. **Build gem5 with an ISA** (X86 or ARM) and a real coherence protocol:
   ```bash
   scons build/X86/gem5.opt PROTOCOL=MESI_Two_Level -j$(nproc)
   ```

2. **SPEC CPU2017 binaries** compiled for the target ISA.

3. **SE-mode config script** that creates a multi-core system with Garnet mesh interconnect and runs the benchmark binary.

### Why It Matters

Synthetic traffic provides uniform, reproducible load for isolated trojan impact measurement. Real benchmarks (SPEC CPU2017, PARSEC, SPLASH-2) provide:
- Realistic, non-uniform traffic patterns
- Phase behavior (compute-intensive vs memory-intensive phases)
- Correlation between trojan activation timing and application IPC

This will be implemented in a future phase. The infrastructure (trojan C++ code, env vars, experiment scripts) is designed to work with any gem5 simulation mode — only the config script and runner need to change.
