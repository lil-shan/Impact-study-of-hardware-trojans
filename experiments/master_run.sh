#!/usr/bin/env bash
# =============================================================================
# master_run.sh — One-command reproducer for NoC Trojan research
#
# Reproduces all experiments, generates plots, and commits results.
# Usage: ./experiments/master_run.sh [--quick-only] [--skip-8x8]
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GEM5_ROOT="$(dirname "$SCRIPT_DIR")"

echo "========================================================"
echo "  gem5 Garnet NoC Hardware Trojan Research"
echo "  Master Experiment Runner"
echo "========================================================"
echo "  gem5 root   : $GEM5_ROOT"
echo "  Start time  : $(date)"
echo "========================================================"

# Check gem5 binary
if [[ ! -f "$GEM5_ROOT/build/NULL/gem5.opt" ]]; then
    echo "ERROR: gem5.opt not found. Build first:"
    echo "  cd $GEM5_ROOT"
    echo "  scons build/NULL/gem5.opt PROTOCOL=Garnet_standalone -j\$(nproc)"
    exit 1
fi

# Check Python dependencies
python3 -c "import matplotlib, numpy" 2>/dev/null || {
    echo "Installing required Python packages..."
    pip3 install --quiet matplotlib numpy
}

# Run all experiments
python3 "$SCRIPT_DIR/master_run.py" "$@"

# Analyze and generate summary
echo ""
echo "Analyzing results..."
python3 "$GEM5_ROOT/scripts/analyze_results.py" \
    --results-dir "$GEM5_ROOT/results/" \
    --output "$GEM5_ROOT/results/summary.json"

echo ""
echo "  Plots saved to: $GEM5_ROOT/plots/"
echo "  Summary saved to: $GEM5_ROOT/results/summary.json"
echo "  End time: $(date)"
echo "========================================================"
echo "  COMPLETE — See plots/ for results"
echo "========================================================"
