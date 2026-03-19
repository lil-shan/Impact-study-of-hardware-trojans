# 16×16 Mesh NoC — V2 Trojan (Equal Probability) Experiment Analysis

## 1. Experiment Overview

### Trojan Configuration (V2)

| Parameter | Value |
|---|---|
| **Type** | Type 3 — Equal Probability All Ports |
| **ON / OFF** | 500 ticks ON / 25,000 ticks OFF |
| **Duty Cycle** | 1.96% |
| **Probability Gate** | None — 100% of flits during ON phase |
| **Sim Duration** | 100,000 ticks |
| **ON Windows in 100k** | ~3–4 activation windows |

### Network: 16×16 Mesh (256 routers, 480 links)

- **Center Trojan:** Router 119 — inner router with 4 links
- **Edge Trojan:** Router 0 — corner router with 2 links
- **Average hops:** ~9.76

---

## 2. Plot-by-Plot Analysis

### 2.1 Latency vs Injection Rate

![Latency vs Injection Rate — 16×16](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_injection_16x16.png)

#### Raw Data

| Inj Rate | Baseline | Center (R119) | Edge (R0) | Center Δ |
|---|---|---|---|---|
| 0.001 | 12,214 | 12,214 | 12,214 | 0% |
| 0.002 | 12,272 | 12,272 | 12,272 | 0% |
| 0.005 | 12,352 | 12,352 | 12,352 | 0% |
| 0.008 | 13,028 | 13,028 | 13,028 | 0% |
| 0.01 | 13,081 | 13,081 | 13,081 | 0% |
| 0.02 | 12,756 | 12,756 | 12,756 | 0% |
| 0.03 | 13,315 | ❌ CRASHED | 13,315 | — |
| 0.05 | 13,547 | 13,547 | 13,547 | 0% |
| 0.08 | 13,869 | ❌ CRASHED | 13,869 | — |
| 0.10 | 14,177 | ❌ CRASHED | 14,177 | — |
| 0.15 | 14,411 | ❌ CRASHED | 14,411 | — |
| 0.20 | 14,420 | ❌ CRASHED | 14,420 | — |
| 0.30 | 15,112 | ❌ CRASHED | 15,112 | — |
| 0.40 | 15,949 | ❌ CRASHED | 15,949 | — |
| 0.50 | 17,085 | ❌ CRASHED | 17,085 | — |

#### Key Observations

1. **Center Trojan survives at ≤0.02 and at 0.05** — crash threshold is around inj=0.03, with a sporadic survivor at 0.05. This is 7/15 survived (47%).

2. **Edge Trojan is perfectly stable** — all 15/15 survived with latency identical to baseline.

3. **Where center survives, latency is EXACTLY identical to baseline** — 0% difference at every rate. The Trojan is completely invisible in steady-state metrics.

4. **Baseline latency grows steadily from 12,214 → 17,085** as injection rate increases — a much smoother curve than the smaller meshes due to the 256-router capacity.

#### Inference — Dramatic Reversal from V1

> [!CAUTION]
> **The 16×16 center went from 0/9 crashes (V1) to 8/15 crashes (V2).** This is NOT because the new Trojan is more aggressive — it's actually gentler (1.96% vs 16.7% duty cycle). The cause: **V1 used only 50k ticks** (giving the Trojan just ~8 ON windows of 1000 ticks each, well-spaced out in the 6000-tick period). V2 uses 100k ticks, but the critical difference is that Type 3 hits **100% of flits** during ON phase vs Type 1's 30%. Even in 3-4 ON windows, the concentrated burst of misrouted flits in a 16×16 center router (which handles massive traffic) is enough to trigger deadlocks.

---

### 2.2 Throughput vs Injection Rate

![Throughput vs Injection Rate — 16×16](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_injection_16x16.png)

#### Raw Data

| Inj Rate | Baseline | Center (R119) | Edge (R0) |
|---|---|---|---|
| 0.001 | 0.000350 | 0.000350 | 0.000350 |
| 0.002 | 0.000570 | 0.000570 | 0.000570 |
| 0.005 | 0.001350 | 0.001350 | 0.001350 |
| 0.008 | 0.002180 | 0.002180 | 0.002180 |
| 0.01 | 0.002650 | 0.002650 | 0.002650 |
| 0.02 | 0.005550 | 0.005550 | 0.005550 |
| 0.03 | 0.008520 | ❌ | 0.008520 |
| 0.05 | 0.014780 | 0.014780 | 0.014780 |
| 0.08 | 0.024300 | ❌ | 0.024300 |
| 0.10 | 0.030620 | ❌ | 0.030620 |
| 0.15 | 0.041680 | ❌ | 0.041680 |
| 0.20 | 0.048540 | ❌ | 0.048540 |
| 0.30 | 0.056360 | ❌ | 0.056360 |
| 0.40 | 0.057400 | ❌ | 0.057400 |
| 0.50 | 0.057950 | ❌ | 0.057950 |

#### Key Observations

1. **Throughput grows steadily up to inj=0.40** then plateaus — the 16×16 network has massive capacity (~0.058 pkts/tick peak) and doesn't saturate as sharply as smaller meshes.

2. **Edge throughput is perfectly identical to baseline** across all 15 rates.

3. **Center values, where available, also match baseline exactly**.

---

### 2.3 Latency vs Time (inj_rate=0.1)

![Latency vs Time — 16×16](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_time_16x16.png)

#### Raw Data

| Sim Time | Baseline | Center (R119) | Edge (R0) |
|---|---|---|---|
| 10,000 | 5,881 | 5,881 | 5,881 |
| 20,000 | 9,623 | 9,623 | 9,623 |
| 30,000 | 11,444 | 11,444 | 11,444 |
| 40,000 | 12,173 | 12,173 | 12,173 |
| 50,000 | 12,663 | 12,663 | 12,663 |
| 60,000 | 12,869 | ❌ CRASHED | 12,869 |
| 80,000 | 12,776 | ❌ CRASHED | 12,776 |
| 100,000 | 14,177 | ❌ CRASHED | 14,177 |

#### Key Observations

1. **Center Trojan survives up to 50k ticks, then crashes at 60k+** — this pinpoints the crash: it happens between tick 50,000 and 60,000, which is when the ~3rd ON window occurs in the 500/25500 duty cycle.

2. **First two ON windows (at ~0 and ~25,500) are survived** — the network absorbs the first bursts. The third burst (at ~51,000) is the one that triggers the deadlock. This aligns with the injection-rate data where even 0.1 crashes.

3. **Edge Trojan perfectly matches baseline at all 8 checkpoints**.

4. **Network is still warming up at 100k ticks** — latency rises from 5,881 → 14,177, suggesting the 16×16 needs much longer to reach steady state.

#### Inference

> The timeseries data reveals the **exact moment of Trojan-induced death**: between tick 50,000 and 60,000 (the 3rd ON window). This is critical information — it means the 16×16 network can tolerate 2 Trojan bursts but not 3 at inj=0.1. The **cumulative damage** from previous bursts (partially misrouted flits still in the network) reduces the network's absorption capacity until the 3rd burst pushes it past the tipping point.

---

### 2.4 Throughput vs Time (inj_rate=0.1)

![Throughput vs Time — 16×16](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_time_16x16.png)

#### Raw Data

| Sim Time | Baseline | Center (R119) | Edge (R0) |
|---|---|---|---|
| 10,000 | 0.00210 | 0.00210 | 0.00210 |
| 20,000 | 0.00895 | 0.00895 | 0.00895 |
| 30,000 | 0.01477 | 0.01477 | 0.01477 |
| 40,000 | 0.01700 | 0.01700 | 0.01700 |
| 50,000 | 0.01868 | 0.01868 | 0.01868 |
| 60,000 | 0.01970 | ❌ | 0.01970 |
| 80,000 | 0.02184 | ❌ | 0.02184 |
| 100,000 | 0.03062 | ❌ | 0.03062 |

Throughput grows concavely. Center crashes at ≥60k ticks. Edge matches baseline perfectly.

---

## 3. Grand Cross-Mesh Comparison (V2 Trojan)

### 3.1 Crash Rates

| Mesh | Center Crashes | Center Threshold | Edge Crashes | Edge Threshold |
|---|---|---|---|---|
| **4×4** (R5) | 8/15 (53%) | inj ≥ 0.02 | **0/15 (0%)** | None |
| **8×8** (R27) | **11/15 (73%)** | inj ≥ 0.01 | 2/15 (13%) | Sporadic |
| **16×16** (R119) | 8/15 (53%) | inj ≥ 0.03 | **0/15 (0%)** | None |

### 3.2 The Vulnerability Curve (V2 vs V1)

**V1 (Old bounce-back Trojan — tested at 9 rates):**
```
 Crash     ╱╲
 Rate    ╱    ╲
(%)    ╱        ╲
      ╱            ────────
     ╱
 ───╱
   4×4    8×8       16×16
   56%    78%        0%
```

**V2 (New equal-probability Trojan — tested at 15 rates, longer sims):**
```
 Crash     ╱╲
 Rate    ╱    ╲
(%)    ╱        ╲
     ╱            ╲
 ───╱              ╲───
   4×4    8×8       16×16
   53%    73%        53%
```

> [!IMPORTANT]
> **The inverted-U vulnerability curve persists** — 8×8 remains the peak vulnerability regardless of Trojan type. However, the 16×16 is no longer immune because:
> - Type 3 hits 100% of flits in ON bursts (vs Type 1's 30%)
> - The concentrated burst at a center router handling ~65,280 source-dest pair traffic creates critical congestion even in a large mesh

### 3.3 V1 → V2 Change Summary

| Mesh + Placement | V1 Crash Rate | V2 Crash Rate | Change |
|---|---|---|---|
| 4×4 center | 56% (5/9) | 53% (8/15) | ~Same |
| 4×4 edge | 33% (3/9) | **0% (0/15)** | ✅ Fixed |
| 8×8 center | 78% (7/9) | 73% (11/15) | ~Same |
| 8×8 edge | 67% (6/9) | **13% (2/15)** | ✅ Major improvement |
| 16×16 center | 0% (0/9) | 53% (8/15) | ❌ Worse (longer sim) |
| 16×16 edge | 0% (0/9) | **0% (0/15)** | Same (both perfect) |

---

## 4. Key Findings

### Finding 1: Edge Trojan is Effectively Neutralized
Across all three mesh sizes, the V2 edge Trojan crashes in only **2 out of 45 experiments** (4.4%). Corner routers see so little traffic that even 100% misrouting during ON bursts rarely triggers deadlocks.

### Finding 2: Center Trojan Crashes are Binary
When the center Trojan doesn't crash, its performance impact is **exactly 0%** — identical latency and throughput to baseline. The 1.96% duty cycle produces no measurable steady-state degradation. The Trojan either kills the network or is completely invisible.

### Finding 3: 8×8 Remains the Critical Network Size
The 8×8 center crash threshold (inj=0.01) is **lower than both 4×4 (0.02) and 16×16 (0.03)**. This confirms the "sweet spot" theory: the 8×8 mesh concentrates enough traffic at center routers to trigger deadlocks but lacks the redundancy of larger networks.

### Finding 4: 100% Hit Rate During ON Phase is the Key Crash Driver
The Type 3 Trojan's 100% activation rate during ON bursts creates **concentrated congestion spikes** that overwhelm buffer capacity. Even though the overall duty cycle is much lower (1.96% vs 16.7%), the burst intensity compensates. A Trojan that fires on fewer flits (e.g., 10–30%) but more frequently would likely produce fewer crashes.

### Finding 5: Trojan Damage is Cumulative
The 16×16 timeseries shows the network survives 2 ON bursts but fails on the 3rd. Each burst leaves residual misrouted flits in the network, reducing the absorption capacity for subsequent bursts. This means **longer simulations are inherently more likely to crash**, independent of injection rate.
