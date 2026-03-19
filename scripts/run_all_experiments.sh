#!/bin/bash
################################################################################
# run_all_experiments.sh
# Runs all NoC Trojan experiments for 4x4, 8x8, and 16x16 meshes.
#
# Trojan Config (Type 3 — Equal Probability, no probability gate):
#   - ON for 500 ticks, OFF for 25000 ticks (1.96% duty cycle)
#   - During ON phase: ALL flits randomly routed to any port (equal prob)
#
# Sim Duration: 500k ticks for 4x4/8x8, 100k ticks for 16x16
################################################################################

set -e

GEM5_BIN="./build/NULL/gem5.opt"
CONFIG="./configs/example/garnet_synth_traffic.py"
RESULTS_BASE="./results_v2"

INJECTION_RATES="0.001 0.002 0.005 0.008 0.01 0.02 0.03 0.05 0.08 0.1 0.15 0.2 0.3 0.4 0.5"

TROJAN_TYPE=3
TROJAN_ON=500
TROJAN_OFF=25000

declare -a MESHES=(
    "4x4 4 500000 5 0"
    "8x8 8 500000 27 0"
    "16x16 16 100000 119 0"
)

TIMESERIES_4x4="50000 100000 150000 200000 250000 300000 400000 500000"
TIMESERIES_8x8="50000 100000 150000 200000 250000 300000 400000 500000"
TIMESERIES_16x16="10000 20000 30000 40000 50000 60000 80000 100000"
TIMESERIES_INJ_RATE=0.1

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
echo " NoC Trojan Experiments — Type 3 (Equal Prob)"
echo " Duty Cycle: ${TROJAN_ON} ON / ${TROJAN_OFF} OFF (1.96%)"
echo " No probability gate — duty cycle only"
echo "=============================================="
echo ""

for mesh_config in "${MESHES[@]}"; do
    read -r mesh_name mesh_size sim_cycles center_router edge_router <<< "$mesh_config"
    num_cpus=$((mesh_size * mesh_size))

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo " ${mesh_name} MESH (${num_cpus} routers, ${sim_cycles} ticks)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # ── BASELINE (No Trojan) ──
    echo ""
    echo "── ${mesh_name} BASELINE (No Trojan) ──"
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

    # ── TIMESERIES ──
    echo ""
    echo "── ${mesh_name} TIMESERIES (inj_rate=${TIMESERIES_INJ_RATE}) ──"

    ts_var="TIMESERIES_${mesh_name}"
    ts_cycles="${!ts_var}"

    echo "  [Timeseries Baseline]"
    export GEM5_TROJAN_ENABLED=0
    unset GEM5_TROJAN_ROUTER GEM5_TROJAN_TYPE GEM5_TROJAN_ON_CYCLES GEM5_TROJAN_OFF_CYCLES

    for cyc in $ts_cycles; do
        run_gem5 $mesh_size $cyc $TIMESERIES_INJ_RATE "${RESULTS_BASE}/${mesh_name}/timeseries/baseline/cyc_${cyc}"
    done

    echo "  [Timeseries Center Trojan]"
    export GEM5_TROJAN_ENABLED=1
    export GEM5_TROJAN_ROUTER=$center_router
    export GEM5_TROJAN_TYPE=$TROJAN_TYPE
    export GEM5_TROJAN_ON_CYCLES=$TROJAN_ON
    export GEM5_TROJAN_OFF_CYCLES=$TROJAN_OFF

    for cyc in $ts_cycles; do
        run_gem5 $mesh_size $cyc $TIMESERIES_INJ_RATE "${RESULTS_BASE}/${mesh_name}/timeseries/center/router_${center_router}/cyc_${cyc}"
    done

    echo "  [Timeseries Edge Trojan]"
    export GEM5_TROJAN_ROUTER=$edge_router

    for cyc in $ts_cycles; do
        run_gem5 $mesh_size $cyc $TIMESERIES_INJ_RATE "${RESULTS_BASE}/${mesh_name}/timeseries/edge/router_${edge_router}/cyc_${cyc}"
    done

    echo ""
    echo "✅ ${mesh_name} mesh complete!"
done

echo ""
echo "=============================================="
echo " ALL EXPERIMENTS COMPLETE!"
echo " Results saved to: ${RESULTS_BASE}/"
echo "=============================================="
echo ""
find "$RESULTS_BASE" -name "stats.txt" | wc -l
echo " stats.txt files generated"
