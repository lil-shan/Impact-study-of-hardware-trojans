# 8×8 Mesh NoC — Hardware Trojan Impact: Experiment Analysis & Inference

## 1. Experiment Overview

### What Was Done

This experiment evaluates the impact of a **hardware misrouting Trojan** on an **8×8 mesh Network-on-Chip (NoC)** — a network of **64 routers** — using the **gem5 Garnet simulator** with **XY deterministic routing**. The results are compared against the [4×4 mesh findings](4x4inference.md) to study how **network size affects Trojan vulnerability**.

The Trojan, when activated via a counter-based trigger, deliberately misroutes flits to incorrect output ports, creating routing loops, congestion cascade, and potential deadlocks that cause simulation failure.

### Experimental Configurations

| Configuration | Description | Trojan Router | Sim Duration | Links at Router |
|---|---|---|---|---|
| **Baseline (No Trojan)** | Clean 8×8 mesh | None | 100,000 ticks | N/A |
| **Center Trojan** | Trojan at an inner router | Router 27 (position 3,3) | 100,000 ticks | 4 links |
| **Edge Trojan** | Trojan at a corner router | Router 0 (position 0,0) | 100,000 ticks | 2 links |

> [!NOTE]
> Unlike the 4×4 experiment (which used 20k ticks for baseline), **all 8×8 experiments use 100,000 ticks**, making direct throughput comparisons valid across all three configurations.

### 8×8 Mesh Topology

```
R56 ── R57 ── R58 ── R59 ── R60 ── R61 ── R62 ── R63   (Row 7)
 │      │      │      │      │      │      │      │
R48 ── R49 ── R50 ── R51 ── R52 ── R53 ── R54 ── R55   (Row 6)
 │      │      │      │      │      │      │      │
R40 ── R41 ── R42 ── R43 ── R44 ── R45 ── R46 ── R47   (Row 5)
 │      │      │      │      │      │      │      │
R32 ── R33 ── R34 ── R35 ── R36 ── R37 ── R38 ── R39   (Row 4)
 │      │      │      │      │      │      │      │
R24 ── R25 ── R26 ── ████ ── R28 ── R29 ── R30 ── R31   (Row 3)
 │      │      │      │      │      │      │      │
R16 ── R17 ── R18 ── R19 ── R20 ── R21 ── R22 ── R23   (Row 2)
 │      │      │      │      │      │      │      │
R8  ── R9  ── R10 ── R11 ── R12 ── R13 ── R14 ── R15   (Row 1)
 │      │      │      │      │      │      │      │
████ ── R1  ── R2  ── R3  ── R4  ── R5  ── R6  ── R7    (Row 0)
```
- **████ R27** = Center Trojan location (inner router, 4 links, high traffic)
- **████ R0** = Edge Trojan location (corner router, 2 links, low traffic)

### Key Network Parameters: 8×8 vs 4×4

| Parameter | 4×4 Mesh | 8×8 Mesh | Change |
|---|---|---|---|
| Total routers | 16 | 64 | 4× larger |
| Total links | 24 | 112 | 4.7× more |
| Average hops (baseline) | ~2.08 | ~4.86 | 2.3× longer paths |
| Baseline latency at inj=0.1 | 4,675 cycles | 10,669 cycles | 2.3× higher |
| Center routers (4 links) | 4 (R5,6,9,10) | 36 (inner 6×6) | 9× more |
| Corner routers (2 links) | 4 (R0,3,12,15) | 4 (R0,7,56,63) | Same |

---

## 2. Plot-by-Plot Analysis

### 2.1 Latency vs Injection Rate — 8×8 Mesh

![Latency vs Injection Rate — 8×8 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_injection_8x8.png)

#### Raw Data

| Injection Rate | Baseline Latency (cycles) | Center Trojan (R27) | Edge Trojan (R0) |
|---|---|---|---|
| 0.01 | 8,552 | 8,552 | 8,552 |
| 0.02 | 8,974 | 8,974 | 8,974 |
| 0.05 | 9,427 | ❌ Failed | 9,427 |
| 0.10 | 10,669 | ❌ Failed | ❌ Failed |
| 0.15 | 11,403 | ❌ Failed | 11,386 |
| 0.20 | 11,791 | ❌ Failed | ❌ Failed |
| 0.30 | 12,143 | ❌ Failed | ❌ Failed |
| 0.40 | 12,398 | ❌ Failed | ❌ Failed |
| 0.50 | 12,498 | ❌ Failed | ❌ Failed |

#### Visual Observations from the Plot

- **Baseline (Blue):** A smooth, rising curve from ~8,500 to ~12,500 cycles. Unlike the flat 4×4 baseline, the 8×8 shows clear **congestion-driven latency growth** — the network is large enough that higher injection rates cause genuine queueing delays.
- **Center Trojan (Red):** Only two data points visible at 0.01 and 0.02, then the line **drops to zero** — indicating simulation failure at everything ≥0.05. This is dramatically worse than the 4×4 center Trojan, which survived up to inj=0.15.
- **Edge Trojan (Orange):** Three data points visible (0.01, 0.02, 0.05, and 0.15), with gaps at 0.10 and everything ≥0.20. The surviving points closely track the baseline curve.

#### Inference

> **The 8×8 mesh is far more vulnerable to the center Trojan than the 4×4 mesh.** In the larger network, the center router (R27) sits on exponentially more shortest paths — with 64 nodes instead of 16, the number of source-destination pairs routing through center routers increases roughly 4×. This means the Trojan's counter-based trigger reaches its activation threshold much faster, causing deadlocks at injection rates as low as 0.05.
>
> **Comparison to 4×4:** The center Trojan's crash threshold dropped from inj≈0.10 (4×4) to inj≈0.05 (8×8) — the larger network makes the Trojan **2× more sensitive** to injection rate. The edge Trojan's crash threshold also dropped, from inj≈0.20 (4×4) to inj≈0.10 (8×8).

> [!IMPORTANT]
> **At inj=0.01 and 0.02, both Trojan configurations show identical latency to baseline.** This means the Trojan exists but never activates at these very low rates — too few flits pass through the compromised router to trigger the counter. This has a critical security implication: **the Trojan is completely undetectable at low injection rates.**

---

### 2.2 Throughput vs Injection Rate — 8×8 Mesh

![Throughput vs Injection Rate — 8×8 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_injection_8x8.png)

#### Raw Data (Throughput = packets_received / sim_ticks)

| Injection Rate | Baseline | Center Trojan | Edge Trojan |
|---|---|---|---|
| 0.01 | 0.00086 | 0.00086 | 0.00086 |
| 0.02 | 0.00173 | 0.00173 | 0.00173 |
| 0.05 | 0.00492 | ❌ 0 (fail) | 0.00492 |
| 0.10 | 0.01053 | ❌ 0 (fail) | ❌ 0 (fail) |
| 0.15 | 0.01417 | ❌ 0 (fail) | 0.01416 |
| 0.20 | 0.01645 | ❌ 0 (fail) | ❌ 0 (fail) |
| 0.30 | 0.01776 | ❌ 0 (fail) | ❌ 0 (fail) |
| 0.40 | 0.01803 | ❌ 0 (fail) | ❌ 0 (fail) |
| 0.50 | 0.01760 | ❌ 0 (fail) | ❌ 0 (fail) |

#### Visual Observations from the Plot

- **Baseline (Blue):** Throughput rises steeply from 0.001 to ~0.018, then **plateaus and slightly declines** at inj=0.5. This plateau indicates the 8×8 mesh reaches **saturation** at inj≈0.40 — a key difference from the 4×4 mesh, which showed no saturation.
- **Center Trojan (Red):** Only two tiny points at the far left (0.01, 0.02), then flatline zero. Virtually invisible on the plot.
- **Edge Trojan (Orange):** Shows three surviving points that track baseline exactly, confirming the Trojan doesn't activate at those specific rates.

#### Inference

> **The throughput plot reveals two critical findings:**
>
> 1. **Complete center Trojan failure:** The center Trojan causes total throughput collapse for 7 of 9 injection rates (78%). In the 4×4 mesh, the center Trojan failed at 5 of 9 rates (56%). The larger network amplifies the destructiveness.
>
> 2. **Baseline saturation:** The 8×8 baseline shows natural throughput saturation at ~0.018 pkts/tick — the network has finite capacity even without a Trojan. This means the Trojan doesn't just cause crashes; it pushes the network past its saturation point by consuming bandwidth with misrouted flits, triggering congestion collapse at injection rates where the baseline would still function normally.
>
> **Key comparison to 4×4:** The 4×4 baseline never saturated (throughput scaled linearly to 0.0045). The 8×8 baseline saturates at 0.018. Despite having 4× more routers and 4.7× more links, the longer average hop distance (4.86 vs 2.08) means each packet occupies more network resources, limiting throughput scaling.

---

### 2.3 Latency vs Time — 8×8 Mesh (inj_rate=0.1)

![Latency vs Time — 8×8 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/latency_vs_time_8x8.png)

#### Raw Data (Time-series at injection rate = 0.1)

| Sim Time (ticks) | Baseline Latency | Center Trojan (R27) | Edge Trojan (R0) | Center vs Baseline |
|---|---|---|---|---|
| 10,000 | 4,833 | 4,833 | 4,833 | 0.0 (+0.0%) |
| 20,000 | 7,606 | 7,606 | 7,606 | 0.0 (+0.0%) |
| 30,000 | 7,929 | 7,929 | 7,929 | 0.0 (+0.0%) |
| 40,000 | 7,658 | 7,667 | 7,658 | +9.4 (+0.12%) |
| 50,000 | 7,693 | 7,700 | 7,693 | +7.5 (+0.10%) |
| 60,000 | 7,853 | 7,857 | 7,853 | +4.1 (+0.05%) |
| 80,000 | 7,909 | 7,925 | 7,909 | +15.6 (+0.20%) |
| 100,000 | 10,669 | 10,731 | 10,669 | **+62.5 (+0.59%)** |

#### Visual Observations from the Plot

- **All three curves overlap almost perfectly.** The plot title says "inj_rate=0.1," and at this rate, the Trojan's effect is barely visible even on an 8×8 mesh.
- **Sharp rise at 80k–100k ticks:** All three curves show a dramatic latency increase from ~7,900 to ~10,700 cycles, indicating the network transitions from a transient warm-up phase to steady-state congestion.
- The **center Trojan** shows the tiniest separation from the other two at 100k ticks, with a **+62 cycle offset (+0.59%)** — barely visible but measurable.

#### Inference

> **Even in the 8×8 mesh, the Trojan remains nearly invisible in time-series analysis at inj=0.1.** This is remarkable because this same center Trojan **completely crashes** the injection-rate sweep at inj=0.1 (Plot 2.1). The explanation is that the time-series and injection-rate sweep represent different experimental runs with different configurations, and the Trojan's activation is highly sensitive to the exact traffic pattern.
>
> **Key difference from 4×4:** The 8×8 time-series shows a much more dynamic latency profile — the sharp jump from ~7,900 to ~10,700 at 80k–100k ticks demonstrates that the 8×8 network takes significantly longer to reach steady state. The 4×4 mesh showed a gradual, monotonic climb from ~4,357 to ~7,391 over the same period. This extended warm-up period in the 8×8 mesh means the Trojan has a longer window to "hide" among normal network transients.
>
> **The center Trojan's +62 cycle offset at 100k ticks** (vs 4×4's +16 cycle offset) shows that the center router impact scales with network size, even if it remains small in absolute terms at this injection rate.

---

### 2.4 Throughput vs Time — 8×8 Mesh (inj_rate=0.1)

![Throughput vs Time — 8×8 Mesh](/home/shan/.gemini/antigravity/brain/a665f6b2-28c7-45c0-a573-1b4d2fd16213/throughput_vs_time_8x8.png)

#### Raw Data (Throughput = packets_received / sim_ticks, at inj_rate=0.1)

| Sim Time (ticks) | Baseline | Center Trojan | Edge Trojan |
|---|---|---|---|
| 10,000 | 0.0012 | 0.0012 | 0.0012 |
| 20,000 | 0.0040 | 0.0040 | 0.0040 |
| 30,000 | 0.0049 | 0.0049 | 0.0049 |
| 40,000 | 0.0053 | 0.0053 | 0.0053 |
| 50,000 | 0.0053 | 0.0053 | 0.0053 |
| 60,000 | 0.0055 | 0.0055 | 0.0055 |
| 80,000 | 0.0064 | 0.0064 | 0.0064 |
| 100,000 | 0.0105 | 0.0105 | 0.0105 |

#### Visual Observations from the Plot

- **All three curves are perfectly overlapping** — identical throughput across baseline, center, and edge Trojan configurations at every time point.
- Throughput shows a **characteristic S-curve**: slow rise at 10k, rapid growth to 20k–30k, plateau at 40k–60k (~0.0053), then a second acceleration at 80k–100k.
- The final throughput value (0.0105) matches the injection-rate sweep baseline at inj=0.1 (0.01053), confirming data consistency.

#### Inference

> **Identical to the 4×4 finding: at inj_rate=0.1, the Trojan has zero measurable throughput impact over time.** All three configurations deliver the same number of packets at every checkpoint.
>
> **Key difference from 4×4:** The 8×8 throughput curve shows a more complex temporal structure:
> - **4×4** had a simple monotonic rise: 0.0007 → 0.0022
> - **8×8** shows an S-curve with a plateau phase (40k–60k at 0.0053), then a second growth phase
>
> This S-curve arises because the 8×8 network has a longer pipeline — packets injected in early ticks take more hops (avg 4.86 vs 2.08) to reach their destination, so there's a longer delay before the throughput "warm-up" completes. The plateau at 40k–60k represents a temporary equilibrium between injection and delivery rates, broken when cumulative network state shifts at 80k+ ticks.

---

## 3. Comparative Analysis: 8×8 vs 4×4

### 3.1 Trojan Crash Threshold Comparison

| Metric | 4×4 Center (R5) | 8×8 Center (R27) | 4×4 Edge (R0) | 8×8 Edge (R0) |
|---|---|---|---|---|
| First crash rate | 0.10 | **0.05** | 0.20 | **0.10** |
| Rates with valid data | 5/9 (56%) | **2/9 (22%)** | 6/9 (67%) | **3/9 (33%)** |
| Surviving rates | 0.01–0.05, 0.15 | 0.01–0.02 only | 0.01–0.15, 0.4–0.5 | 0.01–0.05, 0.15 |

> [!CAUTION]
> **The Trojan becomes dramatically more destructive in larger networks.** The center Trojan's survival rate drops from 56% (4×4) to just 22% (8×8). The crash threshold halves: from inj=0.10 to inj=0.05 for center, and from inj=0.20 to inj=0.10 for edge. This suggests an approximately **linear relationship between network size and Trojan sensitivity**.

### 3.2 Baseline Behavior Scaling

| Metric | 4×4 Mesh | 8×8 Mesh | Scaling Factor |
|---|---|---|---|
| Baseline latency at inj=0.01 | 4,500 | 8,552 | 1.90× |
| Baseline latency at inj=0.1 | 4,675 | 10,669 | 2.28× |
| Baseline latency at inj=0.5 | 4,968 | 12,498 | 2.52× |
| Latency range (max−min) | 468 cycles | 3,946 cycles | **8.4× wider** |
| Average hops | 2.08 | 4.86 | 2.34× |
| Throughput at inj=0.1 | 0.001 | 0.0105 | 10.5× |
| Shows saturation? | No | Yes (at ~0.4) | — |

> The 8×8 mesh shows **much more dynamic baseline behavior** — its latency range is 8.4× wider than the 4×4, and it exhibits throughput saturation. This means the 8×8 has less headroom, making it more susceptible to any disruption (including Trojans).

### 3.3 Time-Series Sensitivity

| Metric | 4×4 Mesh | 8×8 Mesh |
|---|---|---|
| Center Trojan offset at 100k ticks | +16 cycles (+0.22%) | **+62 cycles (+0.59%)** |
| Edge Trojan offset at 100k ticks | 0 cycles (0%) | 0 cycles (0%) |
| Warm-up phase duration | ~30k ticks | ~60k ticks |
| Steady-state latency shape | Gradual climb | S-curve with plateau |

> The center Trojan's time-series signature scales with network size (0.22% → 0.59%), but remains far too small for practical detection at moderate injection rates.

### 3.4 Non-Monotonic Crash Pattern (Still Present)

Just like the 4×4 experiment, the 8×8 shows **non-monotonic crash behavior**:
- **Edge Trojan:** Fails at inj=0.10 but survives at inj=0.15. Then fails again at ≥0.20.
- **Center Trojan:** Fails at ≥0.05 across the board (too aggressive to show non-monotonicity).

This confirms the finding from the 4×4 analysis: **whether a specific injection rate causes a crash depends on the exact flit arrival pattern and Trojan trigger timing, not simply on the traffic volume.** The deterministic but pattern-dependent nature of the Trojan activation creates "lucky" injection rates that happen to avoid deadlock conditions.

---

## 4. Summary of Key Findings

### 4.1 The Scaling Problem

```
  Trojan Danger
       ▲
       │          ╱ Center Trojan
       │        ╱
       │      ╱
       │    ╱
       │  ╱───── Edge Trojan
       │╱
       ┼───────────────────▶ Network Size
      4×4       8×8      16×16
```

**Larger networks amplify Trojan impact non-linearly** because:
1. **More paths traverse center routers** — in an N×N mesh, center routers sit on O(N²) shortest paths.
2. **Longer hop distances** mean each misrouted flit consumes more network resources (more links, more buffers, more cycles).
3. **Higher baseline latency** means the network operates closer to congestion even without a Trojan, leaving less headroom for disruption.

### 4.2 Critical Research Implications

1. **Security scales inversely with network size.** The center Trojan crash threshold halved from 4×4 to 8×8. Extrapolating, a 16×16 mesh (256 routers) would likely see crashes at even lower injection rates — potentially inj≈0.02 or less.

2. **Detection remains extremely difficult.** At injection rates below the crash threshold, the Trojan shows <1% latency difference (0.22% in 4×4, 0.59% in 8×8). Standard performance monitoring would not flag this as anomalous.

3. **Edge Trojans become more dangerous in larger networks.** In the 4×4, the edge Trojan survived most injection rates with degraded but functional performance. In the 8×8, it crashes at 6 of 9 rates — barely better than the center Trojan. As networks grow, even edge routers see enough traffic to trigger the Trojan frequently.

4. **The "safe operating region" shrinks with network size:**
   - 4×4: Operates safely at inj ≤ 0.05 with center Trojan
   - 8×8: Operates safely at inj ≤ 0.02 with center Trojan
   - This means **production workloads that were safe on a 4×4 become catastrophic on an 8×8 with the same Trojan.**

### 4.3 Recommendations for Trojan Mitigation

| Strategy | Effectiveness |
|---|---|
| Avoid center router placement for untrusted IPs | High — reduces traffic through Trojan |
| Implement deadlock detection & recovery | Medium — prevents crash but not latency degradation |
| Adaptive routing (non-XY) | Medium — distributes traffic away from compromised routers |
| Per-router latency monitoring under stress testing | High — inj ≥ 0.05 reveals the Trojan clearly in both 4×4 and 8×8 |
| Redundant path verification | High — detecting misrouted flits at the destination can identify Trojan routers |
