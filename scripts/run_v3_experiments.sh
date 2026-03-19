#!/bin/bash
################################################################################
# run_v3_experiments.sh
# Old Trojan (Type 1 Bounce-Back) with 1000 ON / 15000 OFF, 70% probability
# Injection rate sweep only — no timeseries
################################################################################

set -e

GEM5_BIN="./build/NULL/gem5.opt"
CONFIG="./configs/example/garnet_synth_traffic.py"
RESULTS_BASE="./results_v3"

INJECTION_RATES="0.001 0.002 0.005 0.008 0.01 0.02 0.03 0.05 0.08 0.1 0.15 0.2 0.3 0.4 0.5"

# Trojan config: Type 1 bounce-back, 70% probability, 1000/15000 timing
TROJAN_TYPE=1
TROJAN_ON=1000
TROJAN_OFF=15000
TROJAN_PROB=0.7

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
}

echo "=============================================="
echo " Old Trojan (Type 1 Bounce-Back)"
echo " Duty Cycle: ${TROJAN_ON} ON / ${TROJAN_OFF} OFF (6.25%)"
echo " Probability: ${TROJAN_PROB} (70%)"
echo " Effective misroute: ~4.4%"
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
echo " ALL V3 EXPERIMENTS COMPLETE!"
echo " Results saved to: ${RESULTS_BASE}/"
echo "=============================================="
find "$RESULTS_BASE" -name "stats.txt" | wc -l
echo " stats.txt files generated"
