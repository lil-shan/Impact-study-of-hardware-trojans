# NoC Hardware Trojan — Experimental Setup

## 1. Simulator & Network

All experiments use the **gem5 Garnet** Network-on-Chip simulator with **XY deterministic routing** on a **2D mesh topology**.

| Parameter | Value |
|---|---|
| Simulator | gem5 (Garnet 3.0) |
| Topology | 2D Mesh |
| Routing | XY Deterministic |
| Traffic Pattern | Uniform Random |
| Binary | `build/NULL/gem5.opt` |
| Config Script | `configs/example/garnet_synth_traffic.py` |

---

## 2. The Three Mesh Sizes

| Mesh | Routers | Links | Avg Hops | Sim Duration | Center Trojan Router | Edge Trojan Router |
|---|---|---|---|---|---|---|
| **4×4** | 16 | 24 | ~2.08 | **500,000 ticks** | R5 (inner, 4 links) | R0 (corner, 2 links) |
| **8×8** | 64 | 112 | ~4.86 | **500,000 ticks** | R27 (inner, 4 links) | R0 (corner, 2 links) |
| **16×16** | 256 | 480 | ~9.76 | **100,000 ticks** | R119 (inner, 4 links) | R0 (corner, 2 links) |

Each mesh is tested with **3 configurations**:
1. **Baseline** — no Trojan, clean network
2. **Center Trojan** — Trojan placed at an inner router (4 directional links)
3. **Edge Trojan** — Trojan placed at corner router R0 (2 directional links)

---

## 3. Injection Rates Tested

**15 rates** with fine granularity at the low end:

```
0.001, 0.002, 0.005, 0.008, 0.01, 0.02, 0.03, 0.05, 0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5
```

Each rate specifies packets injected per cycle per node. At rate=0.1 on a 4×4 mesh, that's 16 nodes × 0.1 = 1.6 packets/cycle network-wide.

---

## 4. Timeseries Checkpoints

Timeseries experiments run at a **fixed injection rate of 0.1** and measure stats at increasing sim durations to observe how performance evolves over time.

| Mesh | Checkpoints |
|---|---|
| **4×4** | 50k, 100k, 150k, 200k, 250k, 300k, 400k, 500k ticks |
| **8×8** | 50k, 100k, 150k, 200k, 250k, 300k, 400k, 500k ticks |
| **16×16** | 10k, 20k, 30k, 40k, 50k, 60k, 80k, 100k ticks |

---

## 5. Trojan Design — How It Works

The Trojan is embedded in the routing unit (`RoutingUnit.cc`) of a **single router**. When a flit arrives and needs to be forwarded, the routing unit:

1. Computes the **correct** output port via XY routing
2. Checks: **Is this the Trojan router?**
3. If yes, checks: **Is the Trojan in its ON phase?** (duty cycle)
4. If yes, **modifies the output port** according to the Trojan type

```
Flit arrives → XY routing → correct_port
                               │
                      Is Trojan router? ──NO──→ use correct_port ✓
                               │ YES
                      In ON phase? ────────NO──→ use correct_port ✓
                               │ YES
                      Apply Trojan payload
                               │
                      use modified_port ✗ (misrouted)
```

The Trojan configuration is set via **environment variables** before launching gem5:
- `GEM5_TROJAN_ENABLED` — master switch (0 or 1)
- `GEM5_TROJAN_ROUTER` — which router ID to infect
- `GEM5_TROJAN_TYPE` — payload type (1, 2, or 3)
- `GEM5_TROJAN_ON_CYCLES` — how long the ON window lasts
- `GEM5_TROJAN_OFF_CYCLES` — how long the OFF window lasts
- `GEM5_TROJAN_PROBABILITY` — probability gate (used by types 1 & 2 only)

---

## 6. Old Trojan vs New Trojan — Side by Side

### Old Trojan (v1) — Bounce-Back with Probability Gate

Used in the original `results/` experiments.

| Parameter | Value |
|---|---|
| **Type** | Type 1 — Bounce-Back |
| **ON / OFF** | 1000 ticks ON / 5000 ticks OFF |
| **Duty Cycle** | 1000 ÷ 6000 = **16.7%** |
| **Probability Gate** | **30%** — only 30% of flits during ON phase are affected |
| **Payload** | Sends flit **back the way it came** (reverses direction) |
| **Effective Misroute Rate** | 16.7% × 30% = **~5%** of flits through Trojan router |

**How it works during ON phase:**
```
Flit enters from WEST, correct port = NORTH
  → Roll random: 30% chance to trigger
  → If triggered: send flit to WEST (back where it came from)
  → Result: flit bounces between two routers → DEADLOCK
```

**Why it crashes:** Bounce-backs create **deterministic routing loops** — the flit goes back and forth forever, permanently blocking buffer space. This cascades into a network-wide deadlock.

---

### New Trojan (v2) — Equal Probability, No Probability Gate

Used in the new `results_v2/` experiments.

| Parameter | Value |
|---|---|
| **Type** | Type 3 — Equal Probability All Ports |
| **ON / OFF** | 500 ticks ON / 25000 ticks OFF |
| **Duty Cycle** | 500 ÷ 25500 = **~1.96%** |
| **Probability Gate** | **None** — ALL flits during ON phase are affected |
| **Payload** | Sends flit to a **random port** (equal probability across all ports) |
| **Effective Misroute Rate** | 1.96% × ~80% wrong port = **~1.6%** of flits (center router) |

**How it works during ON phase:**
```
Center router has 5 output ports: North, South, East, West, Local
Flit enters from WEST, correct port = NORTH
  → Randomly pick from ALL 5 ports with equal probability (20% each)
  → 20% chance: NORTH (correct — no harm)
  → 20% chance: WEST (bounce-back — dangerous)
  → 20% chance: SOUTH (misroute — moderate harm)
  → 20% chance: EAST (misroute — moderate harm)
  → 20% chance: LOCAL (absorbed by local node — moderate harm)
```

**For edge router (R0, 3 ports):**
```
3 output ports: East, North, Local
  → 33% chance correct, 67% chance wrong
  → Effective misroute rate: 1.96% × 67% = ~1.3%
```

---

### Comparison Table

| Aspect | Old Trojan (v1) | New Trojan (v2) |
|---|---|---|
| **Type** | Bounce-back (always wrong direction) | Equal probability (any port) |
| **ON window** | 1000 ticks | **500 ticks** (half) |
| **OFF window** | 5000 ticks | **25000 ticks** (5× longer rest) |
| **Total period** | 6000 ticks | **25500 ticks** |
| **Duty cycle** | 16.7% | **1.96%** (8.5× lower) |
| **Probability gate** | 30% | None (100%) |
| **Hit rate during ON** | 30% of flits | 100% of flits |
| **Misroute direction** | Always bounce-back (worst case) | Random (includes correct port) |
| **Bounce-back chance** | 100% of misroutes | ~20% of misroutes (center) |
| **Effective misroute rate** | ~5% | **~1.6%** (3× lower) |
| **ON windows in 500k ticks** | 83 windows | **19 windows** |
| **ON windows in 100k ticks** | 16 windows | **3-4 windows** |

### Why the New Trojan Should Crash Less

1. **8.5× lower duty cycle** — Trojan is active only 1.96% of the time vs 16.7%
2. **Half the burst duration** — 500-tick bursts create less sustained congestion than 1000-tick bursts
3. **5× longer recovery window** — 25000 ticks of normal operation between bursts lets the network drain congestion
4. **Only ~20% of misroutes are bounce-backs** — the most dangerous deadlock-causing type. The old Trojan was 100% bounce-backs
5. **20% chance the flit goes correct anyway** — even during ON phase, 1 in 5 flits still route correctly

---

## 7. Total Experiments Being Run

| Category | Per Mesh | × 3 Meshes | Total |
|---|---|---|---|
| Baseline (15 inj rates) | 15 | 45 | 45 |
| Center Trojan (15 inj rates) | 15 | 45 | 45 |
| Edge Trojan (15 inj rates) | 15 | 45 | 45 |
| Timeseries Baseline (8 checkpoints) | 8 | 24 | 24 |
| Timeseries Center (8 checkpoints) | 8 | 24 | 24 |
| Timeseries Edge (8 checkpoints) | 8 | 24 | 24 |
| **Total** | | | **207** |

---

## 8. How to Run

```bash
# Step 1: Rebuild gem5 (C++ code changed)
cd ~/gem5
scons build/NULL/gem5.opt -j$(nproc)

# Step 2: Clean old results and run
rm -rf results_v2
./scripts/run_all_experiments.sh
```

Results are saved to `results_v2/` with this structure:
```
results_v2/
├── 4x4/
│   ├── baseline/inj_0.001/ ... inj_0.5/     (15 dirs, each has stats.txt)
│   ├── center/router_5/inj_0.001/ ... inj_0.5/
│   ├── edge/router_0/inj_0.001/ ... inj_0.5/
│   └── timeseries/
│       ├── baseline/cyc_50000/ ... cyc_500000/
│       ├── center/router_5/cyc_50000/ ... cyc_500000/
│       └── edge/router_0/cyc_50000/ ... cyc_500000/
├── 8x8/  (same structure, router_27 for center)
└── 16x16/  (same structure, router_119 for center)
```

## 9. Key Metrics Measured

From each `stats.txt` file:
- **`average_packet_latency`** — average cycles from injection to delivery
- **`packets_received::total`** — total packets successfully delivered
- **`average_hops`** — average router hops per packet
- **`simTicks`** — simulation duration in ticks
- **Throughput** — calculated as `packets_received / simTicks`
- **Crash** — if stats.txt is empty or missing, the simulation deadlocked
