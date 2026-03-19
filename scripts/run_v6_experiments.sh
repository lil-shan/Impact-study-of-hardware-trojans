#!/bin/bash
################################################################################
# run_v6_experiments.sh
# Type 5: Port+1 Misrouting Trojan
# 500 ON / 5000 OFF, 30% probability gate
# 10 injection rates: 0.01 to 0.1
# 4x4, 8x8 meshes only
################################################################################

set -e

GEM5_BIN="./build/NULL/gem5.opt"
CONFIG="./configs/example/garnet_synth_traffic.py"
RESULTS_BASE="./results_v6"

INJECTION_RATES="0.01 0.02 0.03 0.04 0.05 0.06 0.07 0.08 0.09 0.1"

# Trojan config: Type 5 (port+1), 30% probability gate
TROJAN_TYPE=5
TROJAN_ON=500
TROJAN_OFF=5000
TROJAN_PROB=0.3

declare -a MESHES=(
    "4x4 4 1000000 5 0"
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
        > "$outdir/terminal.log" 2>&1 || echo "  ⚠ Simulation completed with warnings"

    # Count trojan deflections
    local deflections=$(grep -c "TROJAN PORT+1" "$outdir/terminal.log" 2>/dev/null || echo "0")
    local total_flits=$(grep "flits_injected::total" "$outdir/stats.txt" 2>/dev/null | awk '{print $2}' || echo "0")
    local defl_pkts=$(grep "deflected_packets_received" "$outdir/stats.txt" 2>/dev/null | awk '{print $2}' || echo "0")
    echo "    flits=$total_flits  deflections=$deflections  deflected_pkts=$defl_pkts"
}

echo "=============================================="
echo " V6: Port+1 Misrouting Trojan (Type 5)"
echo " Duty Cycle: ${TROJAN_ON} ON / ${TROJAN_OFF} OFF (9.09%)"
echo " Hit Rate: 30% during ON"
echo " Injection Rates: 0.01 — 0.1 (10 points)"
echo " Meshes: 4x4, 8x8"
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
    export GEM5_TROJAN_PROBABILITY=$TROJAN_PROB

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
echo " ALL V6 EXPERIMENTS COMPLETE!"
echo " Results saved to: ${RESULTS_BASE}/"
echo "=============================================="
find "$RESULTS_BASE" -name "stats.txt" | wc -l
echo " stats.txt files generated"
