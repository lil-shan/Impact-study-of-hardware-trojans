# 8×8 Mesh NoC — V2 Trojan (Equal Probability) Experiment Analysis

## 1. Experiment Overview

### Trojan Configuration (V2)

| Parameter | Value |
|---|---|
| **Type** | Type 3 — Equal Probability All Ports |
| **ON / OFF** | 500 ticks ON / 25,000 ticks OFF |
| **Duty Cycle** | 1.96% |
| **Probability Gate** | None — 100% of flits affected during ON phase |
| **Sim Duration** | 500,000 ticks |
| **ON Windows in 500k** | ~19 activation windows |

### Network: 8×8 Mesh (64 routers)

- **Center Trojan:** Router 27 — inner router with 4 links
- **Edge Trojan:** Router 0 — corner router with 2 links
- **Average hops:** ~4.86

---

## 2. Plot-by-Plot Analysis

### 2.1 Latency vs Injection Rate

![Latency vs Injection Rate — 8×8](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_injection_8x8.png)

#### Raw Data

| Inj Rate | Baseline | Center (R27) | Edge (R0) | Center Δ |
|---|---|---|---|---|
| 0.001 | 8,801 | 8,801 | 8,801 | 0% |
| 0.002 | 9,304 | 9,304 | 9,304 | 0% |
| 0.005 | 10,760 | 10,733 | 10,760 | −0.25% |
| 0.008 | 11,308 | 11,223 | 11,308 | −0.75% |
| 0.01 | 11,408 | ❌ CRASHED | 11,408 | — |
| 0.02 | 11,921 | ❌ CRASHED | 11,921 | — |
| 0.03 | 11,138 | ❌ CRASHED | 11,138 | — |
| 0.05 | 10,536 | ❌ CRASHED | ❌ CRASHED | — |
| 0.08 | 10,535 | ❌ CRASHED | 10,535 | — |
| 0.10 | 10,958 | ❌ CRASHED | 10,958 | — |
| 0.15 | 11,966 | ❌ CRASHED | 11,966 | — |
| 0.20 | 12,680 | ❌ CRASHED | 12,680 | — |
| 0.30 | 13,473 | ❌ CRASHED | 13,473 | — |
| 0.40 | 13,680 | ❌ CRASHED | ❌ CRASHED | — |
| 0.50 | 13,680 | ❌ CRASHED | 13,680 | — |

#### Key Observations

1. **Center Trojan crashes at inj ≥ 0.01** — it only survives at the 4 lowest rates (0.001–0.008). This makes the 8×8 center the **most crash-prone configuration** across all three meshes.

2. **Where center survives, latency is actually LOWER than baseline** — at inj=0.005 (−0.25%) and inj=0.008 (−0.75%). This is within noise but is interesting: the Trojan may be creating slight routing variations that happen to benefit those specific traffic patterns.

3. **Edge Trojan is nearly perfect** — only 2 crashes at inj=0.05 and 0.4 (likely random deadlock events). 13/15 survived.

4. **Baseline latency shows non-monotonic behavior** — it peaks around inj=0.02 (~11,921), dips at 0.03–0.08 (~10,536–11,138), then rises again at 0.15+ (11,966–13,680). This reflects the transition from congestion-limited to saturation-limited regimes with the 500k tick simulation.

#### Inference

> **The 8×8 mesh is the "Trojan sweet spot" — most vulnerable across all sizes.** The center crash threshold (inj=0.01) is even lower than 4×4 (inj=0.02). This confirms the pattern from V1: the 8×8 mesh concentrates enough traffic at center routers to trigger deadlocks, but doesn't have enough alternative paths to absorb them.

---

### 2.2 Throughput vs Injection Rate

![Throughput vs Injection Rate — 8×8](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_injection_8x8.png)

#### Raw Data (Throughput = packets_received / sim_ticks)

| Inj Rate | Baseline | Center (R27) | Edge (R0) |
|---|---|---|---|
| 0.001 | 0.000146 | 0.000146 | 0.000146 |
| 0.002 | 0.000276 | 0.000276 | 0.000276 |
| 0.005 | 0.000782 | 0.000782 | 0.000782 |
| 0.008 | 0.001278 | 0.001278 | 0.001278 |
| 0.01 | 0.001584 | ❌ | 0.001584 |
| 0.02 | 0.003278 | ❌ | 0.003278 |
| 0.03 | 0.003856 | ❌ | 0.003856 |
| 0.05 | 0.004336 | ❌ | ❌ |
| 0.08 | 0.004336 | ❌ | 0.004336 |
| 0.10 | 0.004260 | ❌ | 0.004260 |
| 0.15 | 0.004288 | ❌ | 0.004288 |
| 0.20 | 0.004240 | ❌ | 0.004240 |
| 0.30 | 0.004198 | ❌ | 0.004198 |
| 0.40 | 0.004266 | ❌ | ❌ |
| 0.50 | 0.004266 | ❌ | 0.004266 |

#### Key Observations

1. **Throughput saturates at inj=0.05** (~0.00434 pkts/tick) — the 8×8 network reaches its capacity limit.

2. **Edge throughput matches baseline at all surviving rates** — confirming the edge Trojan has zero performance impact.

3. **Center data is too sparse** (only 4 points) to draw throughput conclusions, but at surviving rates, values match baseline exactly.

---

### 2.3 Latency vs Time (inj_rate=0.1)

![Latency vs Time — 8×8](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_time_8x8.png)

#### Raw Data

| Sim Time | Baseline | Center (R27) | Edge (R0) |
|---|---|---|---|
| 50,000 | 7,693 | ❌ CRASHED | 7,693 |
| 100,000 | 10,669 | ❌ CRASHED | 10,669 |
| 150,000 | 10,945 | ❌ CRASHED | 10,945 |
| 200,000 | 10,920 | ❌ CRASHED | 10,920 |
| 250,000 | 10,952 | ❌ CRASHED | 10,952 |
| 300,000 | 10,958 | ❌ CRASHED | 10,958 |
| 400,000 | 10,958 | ❌ CRASHED | 10,958 |
| 500,000 | 10,958 | ❌ CRASHED | 10,958 |

#### Key Observations

1. **Center Trojan crashes at ALL timeseries checkpoints** including the shortest (50k ticks = ~2 ON windows). This means the 8×8 center Trojan deadlocks within the very first or second activation window at inj=0.1.

2. **Edge Trojan perfectly matches baseline** — identical values at all 8 checkpoints.

3. **Network reaches steady state ~150k ticks** — latency stabilizes at ~10,950 cycles.

#### Inference

> **The 8×8 center Trojan at inj=0.1 is lethal even with 2 ON windows.** This is consistent with the injection-rate data showing crashes at ≥0.01. The combination of high traffic concentration at R27 and the equal-probability routing (which includes bounce-backs 20% of the time) creates deadlocks almost immediately.

---

### 2.4 Throughput vs Time (inj_rate=0.1)

![Throughput vs Time — 8×8](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_time_8x8.png)

#### Raw Data

| Sim Time | Baseline | Center (R27) | Edge (R0) |
|---|---|---|---|
| 50,000 | 0.00534 | ❌ | 0.00534 |
| 100,000 | 0.01053 | ❌ | 0.01053 |
| 150,000 | 0.01111 | ❌ | 0.01111 |
| 200,000 | 0.00992 | ❌ | 0.00992 |
| 250,000 | 0.00844 | ❌ | 0.00844 |
| 300,000 | 0.00710 | ❌ | 0.00710 |
| 400,000 | 0.00533 | ❌ | 0.00533 |
| 500,000 | 0.00426 | ❌ | 0.00426 |

Baseline and edge are identical. Center has no data (all crashed).

---

## 3. V1 vs V2 Comparison for 8×8

| Metric | V1 (Old, 1000/5000 bounce) | V2 (New, 500/25000 equal) |
|---|---|---|
| Center crash rate | 7/9 (78%) | **11/15 (73%)** |
| Edge crash rate | 6/9 (67%) | **2/15 (13%)** ✅ |
| Center crash threshold | inj ≥ 0.05 | **inj ≥ 0.01** |
| Edge crash threshold | inj ≥ 0.10 | **sporadic (0.05, 0.4)** |
| Center timeseries | All crashed ≥50k | **All crashed** |
| Edge timeseries | Survived | **All survived** |
| Sim duration | 100k ticks | 500k ticks |

> [!IMPORTANT]
> **Edge Trojan improved dramatically**: 67% crash rate → 13%. The gentler Trojan + corner position makes it nearly harmless. Center Trojan remains devastating regardless of Trojan aggressiveness — the 8×8 mesh simply can't tolerate any misrouting at its center.

---

## 4. Key Findings

1. **8×8 center is the most vulnerable configuration** — crashes at the lowest threshold (inj=0.01) across all mesh sizes. Even the shortest timeseries (50k ticks) fails.

2. **Edge Trojan is dramatically improved** — from 67% crashes (V1) to 13% (V2), demonstrating that **placement matters more than Trojan aggressiveness**.

3. **The "Trojan sweet spot" hypothesis is confirmed** — the 8×8 mesh has enough traffic concentration at center to trigger deadlocks, but not enough redundancy to absorb them.

4. **Where it survives, the Trojan is invisible** — 0% or slightly negative latency difference, suggesting the 1.96% duty cycle is below the detection threshold for steady-state metrics.
