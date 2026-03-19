#!/bin/bash
################################################################################
# run_v5_experiments.sh
# Type 4: Always-North Misrouting Trojan
# 500 ON / 25000 OFF, no probability gate (100% during ON)
# 10 injection rates: 0.01 to 0.1
# 4x4, 8x8, 16x16 meshes
################################################################################

set -e

GEM5_BIN="./build/NULL/gem5.opt"
CONFIG="./configs/example/garnet_synth_traffic.py"
RESULTS_BASE="./results_v5"

INJECTION_RATES="0.01 0.02 0.03 0.04 0.05 0.06 0.07 0.08 0.09 0.1"

# Trojan config: Type 4 (always north), no probability gate
TROJAN_TYPE=4
TROJAN_ON=500
TROJAN_OFF=25000

declare -a MESHES=(
    "4x4 4 500000 5 0"
    "8x8 8 500000 27 0"
    "16x16 16 100000 119 0"
)

run_gem5() {
    local mesh_size=$1
    local num_cpus=$((mesh_size * mesh_size))
    local sim_cycles=$2
    local inj_rate=$3
    local outdir=$4

    mkdir -p "$outdir"
    echo "  → Running: mesh=${mesh_size}x${mesh_size} inj=${inj_rate} cycles=${sim_cycles} → ${outdir}"

    $GEM5_BIN --outdir="$outdir" \
        $CONFIG \
        --network=garnet \
        --num-cpus=$num_cpus \
        --num-dirs=$num_cpus \
        --mesh-rows=$mesh_size \
        --topology=Mesh_XY \
        --routing-algorithm=1 \
        --injectionrate=$inj_rate \
        --sim-cycles=$sim_cycles \
        --synthetic=uniform_random \
        --inj-vnet=-1 \
        > "$outdir/terminal.log" 2>&1 || echo "  ⚠ Simulation completed with warnings or exited early"

    # Count trojan deflections from terminal log
    local deflections=$(grep -c "TROJAN NORTH" "$outdir/terminal.log" 2>/dev/null || echo "0")
    local total_flits=$(grep "flits_injected::total" "$outdir/stats.txt" 2>/dev/null | awk '{print $2}' || echo "0")
    echo "    flits=$total_flits  deflections=$deflections"
}

echo "=============================================="
echo " V5: Always-North Misrouting Trojan (Type 4)"
echo " Duty Cycle: ${TROJAN_ON} ON / ${TROJAN_OFF} OFF (1.96%)"
echo " Hit Rate: 100% during ON (no probability gate)"
echo " Injection Rates: 0.01 — 0.1 (10 points)"
echo "=============================================="
echo ""

for mesh_config in "${MESHES[@]}"; do
    read -r mesh_name mesh_size sim_cycles center_router edge_router <<< "$mesh_config"
    num_cpus=$((mesh_size * mesh_size))

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo " ${mesh_name} MESH (${num_cpus} routers, ${sim_cycles} ticks)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # ── BASELINE ──
    echo ""
    echo "── ${mesh_name} BASELINE ──"
    export GEM5_TROJAN_ENABLED=0
    unset GEM5_TROJAN_ROUTER GEM5_TROJAN_TYPE GEM5_TROJAN_ON_CYCLES GEM5_TROJAN_OFF_CYCLES GEM5_TROJAN_PROBABILITY

    for rate in $INJECTION_RATES; do
        run_gem5 $mesh_size $sim_cycles $rate "${RESULTS_BASE}/${mesh_name}/baseline/inj_${rate}"
    done

    # ── CENTER TROJAN ──
    echo ""
    echo "── ${mesh_name} CENTER TROJAN (Router ${center_router}) ──"
    export GEM5_TROJAN_ENABLED=1
    export GEM5_TROJAN_ROUTER=$center_router
    export GEM5_TROJAN_TYPE=$TROJAN_TYPE
    export GEM5_TROJAN_ON_CYCLES=$TROJAN_ON
    export GEM5_TROJAN_OFF_CYCLES=$TROJAN_OFF

    for rate in $INJECTION_RATES; do
        run_gem5 $mesh_size $sim_cycles $rate "${RESULTS_BASE}/${mesh_name}/center/router_${center_router}/inj_${rate}"
    done

    # ── EDGE TROJAN ──
    echo ""
    echo "── ${mesh_name} EDGE TROJAN (Router ${edge_router}) ──"
    export GEM5_TROJAN_ROUTER=$edge_router

    for rate in $INJECTION_RATES; do
        run_gem5 $mesh_size $sim_cycles $rate "${RESULTS_BASE}/${mesh_name}/edge/router_${edge_router}/inj_${rate}"
    done

    echo ""
    echo "✅ ${mesh_name} mesh complete!"
done

echo ""
echo "=============================================="
echo " ALL V5 EXPERIMENTS COMPLETE!"
echo " Results saved to: ${RESULTS_BASE}/"
echo "=============================================="
find "$RESULTS_BASE" -name "stats.txt" | wc -l
echo " stats.txt files generated"
