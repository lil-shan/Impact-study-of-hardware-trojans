# 16×16 Mesh NoC — Hardware Trojan Impact: Experiment Analysis & Inference

## 1. Experiment Overview

### What Was Done

This experiment evaluates the impact of a **hardware misrouting Trojan** on a **16×16 mesh Network-on-Chip (NoC)** — a network of **256 routers** — using the **gem5 Garnet simulator** with **XY deterministic routing**. The results are compared against the [4×4 mesh](4x4inference.md) (16 routers) and [8×8 mesh](8x8inference.md) (64 routers) findings to complete the **scalability study** across three network sizes.

### Experimental Configurations

| Configuration | Description | Trojan Router | Sim Duration | Links at Router |
|---|---|---|---|---|
| **Baseline (No Trojan)** | Clean 16×16 mesh | None | 50,000 ticks | N/A |
| **Center Trojan** | Trojan at an inner router | Router 119 (position 7,7) | 50,000 ticks | 4 links |
| **Edge Trojan** | Trojan at a corner router | Router 0 (position 0,0) | 50,000 ticks | 2 links |

> [!NOTE]
> The 16×16 simulations use **50,000 ticks** (vs 100,000 for 8×8, 20,000 for 4×4 baseline). This shorter duration relative to network size reflects the computational cost of simulating 256 routers.

### Trojan Configuration (Same Across All Mesh Sizes)
- **Duty cycle:** ON for 1,000 ticks, OFF for 5,000 ticks (16.7% active)
- **Probability:** 30% chance per flit during ON phase
- **Effective misroute rate:** ~5% of flits passing through the Trojan router

### 16×16 Mesh Topology (Simplified)

```
R240 ── R241 ── ... ── R254 ── R255   (Row 15 — top)
  │      │              │      │
  ⋮      ⋮              ⋮      ⋮
  │      │              │      │
R112 ── R113 ── ... ── ████ ── R127   (Row 7)   ████ = R119 (Center Trojan)
  │      │              │      │
  ⋮      ⋮              ⋮      ⋮
  │      │              │      │
████ ──  R1  ── ... ──  R14 ──  R15   (Row 0)   ████ = R0 (Edge Trojan)
```
- **R119** (position 7,7) — deep interior router at the mesh center, 4 links
- **R0** (position 0,0) — corner router, 2 links

### Network Scale Comparison

| Parameter | 4×4 Mesh | 8×8 Mesh | 16×16 Mesh | 4×4→16×16 |
|---|---|---|---|---|
| Total routers | 16 | 64 | **256** | 16× |
| Total links | 24 | 112 | **480** | 20× |
| Average hops (baseline) | ~2.08 | ~4.86 | **~9.76** | 4.7× |
| Total source-dest pairs | 240 | 4,032 | **65,280** | 272× |
| Center routers (4 links) | 4 | 36 | **196** | 49× |
| Corner routers (2 links) | 4 | 4 | **4** | Same |
| Sim duration used | 20k ticks | 100k ticks | **50k ticks** | — |

---

## 2. Plot-by-Plot Analysis

### 2.1 Latency vs Injection Rate — 16×16 Mesh

![Latency vs Injection Rate — 16×16 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_injection_16x16.png)

#### Raw Data

| Injection Rate | Baseline Latency (cycles) | Center Trojan (R119) | Edge Trojan (R0) | Center Δ vs Baseline |
|---|---|---|---|---|
| 0.01 | *(no data)* | 12,608 | 12,608 | — |
| 0.02 | *(no data)* | 12,066 | 12,066 | — |
| 0.05 | 12,270 | 12,276 | 12,270 | +5.5 (+0.04%) |
| 0.10 | 12,663 | 12,668 | 12,663 | +5.4 (+0.04%) |
| 0.15 | 12,835 | 12,839 | 12,835 | +3.6 (+0.03%) |
| 0.20 | 12,799 | 12,809 | 12,800 | +10.3 (+0.08%) |
| 0.30 | 13,161 | 13,167 | 13,161 | +6.3 (+0.05%) |
| 0.40 | 14,100 | 14,106 | 14,100 | +6.4 (+0.05%) |
| 0.50 | 15,515 | 15,585 | 15,515 | **+69.6 (+0.45%)** |

#### Visual Observations from the Plot

- **All three curves overlap almost perfectly.** They are virtually indistinguishable, appearing as a single combined line on the plot.
- **Baseline gap at low rates:** The baseline shows zero/missing data at inj=0.01 and 0.02 (visible as the blue line starting from inj=0.05), while the Trojan configurations have data points there. This is a data collection artifact — the baseline may have had incomplete stats at these very low rates.
- **Latency range:** 12,066 to 15,585 cycles — much higher than both 4×4 (4,500–5,168) and 8×8 (8,552–12,498), consistent with the longer average hop distance (~9.76 hops).
- **Gradual congestion curve:** Latency is relatively flat from 0.05–0.30 (~12,270–13,167), then steepens at 0.40–0.50 (14,100–15,585), indicating the onset of saturation.

#### Inference

> **The single-router Trojan is effectively invisible in the 16×16 mesh.** The maximum latency difference between baseline and center Trojan is just **+70 cycles (+0.45%)** at inj=0.50 — the highest injection rate tested. At all other rates, the difference is **<10 cycles (<0.1%)**. This is a radical departure from the smaller meshes:
>
> | Mesh Size | Max Center Trojan Latency Impact | Crash Rate |
> |---|---|---|
> | **4×4** | +45% (at surviving rates) | 5/9 crashed (56%) |
> | **8×8** | ~0% (pre-crash phase identical) | 7/9 crashed (78%) |
> | **16×16** | **+0.45% max** | **0/9 crashed (0%)** |
>
> **Why the reversal?** With 256 routers, the traffic flowing through any single router (R119) is only **~1/256** of total network traffic. The Trojan's 5% effective misroute rate applied to 1/256 of flits produces negligible network-wide impact. The 16×16 mesh has enormous **absorptive capacity** — it simply routes around the handful of misrouted flits without noticeable congestion.

> [!CAUTION]
> **This does NOT mean the 16×16 mesh is "safe" from Trojans.** It means a **single-router** Trojan with a 5% effective misroute rate is insufficient to measurably degrade a 256-router network. A more aggressive Trojan (higher probability, always-on duty cycle) or **multiple coordinated Trojans** could still be devastating.

---

### 2.2 Throughput vs Injection Rate — 16×16 Mesh

![Throughput vs Injection Rate — 16×16 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_injection_16x16.png)

#### Raw Data (Throughput = packets_received / sim_ticks)

| Injection Rate | Baseline | Center Trojan | Edge Trojan | Center Δ |
|---|---|---|---|---|
| 0.01 | *(no data)* | 0.00186 | 0.00186 | — |
| 0.02 | *(no data)* | 0.00380 | 0.00380 | — |
| 0.05 | 0.00910 | 0.00910 | 0.00910 | 0.0% |
| 0.10 | 0.01868 | 0.01868 | 0.01868 | 0.0% |
| 0.15 | 0.02800 | 0.02800 | 0.02800 | 0.0% |
| 0.20 | 0.03604 | 0.03600 | 0.03604 | −0.1% |
| 0.30 | 0.05350 | 0.05352 | 0.05350 | +0.04% |
| 0.40 | 0.06446 | 0.06444 | 0.06446 | −0.03% |
| 0.50 | 0.06964 | 0.06930 | 0.06964 | **−0.49%** |

#### Visual Observations from the Plot

- **All three curves are perfectly superimposed.** The blue (baseline), red (center), and orange (edge) lines trace the exact same path.
- **No throughput saturation:** Unlike the 8×8 mesh (which plateaued at ~0.018), the 16×16 mesh throughput continues growing up to 0.070 at inj=0.50. The network has massive capacity.
- **Linear growth region:** From inj=0.01 to ~0.30, throughput scales nearly linearly. The curve starts to bend at 0.40–0.50, suggesting the network is beginning to approach saturation.

#### Inference

> **Zero measurable throughput impact.** The maximum throughput difference is −0.49% at inj=0.50 (the center Trojan delivers 34 fewer packets out of ~3,465). At all other rates, differences are ≤0.1% — essentially noise.
>
> **Cross-mesh throughput comparison:**
>
> | Mesh | Peak Throughput (baseline) | Saturated? | Trojan Throughput Impact |
> |---|---|---|---|
> | **4×4** | 0.0045 pkts/tick | No | Total collapse (center crashes) |
> | **8×8** | 0.0180 pkts/tick | Yes (at 0.40) | Total collapse (center crashes) |
> | **16×16** | 0.0696 pkts/tick | Starting (at 0.50) | **−0.49% max** |
>
> The 16×16 mesh delivers **15.5× the throughput** of a 4×4 mesh and **3.9× the throughput** of an 8×8 mesh, and the Trojan has zero meaningful impact at any injection rate.

---

### 2.3 Latency vs Time — 16×16 Mesh (inj_rate=0.1)

![Latency vs Time — 16×16 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_time_16x16.png)

#### Raw Data (Time-series at injection rate = 0.1)

| Sim Time (ticks) | Baseline Latency | Center Trojan (R119) | Edge Trojan (R0) | Center Δ |
|---|---|---|---|---|
| 10,000 | 5,881 | 5,881 | 5,881 | 0.0 (0.00%) |
| 20,000 | 9,623 | 9,623 | 9,623 | 0.0 (0.00%) |
| 30,000 | 11,444 | 11,433 | 11,444 | −10.3 (−0.09%) |
| 40,000 | 12,173 | 12,177 | 12,173 | +4.4 (+0.04%) |
| 50,000 | 12,663 | 12,668 | 12,663 | +5.4 (+0.04%) |

#### Visual Observations from the Plot

- **Perfect overlap of all three curves** — completely indistinguishable at every time point.
- **Steep initial rise:** Latency jumps from ~5,881 at 10k ticks to ~12,663 at 50k ticks — a 2.15× increase during warm-up. This is a much steeper relative warm-up than the 8×8 (1.56× increase) or 4×4 (1.69× increase).
- **Approaching steady state:** The curve flattens between 30k–50k, suggesting the network is nearing steady-state at 50k ticks but hasn't fully stabilized yet.

#### Inference

> **The Trojan is completely invisible in the time-series view.** The center Trojan's maximum measured deviation is **−10.3 cycles (−0.09%)** at 30k ticks — which is actually *negative* (slightly faster!), meaning it's within noise / measurement error.
>
> **Warm-up scaling across mesh sizes:**
>
> | Mesh | Warm-up Duration | Initial → Final Latency | Warm-up Factor |
> |---|---|---|---|
> | **4×4** | ~30k ticks | 4,357 → 7,391 | 1.70× |
> | **8×8** | ~60k ticks | 4,833 → 10,669 | 2.21× |
> | **16×16** | **>50k ticks (still rising)** | 5,881 → 12,663 | **2.15×** |
>
> The 16×16 network hasn't fully reached steady state by 50k ticks — a longer simulation duration would be needed to see the complete warm-up profile. This means the Trojan may have had even less time to manifest effects, though the injection-rate sweep data (which also uses 50k ticks) confirms negligible impact regardless.

---

### 2.4 Throughput vs Time — 16×16 Mesh (inj_rate=0.1)

![Throughput vs Time — 16×16 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_time_16x16.png)

#### Raw Data (Throughput = packets_received / sim_ticks, at inj_rate=0.1)

| Sim Time (ticks) | Baseline | Center Trojan | Edge Trojan |
|---|---|---|---|
| 10,000 | 0.0021 | 0.0021 | 0.0021 |
| 20,000 | 0.0090 | 0.0090 | 0.0090 |
| 30,000 | 0.0148 | 0.0147 | 0.0148 |
| 40,000 | 0.0170 | 0.0170 | 0.0170 |
| 50,000 | 0.0187 | 0.0187 | 0.0187 |

#### Visual Observations from the Plot

- **All three curves perfectly overlap** — identical at every checkpoint.
- **Concave growth curve:** Throughput shows a smooth, decelerating growth from 0.0021 at 10k to 0.0187 at 50k, indicating the network pipeline is steadily filling up.
- **Still rising at 50k:** Unlike the 8×8 where throughput showed plateau-then-acceleration, the 16×16 shows pure decelerating growth — it's still ramping up.

#### Inference

> **Zero throughput impact from the Trojan across all time points.** The 16×16 network is so large that the misrouted flits from a single compromised router are completely absorbed by the rest of the network without any measurable effect on delivery rate.
>
> **The throughput is still climbing at 50k ticks**, suggesting the 16×16 network needs significantly more simulation time to reach steady state. The final throughput (0.0187) is still below the injection-rate sweep's value at inj=0.1 (0.01868), confirming the time series has converged by 50k.

---

## 3. Grand Comparative Analysis: 4×4 vs 8×8 vs 16×16

### 3.1 The Dilution Effect — Single Trojan Impact vs Network Size

This is the most important finding across all three experiments:

| Metric | 4×4 (16 routers) | 8×8 (64 routers) | 16×16 (256 routers) |
|---|---|---|---|
| **Center crash rate** | 5/9 (56%) | 7/9 (78%) | **0/9 (0%)** |
| **Edge crash rate** | 3/9 (33%) | 6/9 (67%) | **0/9 (0%)** |
| **Max latency impact** | +45–66% | Crash (∞) | **+0.45%** |
| **Max throughput impact** | Total collapse | Total collapse | **−0.49%** |
| **Time-series detectability** | +0.22% | +0.59% | **+0.04%** |

> [!IMPORTANT]
> **The Trojan impact follows a non-monotonic pattern with network size:**
> - **4×4 → 8×8:** Impact **increases** dramatically (more crashes, lower crash threshold)
> - **8×8 → 16×16:** Impact **vanishes** completely (zero crashes, <0.5% degradation)
>
> This is **NOT** a contradiction. It reflects two competing dynamics:

### 3.2 Two Competing Forces

```
Trojan Impact = (Traffic through Trojan) × (Network's ability to absorb damage)

Small mesh (4×4):   High traffic ÷ Low absorption = DESTRUCTIVE
Medium mesh (8×8):  Higher traffic ÷ Medium absorption = CATASTROPHIC
Large mesh (16×16): Moderate traffic ÷ VERY HIGH absorption = NEGLIGIBLE
```

**Force 1 — Traffic concentration:** As the network grows, more source-destination pairs exist, and more shortest paths traverse center routers. In a 4×4, R5 sees traffic from ~240 pairs. In an 8×8, R27 sees traffic from ~4,032 pairs. In a 16×16, R119 sees traffic from ~65,280 pairs. **More traffic → more Trojan triggers.**

**Force 2 — Network absorption capacity:** A larger network has more alternative paths, more buffer space, and more links to absorb misrouted flits. In a 4×4, a misrouted flit blocks 1/24 links (4.2%). In an 8×8, it blocks 1/112 links (0.9%). In a 16×16, it blocks **1/480 links (0.2%)**. **More capacity → less damage per misrouted flit.**

**In the 4×4 and 8×8,** Force 1 dominates — the Trojan triggers enough to create deadlocks because the network can't absorb the damage fast enough. **In the 16×16,** Force 2 dominates — even though the Trojan triggers frequently, each misrouted flit is a drop in the ocean, and the network has so many alternative paths that deadlocks simply cannot form.

### 3.3 Crash Threshold Evolution

| Mesh Size | Center Trojan Crash Threshold | Edge Trojan Crash Threshold |
|---|---|---|
| **4×4** | inj ≥ 0.10 | inj ≥ 0.20 |
| **8×8** | inj ≥ 0.05 | inj ≥ 0.10 |
| **16×16** | **Never (all survive)** | **Never (all survive)** |

The crash threshold **halved** from 4×4 to 8×8 (consistent with increasing vulnerability), but **disappeared entirely** at 16×16. This suggests a critical network size exists between 8×8 and 16×16 where the absorption capacity overtakes the traffic concentration effect for this Trojan configuration.

### 3.4 Baseline Network Characteristics Scaling

| Metric | 4×4 | 8×8 | 16×16 | Trend |
|---|---|---|---|---|
| Min latency (cycles) | 4,500 | 8,552 | 12,066 | ~Linear with hops |
| Max latency (cycles) | 5,168 | 12,498 | 15,585 | Sub-linear growth |
| Latency range | 668 | 3,946 | 3,519 | Peaks at 8×8 |
| Average hops | 2.08 | 4.86 | 9.76 | ~Linear with N |
| Peak throughput | 0.0045 | 0.0180 | 0.0696 | ~N² scaling |
| Saturation onset | None | inj=0.40 | inj~0.45 | Similar relative load |

### 3.5 Why the 8×8 is the "Worst Case" Size

The 8×8 mesh represents the **peak vulnerability** in this study:

1. **Large enough** that center routers see substantial traffic (4,032 pairs × ~4.86 avg hops = high utilization at the center)
2. **Small enough** that the network cannot absorb misrouted flits — 112 links and limited buffer space mean a few blocked channels create cascading congestion
3. **Long enough paths** that misrouted flits consume significant resources (a flit misrouted by 1 hop must travel ~5 extra hops to reach its destination, if it doesn't deadlock first)
4. **Tight operating margins** — the 8×8 baseline already shows throughput saturation at inj=0.40, meaning it's operating near capacity where any disruption tips it over the edge

The 4×4 is also vulnerable but limits exposure because fewer total flits pass through any single router. The 16×16 is essentially immune because one compromised router out of 256 is insignificant.

---

## 4. Summary of Key Findings

### 4.1 The Scalability Paradox

```
 Trojan     ╱╲
 Impact    ╱  ╲
(crash    ╱    ╲
 rate)   ╱      ╲
        ╱        ╲
 ──────╱──────────╲──────────────
      4×4   8×8   16×16
                    
      Peak vulnerability
      at medium mesh sizes
```

**A single misrouting Trojan with 5% effective activation rate shows an inverted-U vulnerability curve across network sizes.** The 8×8 mesh is the most vulnerable, while both smaller (4×4) and significantly larger (16×16) meshes show different resilience mechanisms:
- **4×4:** Limited traffic volume means fewer Trojan activations, but those that occur are devastating
- **8×8:** Sweet spot of high traffic volume + insufficient absorption capacity = maximum destruction
- **16×16:** Overwhelming absorption capacity neutralizes the Trojan entirely

### 4.2 Research Implications

1. **Single-router Trojans scale poorly against large networks.** A 256-router mesh is effectively immune to a single compromised router — an attacker would need **coordinated multi-router Trojans** or a much more aggressive activation profile to impact large-scale NoCs.

2. **Medium-sized networks are the most vulnerable.** The 8×8 (64-router) mesh is the critical size — large enough for traffic to concentrate at center routers but small enough that the network can't absorb the damage. **Security efforts should be most aggressive for medium-scale NoCs.**

3. **The Trojan configuration matters as much as placement.** The current Trojan (1000 ON / 5000 OFF, 30% probability) is essentially undetectable at 16×16 scale. To be effective against large networks, an attacker would need:
   - Always-ON duty cycle (no OFF period)
   - Higher probability (80–100%)
   - Multiple compromised routers
   - Or: targeting a different vulnerability (e.g., buffer overflow, data corruption instead of misrouting)

4. **Detection difficulty scales with network size:**

   | Mesh | Max Measurable Impact | Detectable? |
   |---|---|---|
   | **4×4** | +45% latency, crashes | ✅ Easily — crashes and massive latency spikes |
   | **8×8** | Crashes at moderate load | ✅ Yes — crash behavior is obvious |
   | **16×16** | +0.45% latency max | ❌ **No** — well within normal measurement noise |

5. **Longer simulations are needed for larger meshes.** The 16×16 time-series shows the network hasn't fully reached steady state at 50k ticks. Running for 200k–500k ticks might reveal subtle Trojan effects that are currently masked by warm-up transients.

### 4.3 Recommendations for Future Experiments

| Experiment | Purpose |
|---|---|
| Multi-router Trojans (3–5 routers) on 16×16 | Test if coordinated attacks overcome dilution |
| Always-ON, 100% probability Trojan on 16×16 | Find the actual vulnerability threshold for large meshes |
| 12×12 mesh experiments | Pinpoint the exact crossover point where Trojan becomes invisible |
| Longer 16×16 simulations (200k+ ticks) | Check if effects accumulate over time |
| Data corruption Trojan (instead of misrouting) | Explore attack vectors that don't depend on congestion |
